"""Low volume summary entities. Device sensors are explicitly opted in."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = entry.runtime_data
    known = set()

    @callback
    def add_scanners():
        new = []
        for src, name in c.data["scanners"].items():
            if src in known:
                continue
            known.add(src)
            new.append(
                Summary(
                    c,
                    "scanner_" + src,
                    name or src,
                    lambda d, s=src: (
                        sum(
                            any(i["source"] == s for i in v) for v in d["live"].values()
                        )
                        if s in d["active"] and d["mode"] != "disabled"
                        else None
                    ),
                )
            )
        if new:
            async_add_entities(new)

    add_scanners()
    entry.async_on_unload(c.async_add_listener(add_scanners))
    sensors = [
        Summary(
            c,
            "online",
            "Online",
            lambda d: len(d["presence"]) if d["mode"] != "disabled" else None,
        ),
        Summary(
            c,
            "unknown",
            "Unbekannt" if hass.config.language == "de" else "Unknown",
            lambda d: (
                sum(
                    d["profiles"].get(a, {}).get("category", "unknown") == "unknown"
                    for a in d["presence"]
                )
                if d["mode"] != "disabled"
                else None
            ),
        ),
        Summary(c, "scanners", "Scanner", lambda d: len(d["active"])),
        Summary(
            c, "database", "SQLite", lambda d: round(d["size"] / 1048576, 2), "MiB"
        ),
    ]
    for addr in entry.options.get("tracked", []):
        sensors.append(
            Summary(
                c,
                "device_" + addr,
                c.data["profiles"].get(addr, {}).get("alias") or addr,
                lambda d, a=addr: (
                    None
                    if a in d["unknown"] or d["mode"] == "disabled"
                    else "online"
                    if a in d["presence"]
                    else "offline"
                ),
            )
        )
    async_add_entities(sensors)


class Summary(CoordinatorEntity, SensorEntity):
    _attr_icon = "homesentinel:beacon"

    def __init__(self, c, key, name, read, unit=None):
        super().__init__(c)
        self.key = key
        self._attr_unique_id = "homesentinel_" + key
        self._attr_name = "HomeSentinel " + name
        self._attr_native_unit_of_measurement = unit
        self.read = read

    @property
    def native_value(self):
        return self.read(self.coordinator.data)
