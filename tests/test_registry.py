import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.append(
    str(Path(__file__).resolve().parents[1] / "custom_components" / "homesentinel")
)
from registry import owned, sensor_options


class RegistryTests(unittest.TestCase):
    def test_scoped_removal(self):
        def item(
            name, unique="homesentinel_device_A", platform="homesentinel", owner="our"
        ):
            return NS(
                entity_id=name,
                unique_id=unique,
                platform=platform,
                config_entry_id=owner,
            )

        self.assertEqual(
            owned(
                [
                    item("sensor.renamed"),
                    item("sensor.other", owner="other"),
                    item("sensor.outside", platform="another"),
                    item("select.mode"),
                    item("sensor.unknown_key", unique="unexpected"),
                ],
                "our",
            ),
            {"device_A": "sensor.renamed"},
        )

    def test_idempotent(self):
        old = {"tracked": ["A", "B"], "threshold": -70}
        changed = sensor_options(old, "device_A", False)
        self.assertEqual(changed, {"tracked": ["B"], "threshold": -70})
        self.assertEqual(sensor_options(changed, "device_A", False), changed)
        self.assertEqual(sensor_options(changed, "device_A", True), old)

    def test_automatic(self):
        for key in ["online", "unknown", "scanners", "database", "scanner_ABC"]:
            for enabled in (False, True):
                with (
                    self.subTest(key=key, enabled=enabled),
                    self.assertRaises(ValueError),
                ):
                    sensor_options({}, key, enabled)

    def test_foreign(self):
        with self.assertRaises(ValueError):
            sensor_options({}, "sensor.foreign", False)
