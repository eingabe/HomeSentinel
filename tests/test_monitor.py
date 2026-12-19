import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.append(
    str(Path(__file__).resolve().parents[1] / "custom_components" / "homesentinel")
)
from store import Monitor, dashboard, manage, read_extra, save_profile, update


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.sqlite3"
        self.messages = []
        self.t = Monitor(
            {
                "adapter_timeout": 20,
                "timeout": 40,
                "cooldown": 10,
                "hold": 10,
                "margin": 6,
                "outage": 10,
                "smoothing": 0,
                "dwell": 15,
            },
            0,
            self.messages.append,
        )
        self.t.tick(50, {"a": "A", "b": "B"})

    def ingest(self, ts, src="a", rssi=-60):
        self.t.ingest("phone", src, "Test", rssi, ts)

    def tick(self, ts):
        self.t.tick(ts, {"a": "A", "b": "B"})

    def types(self):
        return [e["event"] for e in self.messages]

    def test_scanner_hysteresis(self):
        self.ingest(51)
        self.ingest(52, "b", -59)
        self.tick(53)
        self.ingest(54, "b", -48)
        self.tick(54)
        self.tick(63)
        self.assertNotIn("scanner_changed", self.types())
        self.tick(64)
        self.assertEqual(self.t.present["phone"]["best"], "b")
        self.assertIn("scanner_changed", self.types())
        self.ingest(67, "b", -50)
        self.tick(68)
        self.assertIn("dwell", self.types())
        self.tick(75)
        self.assertNotIn("departed", self.types())
        self.tick(110)
        self.assertEqual(self.types().count("departed"), 1)

    def test_outage_and_return(self):
        self.ingest(51)
        self.t.tick(55, {"b": "B"})
        self.t.tick(102, {"b": "B"})
        self.assertIn("phone", self.t.unknown)
        self.assertNotIn("departed", self.types())
        self.assertIn("scanner_offline", self.types())
        self.tick(105)
        self.assertIn("scanner_online", self.types())

    def test_modes(self):
        self.t.set_mode("learning", 51)
        self.ingest(52)
        self.assertEqual(self.types(), ["mode_changed"])
        self.t.set_mode("disabled", 53)
        self.ingest(54)
        self.assertFalse(self.t.live)
        self.assertEqual(self.t.until, 53)

    def test_ignored(self):
        self.t.profiles = {"phone": {"category": "ignored"}}
        self.ingest(51)
        self.assertFalse(self.messages)

    def test_return(self):
        self.t.history = {"phone": {"last": 51}}
        self.ingest(86452)
        self.assertIn("returned", self.types())
        self.assertNotIn("new_device", self.types())

    def test_calibration(self):
        self.t.options["calibration"] = {
            "a": {"reference": -55, "attenuation": 2, "offset": 5}
        }
        self.ingest(51)
        self.assertEqual(self.t.distance("a", self.t.live["phone", "a"][1]), 1)
        self.assertEqual(self.t.distance("a", -75), 10)

    def test_upgrade_v2(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""CREATE TABLE visits(id INTEGER PRIMARY KEY,address TEXT,name TEXT,start REAL,last REAL,source TEXT,rssi INTEGER,peak INTEGER,samples INTEGER);
            CREATE TABLE profiles(address TEXT PRIMARY KEY,alias TEXT,description TEXT,category TEXT);
            INSERT INTO visits VALUES(1,'phone','Samsung',1,12,'a',-70,-60,2);
            INSERT INTO profiles VALUES('phone','Testgerät Küche','','known');
            PRAGMA user_version=2;""")
        self.ingest(51)
        rows = update(
            self.path,
            self.t.pending,
            60,
            {},
            self.t.events,
            {"phone": ("Samsung", "public")},
        )
        self.assertEqual(rows[0]["samples"], 3)
        self.assertEqual(rows[0]["alias"], "Testgerät Küche")
        self.assertEqual(rows[0]["company"], "Samsung")
        self.assertTrue(dashboard(self.path)["events"])
        self.assertEqual(len(read_extra(self.path, "history", addr="phone")), 1)

    def test_retention_and_learning(self):
        for i in [51, 54]:
            self.ingest(i)
            self.ingest(i, "b")
            update(self.path, self.t.pending, 60, {}, learning=50)
            self.t.pending = {}
        self.assertEqual(len(read_extra(self.path, "signals", 0, 200)), 2)
        update(self.path, {}, 8 * 86400, {})
        self.assertFalse(read_extra(self.path, "signals", 0, 200))
        data = dashboard(self.path, 50, ["b"])
        self.assertEqual(data["learning"][0]["samples"], 2)
        self.assertEqual(data["learning"][0]["night"], 2)
        self.assertEqual(data["daily"][0]["n"], 4)

    def test_restore_delete(self):
        self.ingest(51)
        update(self.path, self.t.pending, 60, {}, self.t.events, learning=50)
        save_profile(self.path, "phone", "Test", "", "own")
        manage(self.path, "maps", [{"name": "Haus"}])
        backup = read_extra(self.path, "backup")
        manage(self.path, "delete", "phone")
        self.assertFalse(dashboard(self.path)["profiles"])
        self.assertFalse(dashboard(self.path, 50)["learning"])
        manage(self.path, "clear", None)
        manage(self.path, "restore", backup)
        self.assertEqual(read_extra(self.path, "backup"), backup)
        manage(self.path, "compact", None)

    def test_twelve_scanners(self):
        for i in range(12):
            for j in range(80):
                self.t.ingest(f"D{j}", f"S{i}", "", -60, 55)
        self.assertEqual(len(self.t.live), 960)
        rows = update(self.path, self.t.pending, 60, {}, self.t.events)
        self.assertEqual(len(rows), 80)
        self.assertEqual(sum(r["samples"] for r in rows), 960)
