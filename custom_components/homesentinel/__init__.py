"""HomeSentinel BLE collector."""

import asyncio
import json
import logging
import sqlite3
from datetime import timedelta
from pathlib import Path
from time import time

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol
from homeassistant.components import bluetooth, frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .config_flow import validated_options
from .registry import owned, sensor_options
from .scanners import apply_changes
from .scanners import inventory as scanner_inventory
from .store import (
    CATEGORIES,
    MODES,
    Monitor,
    dashboard,
    learning_report,
    manage,
    read_extra,
    save_profile,
    update,
)

try:
    from bleak.backends._manufacturers import MANUFACTURERS
except ImportError:
    MANUFACTURERS = {6: "Microsoft", 76: "Apple", 117: "Samsung", 224: "Google"}


DOMAIN = "homesentinel"
URL = "/homesentinel-assets/panel-0121.js"


@websocket_api.websocket_command({vol.Required("type"): "homesentinel/status"})
@websocket_api.require_admin
@callback
def status(hass, connection, msg):
    runtime = hass.data.get(DOMAIN)
    if runtime is None:
        connection.send_error(msg["id"], "unavailable", "HomeSentinel offline")
        return
    connection.send_result(
        msg["id"],
        {
            **runtime.data,
            "backend_version": "0.12.1",
            "entities": runtime.inventory(),
        },
    )


PROFILE_SCHEMA = vol.Schema(
    {
        vol.Required("address"): vol.All(str, vol.Length(min=1, max=128)),
        vol.Required("alias"): vol.All(str, vol.Length(max=80)),
        vol.Optional("description", default=""): vol.All(str, vol.Length(max=500)),
        vol.Required("category"): vol.In(CATEGORIES),
    }
)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "homesentinel/read",
        vol.Required("kind"): vol.In(
            (
                "signals",
                "history",
                "maps",
                "backup",
                "lesson",
                "events",
                "switches",
                "completed",
            )
        ),
        vol.Optional("cursor", default=0): vol.All(
            int, vol.Range(min=0, max=2**63 - 1)
        ),
        vol.Optional("start", default=0): vol.Coerce(float),
        vol.Optional("end", default=0): vol.Coerce(float),
        vol.Optional("address", default=""): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def read(hass, connection, msg):
    if msg["kind"] == "lesson":
        data = await hass.async_add_executor_job(
            learning_report,
            hass.config.path("homesentinel.sqlite3"),
            msg["start"],
            hass.data[DOMAIN].entry_options.get("excluded", []),
        )
        connection.send_result(msg["id"], data)
        return
    data = await hass.async_add_executor_job(
        read_extra,
        hass.config.path("homesentinel.sqlite3"),
        msg["kind"],
        msg["start"],
        msg["end"],
        msg["address"],
        msg["cursor"],
    )
    if msg["kind"] == "backup":
        data["options"] = dict(hass.data[DOMAIN].entry_options)
    connection.send_result(msg["id"], data)


def check_maps(maps):
    if not isinstance(maps, list) or len(maps) > 12 or len(json.dumps(maps)) > 6000000:
        raise HomeAssistantError("Map limit exceeded")
    for m in maps:
        if (
            not isinstance(m.get("name"), str)
            or not m["image"].startswith(
                (
                    "data:image/png;base64,",
                    "data:image/jpeg;base64,",
                    "data:image/webp;base64,",
                )
            )
            or not 0 < m["width"] <= 100000
        ):
            raise HomeAssistantError("Invalid map")
        for pos in m["points"].values():
            if len(pos) != 2 or not all(0 <= v <= 1 for v in pos):
                raise HomeAssistantError("Invalid position")


async def async_setup(hass, config):
    async def control(call):
        runtime = hass.data.get(DOMAIN)
        if runtime is None:
            raise HomeAssistantError("Offline")
        await runtime.control(call.data["action"], call.data.get("value"))

    async_register_admin_service(
        hass,
        DOMAIN,
        "control",
        control,
        schema=vol.Schema(
            {
                vol.Required("action"): vol.In(
                    (
                        "mode",
                        "delete",
                        "clear",
                        "maps",
                        "restore",
                        "compact",
                        "track",
                        "remove_sensor",
                        "enable_sensor",
                        "pause",
                        "resume",
                        "extend",
                        "drop_run",
                        "classify",
                        "scanners",
                    )
                ),
                vol.Optional("value"): object,
            }
        ),
    )

    async def set_sensor(call):
        runtime = hass.data.get(DOMAIN)
        if runtime is None:
            raise HomeAssistantError("HomeSentinel offline")
        await runtime.control(
            "enable_sensor" if call.data["enabled"] else "remove_sensor",
            call.data["key"],
        )

    async_register_admin_service(
        hass,
        DOMAIN,
        "set_sensor",
        set_sensor,
        schema=vol.Schema(
            {
                vol.Required("key"): vol.All(str, vol.Length(min=1, max=150)),
                vol.Required("enabled"): bool,
            }
        ),
    )
    websocket_api.async_register_command(hass, read)

    async def write_profile(call):
        runtime = hass.data.get(DOMAIN)
        if runtime is None:
            raise HomeAssistantError("HomeSentinel offline")
        data = call.data
        try:
            await hass.async_add_executor_job(
                save_profile,
                hass.config.path("homesentinel.sqlite3"),
                data["address"],
                data["alias"].strip(),
                data["description"].strip(),
                data["category"],
            )
        except sqlite3.Error as err:
            logging.getLogger(__name__).exception("HomeSentinel profile write failed")
            raise HomeAssistantError(
                getattr(err, "sqlite_errorname", "SQLite error")
            ) from err
        hass.async_create_task(runtime.async_request_refresh())

    async_register_admin_service(
        hass, DOMAIN, "save_profile", write_profile, schema=PROFILE_SCHEMA
    )
    websocket_api.async_register_command(hass, status)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/homesentinel-assets/icon.png",
                str(Path(__file__).with_name("icon.png")),
                True,
            ),
            StaticPathConfig(
                "/homesentinel-assets/icon.js",
                str(Path(__file__).with_name("icon.js")),
                False,
            ),
            StaticPathConfig(
                "/homesentinel-assets/card.js",
                str(Path(__file__).with_name("card.js")),
                False,
            ),
            StaticPathConfig(URL, str(Path(__file__).with_name("panel.js")), False),
        ]
    )
    frontend.add_extra_js_url(hass, "/homesentinel-assets/icon.js")
    frontend.add_extra_js_url(hass, "/homesentinel-assets/card.js")
    return True


async def reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(hass, entry):
    options = {
        "adapter_timeout": 60,
        "_timezone": hass.config.time_zone,
        **entry.options,
    }
    tracker = Monitor(
        options, time(), lambda msg: hass.bus.async_fire("homesentinel_event", msg)
    )
    path = hass.config.path("homesentinel.sqlite3")
    subscriptions = {}
    lock = asyncio.Lock()
    stopped = False
    job = hass.async_add_executor_job
    await job(update, path, {}, time(), {**options, "lesson_days": 36500})
    saved = await job(read_extra, path, "mode")
    if saved:
        tracker.mode = saved["mode"]
        tracker.learning = saved["learning"]
        tracker.until = saved["until"]
        tracker.one_day = saved.get(
            "one_day", tracker.until - tracker.learning == 86400
        )
        tracker.paused = saved.get("paused", 0)
        tracker.segment = saved.get("segment", tracker.learning)
    last_info = {}

    @callback
    def receive(info):
        if stopped or info.rssi is None or tracker.mode == "disabled":
            return
        key = info.address, info.source
        if last_info.get(key) == info.time:
            return
        last_info[key] = info.time
        company = ""
        if info.manufacturer_data:
            cid = next(iter(info.manufacturer_data))
            company = MANUFACTURERS.get(cid, f"Bluetooth ID {cid}")
        details = info.device.details
        kind = ""
        if isinstance(details, dict):
            kind = (details.get("props") or {}).get("AddressType", "")
        tracker.ingest(
            info.address, info.source, info.name, info.rssi, time(), company, kind
        )

    @callback
    def discovered(info, change):
        receive(info)
        if (
            not stopped
            and info.address not in subscriptions
            and tracker.mode != "disabled"
        ):
            subscriptions[info.address] = (
                bluetooth.async_register_advertisement_callback(
                    hass, receive, info.address
                )
            )

    async def flush():
        async with lock:
            batch, tracker.pending = tracker.pending, {}
            events, tracker.events = tracker.events, []
            completed, tracker.completed = tracker.completed, []
            meta, tracker.meta = tracker.meta, {}
            try:
                return await job(
                    update,
                    path,
                    batch,
                    time(),
                    {
                        **options,
                        "_segment": tracker.segment,
                        "_session": tracker.learning
                        if tracker.mode == "learning"
                        else 0,
                    },
                    events,
                    meta,
                    tracker.learning
                    if tracker.mode == "learning" and not tracker.paused
                    else 0,
                    completed,
                )
            except Exception:
                tracker.completed[:0] = completed
                tracker.events[:0] = events
                tracker.meta = {**meta, **tracker.meta}
                for key, value in batch.items():
                    new = tracker.pending.get(key)
                    tracker.pending[key] = (
                        (
                            value[0],
                            *new[1:4],
                            max(value[4], new[4]),
                            value[5] + new[5],
                            value[6] + new[6],
                            min(value[7], new[7]),
                        )
                        if new
                        else value
                    )
                raise

    async def refresh():
        now = time()
        receivers = list(bluetooth.async_current_scanners(hass))
        names = {**tracker.scanners, **{s.source: s.name for s in receivers}}
        scanners = {
            s.source: s.name
            for s in receivers
            if s.source not in options.get("excluded", [])
            and getattr(s, "scanning", True)
        }
        addresses = (
            {
                i.address
                for i in bluetooth.async_discovered_service_info(
                    hass, connectable=False
                )
            }
            if tracker.mode != "disabled"
            else set()
        )
        for address in subscriptions.keys() - addresses:
            subscriptions.pop(address)()
        for key in list(last_info):
            if key[0] not in addresses:
                last_info.pop(key)
        for address in addresses - subscriptions.keys():
            subscriptions[address] = bluetooth.async_register_advertisement_callback(
                hass, receive, address
            )
        options["_receiving"] = bool(scanners)
        tracker.tick(now, scanners)
        rows = await flush()
        data = await job(
            dashboard,
            path,
            tracker.learning,
            options.get("excluded", []),
            hass.config.time_zone,
        )
        # Decide only after the final observation has been committed. Use the
        # same coverage counters as the report, including on restart.
        catchup_until = 0
        if tracker.mode == "learning" and not tracker.paused and now >= tracker.until:
            run = next(
                (r for r in data["runs"] if r["session"] == tracker.learning), None
            )
            catchup_until = tracker.catchup_deadline(now, run)
            if not catchup_until:
                tracker.set_mode("normal", now)
                tracker.record("learning_finished", now)
                await job(manage, path, "mode", tracker.state())
                rows = await flush()
                data["events"] = await job(read_extra, path, "events")
        tracker.profiles = data["profiles"]
        tracker.history = data["stats"]
        tracker.unknown.intersection_update(tracker.history)
        live = {}
        for (addr, src), (last, rssi) in tracker.live.items():
            live.setdefault(addr, []).append(
                {
                    "source": src,
                    "rssi": rssi,
                    "last": last,
                    "distance": tracker.distance(src, rssi),
                }
            )
        return {
            **data,
            "mode": tracker.mode,
            "paused": tracker.paused,
            "learning_start": tracker.learning,
            "until": tracker.until,
            "catchup_until": catchup_until,
            "one_day": tracker.one_day,
            "scanners": tracker.scanners.copy(),
            "active": scanners,
            "scanner_settings": scanner_inventory(options, names),
            "threshold_delta": options.get(tracker.mode + "_delta", 0),
            "offline": list(tracker.offline),
            "live": live,
            "cutoffs": {
                src: [
                    options.get("floors", {}).get(src, options.get("floor", -90)),
                    options.get("limits", {}).get(src, options.get("threshold", -70))
                    + options.get(tracker.mode + "_delta", 0),
                ]
                for src in tracker.scanners
            },
            "rows": rows,
            "presence": {k: v.copy() for k, v in tracker.present.items()},
            "unknown": list(tracker.unknown),
            "tracked": options.get("tracked", []),
            "interval": options.get("interval", 30),
            "calibration": {
                src: {
                    "reference": options.get("reference", -59),
                    "attenuation": options.get("attenuation", 2),
                    **options.get("calibration", {}).get(src, {}),
                }
                for src in tracker.scanners
            },
        }

    @callback
    def inventory():
        registry = er.async_get(hass)
        return owned(
            er.async_entries_for_config_entry(registry, entry.entry_id), entry.entry_id
        )

    @callback
    def remove_sensor(key):
        if not key.startswith("device_"):
            raise HomeAssistantError("Automatic sensors are protected")
        if entity_id := inventory().get(key):
            er.async_get(hass).async_remove(entity_id)

    async def control(action, value):
        nonlocal tracker
        restored = None
        if action == "scanners":
            names = {
                **tracker.scanners,
                **{s.source: s.name for s in bluetooth.async_current_scanners(hass)},
            }
            try:
                changed = apply_changes(entry.options, names, value)
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            if changed != dict(entry.options):
                hass.config_entries.async_update_entry(entry, options=changed)
            return
        if action in ("pause", "resume", "extend"):
            await flush()
            try:
                tracker.adjust(action, time())
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc
            await job(manage, path, "mode", tracker.state())
        elif action == "drop_run":
            if (
                not isinstance(value, (int, float))
                or not value
                or (tracker.mode == "learning" and value == tracker.learning)
            ):
                raise HomeAssistantError("Stop learning before deleting this session")
            if tracker.learning == value:
                tracker.learning = tracker.until = tracker.segment = 0
                await job(manage, path, "mode", tracker.state())
            await job(manage, path, action, value)
        elif action == "classify":
            payload = vol.Schema(
                {
                    vol.Required("addresses"): vol.All(
                        [vol.All(str, vol.Length(min=1, max=128))],
                        vol.Length(min=1, max=500),
                    ),
                    vol.Required("category"): vol.In(CATEGORIES),
                }
            )(value)
            await job(manage, path, action, payload)
        elif action == "mode":
            if value not in MODES:
                raise HomeAssistantError("Invalid mode")
            await flush()
            tracker.set_mode(value, time())
            await job(manage, path, "mode", tracker.state())
        elif action in ("track", "enable_sensor", "remove_sensor"):
            if not isinstance(value, str) or not value or len(value) > 150:
                raise HomeAssistantError("Invalid sensor")
            key = "device_" + value if action == "track" else value
            if not key.startswith("device_"):
                raise HomeAssistantError("Automatic sensors are protected")
            enable = action == "enable_sensor" or (
                action == "track" and value not in entry.options.get("tracked", [])
            )
            try:
                new_options = sensor_options(entry.options, key, enable)
            except ValueError as exc:
                raise HomeAssistantError("Invalid sensor") from exc
            if not enable:
                remove_sensor(key)
            if new_options != dict(entry.options):
                hass.config_entries.async_update_entry(entry, options=new_options)
            return
        else:
            if action == "maps":
                check_maps(value)
            if action == "restore":
                check_maps(value["maps"] or [])
                if "options" in value:
                    restored = validated_options(value["options"])
                value["profiles"] = [PROFILE_SCHEMA(row) for row in value["profiles"]]
            if action == "clear" and value != "DELETE":
                raise HomeAssistantError("Confirmation required")
            if action == "delete" and (not isinstance(value, str) or not value):
                raise HomeAssistantError("Address required")
            async with lock:
                if action in ("clear", "delete"):
                    for key in set(tracker.live) | set(tracker.pending):
                        if action == "clear" or key[0] == value:
                            tracker.live.pop(key, None)
                            tracker.pending.pop(key, None)
                    if action == "delete":
                        tracker.present.pop(value, None)
                        tracker.meta.pop(value, None)
                        tracker.events = [
                            e for e in tracker.events if e["address"] != value
                        ]
                        tracker.completed = [
                            r for r in tracker.completed if r[0] != value
                        ]
                        tracker.unknown.discard(value)
                    else:
                        tracker = Monitor(options, time(), tracker.emit)
                        tracker.mode = "disabled"
                await job(manage, path, action, value)
                if action == "clear":
                    await job(manage, path, "mode", tracker.state())
        if action in ("delete", "clear") and entry.options.get("tracked"):
            restored = {
                **entry.options,
                "tracked": [
                    k
                    for k in entry.options["tracked"]
                    if action != "clear" and k != value
                ],
            }
        if action in ("delete", "clear"):
            for key in inventory():
                if key.startswith("device_") and (
                    action == "clear" or key == "device_" + value
                ):
                    remove_sensor(key)
        if restored is not None and restored != dict(entry.options):
            hass.config_entries.async_update_entry(entry, options=restored)
            return
        await coordinator.async_refresh()

    coordinator = DataUpdateCoordinator(
        hass,
        logging.getLogger(__name__),
        name=DOMAIN,
        config_entry=entry,
        update_method=refresh,
        update_interval=timedelta(seconds=5),
    )

    @callback
    def cleanup():
        nonlocal stopped
        stopped = True
        for remove in subscriptions.values():
            remove()
        subscriptions.clear()

    coordinator.inventory = inventory
    action_lock = asyncio.Lock()

    async def serialized(action, value):
        async with action_lock:
            await control(action, value)

    coordinator.control = serialized
    coordinator.entry_options = entry.options
    entry.async_on_unload(cleanup)
    await coordinator.async_config_entry_first_refresh()
    await panel_custom.async_register_panel(
        hass,
        DOMAIN,
        "homesentinel-panel",
        sidebar_title="HomeSentinel" if entry.options.get("sidebar", True) else None,
        sidebar_icon="homesentinel:beacon",
        module_url=URL,
        require_admin=True,
    )
    hass.data[DOMAIN] = coordinator
    entry.runtime_data = coordinator
    coordinator.stop = cleanup
    coordinator.flush = flush
    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass,
            discovered,
            {},
            bluetooth.BluetoothScanningMode.PASSIVE,
            replay=bluetooth.BluetoothCallbackReplay.DISABLED,
        )
    )
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor", "select"])
    entry.async_on_unload(coordinator.async_add_listener(lambda: None))
    entry.async_on_unload(entry.add_update_listener(reload_entry))
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(
        entry, ["sensor", "select"]
    ):
        return False
    entry.runtime_data.stop()
    await entry.runtime_data.flush()
    frontend.async_remove_panel(hass, DOMAIN)
    hass.data.pop(DOMAIN, None)
    return True
