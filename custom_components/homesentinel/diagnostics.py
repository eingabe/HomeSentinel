"""No addresses, profiles, coordinates, scanner names or event payloads."""


async def async_get_config_entry_diagnostics(hass, entry):
    d = entry.runtime_data.data
    return {
        "schema": 4,
        "database_bytes": d["size"],
        "scanners": len(d["scanners"]),
        "active": len(d["active"]),
        "live": len(d["live"]),
        "tracked": len(d["tracked"]),
        "history_addresses": len(d["stats"]),
        "refresh_ok": entry.runtime_data.last_update_success,
    }
