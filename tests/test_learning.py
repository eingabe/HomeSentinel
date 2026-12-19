import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.append(
    str(Path(__file__).resolve().parents[1] / "custom_components" / "homesentinel")
)
from store import (
    Monitor,
    dashboard,
    learning_report,
    manage,
    read_extra,
    save_profile,
    update,
)


class LearningTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "db"
        self.t = Monitor({"smoothing": 0}, 0, lambda _: None)
        self.t.set_mode("learning", 1)

    def push(self, ts, src="gate", rssi=-70, session=1):
        self.t.ingest("A", src, "Beacon", rssi, ts, "Example", "public")
        update(
            self.path, self.t.pending, ts, {}, metadata=self.t.meta, learning=session
        )
        self.t.pending = {}

    def row(self):
        return learning_report(self.path, 1)["rows"][0]

    def test_short_night_not_pattern(self):
        for i in range(6226):
            ts = 5 + i * 950 / 6226
            self.t.ingest("A", "gate", "Beacon", -65, ts)
        update(self.path, self.t.pending, 965, {}, learning=1)
        r = self.row()
        self.assertEqual(
            (r["samples"], r["visits"], r["status"]), (6226, 1, "insufficient")
        )

    def test_no_coverage_during_outage_or_paused_retention(self):
        self.push(5)
        update(self.path, {}, 10, {"_receiving": False}, learning=1)
        self.assertEqual(self.row()["samples"], 1)
        self.assertEqual(learning_report(self.path, 1)["run"]["observed"], 4)
        update(self.path, {}, 40 * 86400, {"_session": 1})
        self.assertEqual(self.row()["samples"], 1)

    def test_overlap_and_exclusions(self):
        self.push(2)
        self.push(10, "room", -60)
        self.push(15)
        self.push(25, "room", -40)
        r = self.row()
        self.assertEqual((r["duration"], r["visits"], r["best"]), (23, 1, "room"))
        self.assertEqual((r["low"], r["avg"], r["high"]), (-70, -60, -40))
        self.assertEqual(sum(r["hours"]), 4)
        self.assertEqual(
            learning_report(self.path, 1, ["room"])["rows"][0]["duration"], 13
        )
        self.push(2200)
        self.assertEqual(self.row()["visits"], 2)

    def test_coverage_gate(self):
        self.push(5)
        self.push(2500)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE runs SET observed=86400,night=3600")
        self.assertEqual(self.row()["status"], "insufficient")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE runs SET night=21600")
        self.assertEqual(self.row()["status"], "night")

    def test_pause_resume(self):
        end = self.t.until
        self.t.adjust("pause", 6)
        self.assertEqual(self.t.state()["paused"], 6)
        self.t.adjust("resume", 606)
        self.assertEqual(self.t.until, end + 600)
        self.t.adjust("extend", 607)
        self.assertEqual(self.t.until, end + 600 + 86400)
        self.assertEqual(self.t.segment, 606)

    def test_archive_delete_and_bulk(self):
        self.push(10)
        self.push(100, session=90)
        save_profile(self.path, "A", "Test", "Notes", "known")
        manage(self.path, "classify", {"category": "own", "addresses": ["A", "B"]})
        manage(self.path, "drop_run", 1)
        self.assertIsNone(learning_report(self.path, 1)["run"])
        self.assertEqual(learning_report(self.path, 90)["rows"][0]["samples"], 1)
        d = dashboard(self.path)
        self.assertEqual(d["profiles"]["A"]["description"], "Notes")
        self.assertEqual(d["profiles"]["A"]["category"], "own")
        self.assertEqual(d["stats"]["A"]["samples"], 2)

    def test_separate_retention(self):
        self.push(5)
        save_profile(self.path, "A", "Test", "", "own")
        update(self.path, {}, 60 * 86400, {"known_days": 0})
        self.assertEqual(len(read_extra(self.path, "history", addr="A")), 1)
        self.assertFalse(dashboard(self.path)["runs"])
        update(self.path, {}, 60 * 86400, {"known_days": 15})
        self.assertFalse(dashboard(self.path)["stats"])

    def test_upgrade_v4(self):
        self.push(10)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript(
                "DROP TABLE runs; DROP TABLE spans; PRAGMA user_version=4;"
            )
        update(self.path, {}, 11, {})
        r = self.row()
        self.assertEqual(r["samples"], 1)
        self.assertFalse(r["complete"])
        self.assertIsNone(r["visits"])
        self.assertIsNone(r["duration"])

    def test_all_visits_count_and_event_paging(self):
        self.push(10)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany(
                "INSERT INTO visits(address,start,last,samples) VALUES('B',?,?,1)",
                [(i, i) for i in range(510)],
            )
            db.executemany(
                "INSERT INTO events(ts,event,address) VALUES(?,'arrived','B')",
                [(i,) for i in range(510)],
            )
        d = dashboard(self.path)
        self.assertEqual(len(update(self.path, {}, 511, {})), 500)
        self.assertEqual(sum(d["hours"]), 511)
        self.assertEqual(
            len(read_extra(self.path, "events", d["events"][-1]["seq"])), 10
        )
