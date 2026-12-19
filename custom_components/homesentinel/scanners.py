"""Shared BLE scanner settings for the panel and the HA options flow."""

FIELDS = {
    "floor": (-90, -127, 0),
    "threshold": (-70, -127, 0),
    "reference": (-59, -110, -1),
    "offset": (0, -40, 40),
    "attenuation": (2, 1, 8),
    "smoothing": (10, 0, 300),
}
TABLES = {"floor": "floors", "threshold": "limits"}


def inventory(options, names):
    """Include excluded and configured offline sources without enabling them."""
    excluded = set(options.get("excluded", []))
    calibration = options.get("calibration", {})
    ids = set(names) | excluded | set(calibration)
    for table in TABLES.values():
        ids.update(options.get(table, {}))
    rows = {}
    for src in sorted(ids):
        row = {"name": names.get(src) or src, "enabled": src not in excluded}
        for key, table in TABLES.items():
            row[key] = options.get(table, {}).get(src)
        for key in FIELDS.keys() - TABLES.keys():
            row[key] = calibration.get(src, {}).get(key)
        rows[src] = row
    return {
        "defaults": {k: options.get(k, v[0]) for k, v in FIELDS.items()},
        "rows": rows,
    }


def apply_changes(options, names, changes):
    """Validate a batch before changing the HA entry. Null restores inheritance."""
    rows = inventory(options, names)["rows"]
    if not isinstance(changes, dict) or not changes:
        raise ValueError("Missing scanner settings")
    result = dict(options)
    excluded = list(options.get("excluded", []))
    calibration = dict(options.get("calibration", {}))
    tables = {table: dict(options.get(table, {})) for table in TABLES.values()}
    for src, patch in changes.items():
        if src not in rows or not isinstance(patch, dict) or not patch:
            raise ValueError("Invalid scanner")
        cfg = dict(calibration.get(src, {}))
        for key, value in patch.items():
            if key == "enabled" and isinstance(value, bool):
                if value and src in excluded:
                    excluded = [s for s in excluded if s != src]
                elif not value and src not in excluded:
                    excluded.append(src)
                continue
            if key not in FIELDS:
                raise ValueError("Invalid scanner option")
            _, low, high = FIELDS[key]
            target, index = (tables[TABLES[key]], src) if key in TABLES else (cfg, key)
            if value is None:
                target.pop(index, None)
            elif (
                type(value) in (float, int)
                and low <= value <= high
                and (key not in TABLES or int(value) == value)
            ):
                target[index] = value
            else:
                raise ValueError(f"Invalid {key} ({low} … {high})")
        if cfg:
            calibration[src] = cfg
        else:
            calibration.pop(src, None)
    result.update(tables, excluded=excluded, calibration=calibration)
    return result
