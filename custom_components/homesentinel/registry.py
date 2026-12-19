"""Identify sensors by stable unique ID, even after an entity rename."""

PREFIX = "homesentinel_"
DEFAULTS = ("online", "unknown", "scanners", "database")


def owned(entries, entry_id):
    return {
        e.unique_id[len(PREFIX) :]: e.entity_id
        for e in entries
        if e.config_entry_id == entry_id
        and e.platform == "homesentinel"
        and e.entity_id.startswith("sensor.")
        and e.unique_id.startswith(PREFIX)
        and (
            e.unique_id[len(PREFIX) :] in DEFAULTS
            or e.unique_id.startswith(("homesentinel_device_", "homesentinel_scanner_"))
        )
    }


def sensor_options(options, key, enable):
    if not key.startswith("device_") or len(key) <= 7:
        raise ValueError("Automatic sensors are protected")
    selected = set(options.get("tracked", []))
    if enable:
        selected.add(key[7:])
    else:
        selected.discard(key[7:])
    return {**options, "tracked": sorted(selected)}
