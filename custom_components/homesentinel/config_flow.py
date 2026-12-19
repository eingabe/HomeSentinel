"""Configure one local installation."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.core import callback
from homeassistant.helpers import selector

DOMAIN = "homesentinel"
ADVANCED = {
    "adapter_timeout": (60, 5, 86400),
    "hold": (15, 0, 600),
    "margin": (5, 0, 50),
    "dwell": (300, 5, 86400),
    "return_hours": (24, 1, 8760),
    "outage": (30, 0, 600),
    "learn_days": (7, 1, 365),
    "interval": (30, 5, 3600),
    "signal_days": (7, 1, 365),
    "event_days": (30, 1, 3650),
    "known_days": (30, 0, 3650),
    "switch_days": (30, 1, 3650),
    "stat_days": (365, 1, 3650),
    "lesson_days": (30, 1, 3650),
    "reference": (-59, -110, -1),
    "attenuation": (2, 1, 8),
    "smoothing": (10, 0, 300),
    "night_delta": (0, -40, 40),
    "away_delta": (0, -40, 40),
}
BOUNDS = {
    **ADVANCED,
    "floor": (-90, -127, 0),
    "threshold": (-70, -127, 0),
    "timeout": (120, 10, 86400),
    "gap": (1800, 10, 604800),
    "cooldown": (300, 0, 86400),
    "days": (30, 1, 3650),
}


def validated_options(raw):
    number = vol.All(vol.Coerce(float), vol.Range(min=-127, max=0))
    key = vol.All(str, vol.Length(min=1, max=128))
    schema = {
        "sidebar": bool,
        "excluded": [key],
        "tracked": [key],
        "hidden_sensors": [vol.All(str, vol.Length(min=1, max=150))],
        "limits": {key: number},
        "floors": {key: number},
        "calibration": {
            key: {
                "reference": vol.All(vol.Coerce(float), vol.Range(min=-110, max=-1)),
                "attenuation": vol.All(vol.Coerce(float), vol.Range(min=1, max=8)),
                "offset": vol.All(vol.Coerce(float), vol.Range(min=-40, max=40)),
                "smoothing": vol.All(vol.Coerce(float), vol.Range(min=0, max=300)),
            }
        },
    }
    for k, (_, low, high) in BOUNDS.items():
        schema[k] = vol.All(
            vol.Coerce(float if k == "attenuation" else int),
            vol.Range(min=low, max=high),
        )
    values = vol.Schema(schema)(raw)
    values.pop("hidden_sensors", None)
    if values.get("gap", 1800) < values.get("timeout", 120):
        raise vol.Invalid("Invalid gap")
    return values


class Flow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="HomeSentinel", data={})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()


class Options(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        return self.async_show_menu(
            step_id="init", menu_options=["general", "scanner", "advanced"]
        )

    async def async_step_scanner(self, user_input=None):
        old = self.config_entry.options
        if user_input is not None:
            self._scanner_id = user_input["source"]
            return await self.async_step_edit()
        sources = {
            s.source: s.name for s in bluetooth.async_current_scanners(self.hass)
        }
        for src in [
            *old.get("excluded", []),
            *old.get("floors", {}),
            *old.get("limits", {}),
            *old.get("calibration", {}),
        ]:
            sources.setdefault(src, src)
        if not sources:
            return self.async_abort(reason="empty")
        return self.async_show_form(
            step_id="scanner",
            data_schema=vol.Schema(
                {
                    vol.Required("source"): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                {"value": k, "label": f"{v} · {k}"}
                                for k, v in sources.items()
                            ]
                        )
                    )
                }
            ),
        )

    async def async_step_edit(self, user_input=None):
        old = self.config_entry.options
        src = self._scanner_id
        fields = {}
        values = dict(old)
        for key, default in [("floor", -90), ("threshold", -70)]:
            group = "floors" if key == "floor" else "limits"
            table = dict(old.get(group, {}))
            fields[vol.Required("inherit_" + key, default=src not in table)] = bool
            fields[vol.Required(key, default=table.get(src, old.get(key, default)))] = (
                vol.All(vol.Coerce(int), vol.Range(min=-127, max=0))
            )
            if user_input is not None:
                if user_input["inherit_" + key]:
                    table.pop(src, None)
                else:
                    table[src] = user_input[key]
                values[group] = table
        calibration = dict(old.get("calibration", {}))
        current = calibration.get(src, {})
        for key, low, high in [
            ("reference", -110, -1),
            ("offset", -40, 40),
            ("attenuation", 1, 8),
            ("smoothing", 0, 300),
        ]:
            fields[
                vol.Optional(
                    key, **({"default": current[key]} if key in current else {})
                )
            ] = vol.All(vol.Coerce(float), vol.Range(min=low, max=high))
        if user_input is not None:
            calibration[src] = {
                k: user_input[k]
                for k in ("reference", "offset", "attenuation", "smoothing")
                if k in user_input
            }
            values["calibration"] = calibration
        if user_input is not None:
            return self.async_create_entry(title="", data=values)
        return self.async_show_form(
            step_id="edit",
            data_schema=vol.Schema(fields),
            description_placeholders={
                "source": src,
                "floor": str(old.get("floor", -90)),
                "threshold": str(old.get("threshold", -70)),
            },
        )

    async def async_step_general(self, user_input=None):
        old = self.config_entry.options
        if user_input is not None and user_input["gap"] >= user_input["timeout"]:
            return self.async_create_entry(
                title="", data={**old, "excluded": [], **user_input}
            )
        sources = {
            s.source: s.name for s in bluetooth.async_current_scanners(self.hass)
        }
        for src in old.get("excluded", []):
            sources.setdefault(src, src)
        fields = {
            vol.Required("sidebar", default=old.get("sidebar", True)): bool,
            vol.Optional(
                "excluded", default=old.get("excluded", [])
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": k, "label": f"{v} · {k}"} for k, v in sources.items()
                    ],
                    multiple=True,
                )
            ),
        }
        for key, default, low, high in [
            ("floor", -90, -127, 0),
            ("threshold", -70, -127, 0),
            ("timeout", 120, 10, 86400),
            ("gap", 1800, 10, 604800),
            ("cooldown", 300, 0, 86400),
            ("days", 30, 1, 3650),
        ]:
            fields[vol.Required(key, default=old.get(key, default))] = vol.All(
                vol.Coerce(int), vol.Range(min=low, max=high)
            )
        return self.async_show_form(
            step_id="general",
            data_schema=vol.Schema(fields),
            errors={"base": "gap"} if user_input is not None else {},
        )

    async def async_step_advanced(self, user_input=None):
        old = self.config_entry.options
        if user_input is not None:
            return self.async_create_entry(title="", data={**old, **user_input})
        fields = {}
        for key, (default, low, high) in ADVANCED.items():
            if key == "known_days":
                default = old.get("days", default)
            elif key == "switch_days":
                default = old.get("event_days", default)
            fields[vol.Required(key, default=old.get(key, default))] = vol.All(
                vol.Coerce(float if key == "attenuation" else int),
                vol.Range(min=low, max=high),
            )
        return self.async_show_form(step_id="advanced", data_schema=vol.Schema(fields))
