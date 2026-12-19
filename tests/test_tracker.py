import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "custom_components" / "homesentinel")
)
from store import Tracker, update


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.sqlite3"
        self.t = Tracker(
            {"excluded": ["street"], "limits": {"gate": -60}, "cooldown": 40}
        )

    def sight(self, ts, rssi=-65, source="gate"):
        return self.t.receive("A", source, "Gerät", rssi, ts)

    def save(self, ts):
        rows = update(self.path, self.t.pending, ts, self.t.options)
        self.t.pending = {}
        return rows

    def test_compression(self):
        for ts in range(0, 7201, 60):
            self.sight(ts)
            rows = self.save(ts)
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            (rows[0]["start"], rows[0]["last"], rows[0]["samples"]), (0, 7200, 121)
        )

    def test_gap(self):
        self.sight(1)
        self.save(1)
        self.sight(1801)
        self.assertEqual(len(self.save(1801)), 2)

    def test_limits(self):
        self.assertEqual(self.sight(0), ["adapter_enter"])
        self.assertIn("signal_high", self.sight(1, source="garden"))
        self.assertIn("signal_high", self.sight(2, -60))
        self.assertIn("signal_low", self.sight(3))
        self.assertEqual(self.sight(4, -59), [])
        self.sight(5)
        self.assertIn("signal_high", self.sight(42, -59))

    def test_exclusion(self):
        self.sight(1, source="street")
        self.sight(2, -100)
        self.assertEqual(self.save(3), [])

    def test_outage(self):
        self.sight(1)
        self.assertEqual(self.t.expire(121, set()), [])
        self.assertFalse(self.t.live)

    def test_leave(self):
        self.sight(1)
        self.assertFalse(self.t.expire(120, {"gate"}))
        self.assertEqual(self.t.expire(121, {"gate"}), [("A", "gate", -65)])

    def test_retention(self):
        self.sight(1)
        self.save(1)
        self.assertEqual(self.save(31 * 86400), [])

    def test_two_scanners(self):
        self.sight(0, -55)
        self.sight(1, -75, "garden")
        self.assertEqual(len(self.t.live), 2)
        row = self.save(2)[0]
        self.assertEqual(
            (row["source"], row["peak"], row["samples"]), ("garden", -55, 2)
        )

    def test_scanner_floor(self):
        self.t.options["floors"] = {"gate": -60}
        self.assertEqual(self.sight(0, -65), [])
        self.assertIn("adapter_enter", self.sight(1, -65, "garage"))
        self.assertIn("adapter_enter", self.sight(2, -60))
        self.t.options["floors"].clear()
        self.sight(3, -80)
        self.assertEqual(self.t.live["A", "gate"], (3, -80))

    def test_profile_survives_retention(self):
        from store import save_profile

        self.sight(1)
        self.save(1)
        save_profile(self.path, "A", "Watch", "Blue", "own")
        self.assertFalse(self.save(31 * 86400))
        self.sight(32 * 86400)
        row = self.save(32 * 86400)[0]
        self.assertEqual(
            (row["alias"], row["description"], row["category"]),
            ("Watch", "Blue", "own"),
        )
        save_profile(self.path, "A", "", "", "unknown")
        self.assertIsNone(self.save(32 * 86400)[0]["alias"])
