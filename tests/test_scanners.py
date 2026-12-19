import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.append(
    str(Path(__file__).resolve().parents[1] / "custom_components" / "homesentinel")
)
from scanners import apply_changes, inventory
from store import Monitor


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.names = {"a": "Door", "b": "Room"}
        self.options = {
            "floor": -93,
            "threshold": -69,
            "excluded": ["b"],
            "tracked": ["demo"],
            "calibration": {"a": {"offset": 3}, "old": {"reference": -62}},
            "limits": {"a": -65},
            "floors": {"other": -96},
        }

    def test_inventory(self):
        view = inventory(self.options, self.names)
        self.assertEqual(set(view["rows"]), {"a", "b", "old", "other"})
        self.assertFalse(view["rows"]["b"]["enabled"])
        self.assertEqual(view["defaults"]["floor"], -93)
        self.assertIsNone(view["rows"]["b"]["threshold"])

    def test_batch_and_inherit(self):
        original = deepcopy(self.options)
        new = apply_changes(
            self.options,
            self.names,
            {
                "a": {"threshold": None, "floor": -83, "attenuation": 2.5},
                "b": {"enabled": True},
                "other": {"enabled": False},
            },
        )
        self.assertEqual(self.options, original)
        self.assertEqual(new["excluded"], ["other"])
        self.assertEqual(new["limits"], {})
        self.assertEqual(new["calibration"]["a"], {"attenuation": 2.5, "offset": 3})
        self.assertEqual(new["tracked"], ["demo"])
        self.assertEqual(new["floors"], {"other": -96, "a": -83})

    def test_invalid_changes_are_atomic(self):
        original = deepcopy(self.options)
        for patch in (
            {"floor": -70.3},
            {"threshold": 1},
            {"attenuation": 0},
            {"offset": float("nan")},
            {"enabled": 1},
            {"tracked": []},
            {"smoothing": 301},
            {"reference": False},
        ):
            with self.assertRaises(ValueError):
                apply_changes(
                    self.options, self.names, {"a": {"offset": 2}, "b": patch}
                )
        with self.assertRaises(ValueError):
            apply_changes(self.options, self.names, {"unknown": {"enabled": True}})
        self.assertEqual(self.options, original)

    def test_reception(self):
        changes = {"a": {"floor": -84, "threshold": -63, "smoothing": 0}}
        events = []
        monitor = Monitor(
            apply_changes(self.options, self.names, changes), 0, events.append
        )
        monitor.ingest("demo", "b", "", -45, 500)
        monitor.ingest("demo", "a", "", -88, 501)
        self.assertFalse(monitor.live)
        monitor.ingest("demo", "a", "", -87, 502)
        self.assertEqual(monitor.live[("demo", "a")][1], -84)
        monitor.ingest("demo", "a", "", -66, 503)
        self.assertEqual(sum(m["event"] == "signal_high" for m in events), 1)
