"""SQLite operations run only on a worker thread."""

import json
import math
import os
import sqlite3
from contextlib import closing


def save_completed(db, completed, cutoff):
    """Keep independent presence intervals, even when notifications are muted."""
    if not db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='completed'"
    ).fetchone():
        if not db.in_transaction:
            db.execute("BEGIN")
        db.execute("""CREATE TABLE completed(
            id INTEGER PRIMARY KEY, address TEXT NOT NULL, arrival REAL NOT NULL,
            departure REAL NOT NULL, entry_source TEXT, exit_source TEXT, last_signal REAL)""")
        db.execute("CREATE INDEX completed_time ON completed(departure)")
        # Older installations only retained notification pairs. Do not infer
        # departures from the last signal or from a change of receiver.
        db.execute(
            """INSERT INTO completed(address,arrival,departure,entry_source,exit_source)
          SELECT address,arrival,ts,entry_source,source FROM (
            SELECT address,ts,source,event,lag(event) OVER w AS prior,
            lag(ts) OVER w AS arrival,lag(source) OVER w AS entry_source
            FROM events WHERE event IN ('arrived','departed') AND address!='' AND ts>=?
            WINDOW w AS (PARTITION BY address ORDER BY ts,rowid)
          ) WHERE event='departed' AND prior='arrived' ORDER BY ts""",
            (cutoff,),
        )
    db.executemany(
        "INSERT INTO completed(address,arrival,departure,entry_source,exit_source,last_signal) VALUES(?,?,?,?,?,?)",
        completed,
    )
    db.execute("DELETE FROM completed WHERE departure<? OR arrival<?", (cutoff, cutoff))


def update(
    path, samples, now, options, events=(), metadata=None, learning=0, completed=()
):
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS visits(
            id INTEGER PRIMARY KEY, address TEXT, name TEXT, start REAL, last REAL,
            source TEXT, rssi INTEGER, peak INTEGER, samples INTEGER)""")
        db.execute("CREATE INDEX IF NOT EXISTS by_device ON visits(address,last DESC)")
        db.execute("CREATE INDEX IF NOT EXISTS by_time ON visits(last)")
        db.execute("""CREATE TABLE IF NOT EXISTS profiles(
            address TEXT PRIMARY KEY, alias TEXT, description TEXT, category TEXT)""")
        if db.execute("PRAGMA user_version").fetchone()[0] < 4:
            db.execute(
                "CREATE TABLE IF NOT EXISTS events(ts REAL, event TEXT, address TEXT, source TEXT, rssi INTEGER, mode TEXT, previous TEXT)"
            )
            db.execute("CREATE INDEX IF NOT EXISTS event_time ON events(ts)")
            db.execute(
                "CREATE TABLE IF NOT EXISTS signals(ts INTEGER,address TEXT,source TEXT,rssi REAL,n INTEGER,PRIMARY KEY(ts,address,source)) WITHOUT ROWID"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS metadata(address TEXT PRIMARY KEY,company TEXT,kind TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS daily(day INTEGER PRIMARY KEY,n INTEGER)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS lessons(session REAL,address TEXT,day INTEGER,source TEXT,first REAL,last REAL,n INTEGER,night INTEGER,PRIMARY KEY(session,address,day,source))"
            )
            db.execute("PRAGMA user_version=4")
        migrate_learning(db)
        save_completed(db, completed, now - options.get("event_days", 30) * 86400)
        if learning:
            zone = observe(db, learning, now, options)
        db.executemany(
            "INSERT INTO events VALUES(:ts,:event,:address,:source,:rssi,:mode,:previous)",
            events,
        )
        for addr, (company, kind) in (metadata or {}).items():
            db.execute(
                """INSERT INTO metadata VALUES(?,?,?) ON CONFLICT(address) DO UPDATE SET company=coalesce(nullif(excluded.company,''),company),kind=coalesce(nullif(excluded.kind,''),kind)""",
                (addr, company, kind),
            )
        counts = {}
        interval = options.get("interval", 30)
        for (address, source), (start, last, name, rssi, peak, count, *total) in sorted(
            samples.items(), key=lambda item: item[1][1]
        ):
            db.execute(
                """INSERT INTO signals VALUES(?,?,?,?,?) ON CONFLICT(ts,address,source) DO UPDATE SET
                rssi=(signals.rssi*signals.n+excluded.rssi*excluded.n)/(signals.n+excluded.n),n=signals.n+excluded.n""",
                (
                    int(last // interval) * interval,
                    address,
                    source,
                    total[0] / count if total else rssi,
                    count,
                ),
            )
            day = int(last // 86400)
            counts[day] = counts.get(day, 0) + count
            if learning and last >= learning:
                from datetime import datetime

                hour = datetime.fromtimestamp(last, zone).hour
                record_span(
                    db,
                    learning,
                    address,
                    source,
                    max(start, learning),
                    last,
                    hour,
                    name,
                    total[1] if len(total) > 1 else rssi,
                    peak,
                    total[0] if total else rssi * count,
                    count,
                    options,
                )
                db.execute(
                    """INSERT INTO lessons VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(session,address,day,source) DO UPDATE SET last=excluded.last,n=n+excluded.n,night=night+excluded.night""",
                    (
                        learning,
                        address,
                        day,
                        source,
                        start,
                        last,
                        count,
                        count if hour < 6 or hour >= 22 else 0,
                    ),
                )
            row = db.execute(
                "SELECT * FROM visits WHERE address=? ORDER BY last DESC LIMIT 1",
                (address,),
            ).fetchone()
            if row and start - row["last"] < options.get("gap", 1800):
                db.execute(
                    """UPDATE visits SET start=min(start,?),name=coalesce(nullif(?,''),name),
                    last=?,source=?,rssi=?,peak=max(peak,?),samples=samples+? WHERE id=?""",
                    (start, name, last, source, rssi, peak, count, row["id"]),
                )
            else:
                db.execute(
                    "INSERT INTO visits VALUES(NULL,?,?,?,?,?,?,?,?)",
                    (address, name, start, last, source, rssi, peak, count),
                )
        db.executemany(
            "INSERT INTO daily VALUES(?,?) ON CONFLICT(day) DO UPDATE SET n=n+excluded.n",
            counts.items(),
        )
        db.execute(
            "DELETE FROM daily WHERE day<?",
            (int(now // 86400) - options.get("stat_days", 365) + 1,),
        )
        cutoff = now - options.get("lesson_days", 30) * 86400
        for row in db.execute(
            "SELECT session FROM runs WHERE finish<? AND session!=?",
            (cutoff, options.get("_session", learning)),
        ).fetchall():
            for table in ("lessons", "spans", "runs"):
                db.execute("DELETE FROM " + table + " WHERE session=?", (row[0],))
        days = options.get("days", 30)
        known = options.get("known_days", days)
        db.execute(
            """DELETE FROM visits WHERE last<? AND (last<? OR NOT EXISTS
        (SELECT 1 FROM profiles p WHERE p.address=visits.address AND category IN ('own','known')))""",
            (now - days * 86400, now - (known or 999999) * 86400),
        )
        if known and known < days:
            db.execute(
                "DELETE FROM visits WHERE last<? AND address IN (SELECT address FROM profiles WHERE category IN ('own','known'))",
                (now - known * 86400,),
            )
        db.execute(
            "DELETE FROM events WHERE ts<? AND event!='scanner_changed'",
            (now - options.get("event_days", 30) * 86400,),
        )
        db.execute(
            "DELETE FROM events WHERE ts<? AND event='scanner_changed'",
            (now - options.get("switch_days", options.get("event_days", 30)) * 86400,),
        )
        db.execute(
            "DELETE FROM signals WHERE ts<?",
            (now - options.get("signal_days", 7) * 86400,),
        )
        db.execute(
            "DELETE FROM metadata WHERE NOT EXISTS (SELECT 1 FROM visits WHERE visits.address=metadata.address)"
        )
        return [
            dict(r)
            for r in db.execute(
                "SELECT v.*,p.alias,p.description,p.category,m.company,m.kind FROM visits v LEFT JOIN profiles p USING(address) LEFT JOIN metadata m USING(address) ORDER BY last DESC LIMIT 500"
            )
        ]


class Tracker:
    def __init__(self, options):
        self.options = options
        self.pending = {}
        self.live = {}
        self.sent = {}

    def receive(self, address, source, name, rssi, now):
        o = self.options
        if (
            source in o.get("excluded", [])
            or not o.get("floors", {}).get(source, o.get("floor", -90)) <= rssi <= 0
        ):
            return []
        key = address, source
        old = self.pending.get(key)
        self.pending[key] = (
            old[0] if old else now,
            now,
            name or (old[2] if old else ""),
            rssi,
            max(old[4], rssi) if old else rssi,
            old[5] + 1 if old else 1,
            (old[6] if old else 0) + rssi,
            min(old[7], rssi) if old else rssi,
        )
        limit = o.get("limits", {}).get(source, o.get("threshold", -70))
        limit += o.get(getattr(self, "mode", "normal") + "_delta", 0)
        prior = self.live.get(key)
        events = []
        if not prior:
            events.append("adapter_enter")
        if rssi >= limit and (not prior or prior[1] < limit):
            events.append("signal_high")
        if prior and prior[1] >= limit > rssi:
            events.append("signal_low")
        self.live[key] = now, rssi
        return [e for e in events if self.allowed(key, e, now)]

    def allowed(self, key, event, now):
        if now - self.sent.get((key, event), -1e20) < self.options.get("cooldown", 300):
            return False
        self.sent[key, event] = now
        return True

    def expire(self, now, active):
        events = []
        for key, (last, rssi) in list(self.live.items()):
            if key[1] not in active:
                del self.live[key]
            elif now - last >= min(
                self.options.get("adapter_timeout", 86400),
                self.options.get("timeout", 120),
            ):
                del self.live[key]
                if self.allowed(key, "adapter_leave", now):
                    events.append((*key, rssi))
        self.sent = {k: v for k, v in self.sent.items() if now - v < 86400}
        return events


CATEGORIES = ("unknown", "own", "known", "watch", "suspicious", "ignored")


def save_profile(path, address, alias, description, category):
    with closing(sqlite3.connect(path)) as db, db:
        if not alias and not description and category == "unknown":
            db.execute("DELETE FROM profiles WHERE address=?", (address,))
        else:
            db.execute(
                "INSERT OR REPLACE INTO profiles VALUES(?,?,?,?)",
                (address, alias, description, category),
            )


MODES = ("normal", "away", "night", "learning", "maintenance", "disabled")


def dashboard(path, since=0, excluded=(), timezone="UTC"):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    zone = ZoneInfo(timezone)
    hours = [0] * 24
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        for ts, n in db.execute(
            "SELECT min(start),count(*) FROM visits GROUP BY CAST(start/900 AS INTEGER)"
        ):
            hours[datetime.fromtimestamp(ts, zone).hour] += n
        return {
            "hours": hours,
            "events": [
                dict(r)
                for r in db.execute(
                    "SELECT rowid AS seq,* FROM events ORDER BY rowid DESC LIMIT 500"
                )
            ],
            "profiles": {
                r["address"]: dict(r) for r in db.execute("SELECT * FROM profiles")
            },
            "runs": [
                dict(r) for r in db.execute("SELECT * FROM runs ORDER BY session DESC")
            ],
            "stats": {
                r["address"]: dict(r)
                for r in db.execute("""SELECT address,min(start) first,max(last) last,count(*) visits,
            (SELECT name FROM visits b WHERE b.address=a.address AND name!='' ORDER BY last DESC LIMIT 1) name,
            (SELECT company FROM metadata WHERE metadata.address=a.address) company,
            (SELECT kind FROM metadata WHERE metadata.address=a.address) kind,
            sum(last-start) duration,sum(samples) samples,max(peak) peak,
            (SELECT last FROM visits b WHERE b.address=a.address ORDER BY last DESC LIMIT 1 OFFSET 1) previous
            FROM visits a GROUP BY address""")
            },
            "daily": [
                dict(r)
                for r in db.execute("SELECT * FROM daily ORDER BY day DESC LIMIT 3650")
            ],
            "learning": [
                dict(r)
                for r in db.execute(
                    """SELECT address,min(first) first,max(last) last,count(distinct day) days,
                 sum(n) samples,sum(night) night FROM lessons WHERE session=? AND source NOT IN ("""
                    + ",".join("?" for _ in excluded)
                    + ") GROUP BY address ORDER BY samples DESC",
                    (since, *excluded),
                )
            ]
            if since
            else [],
            "size": os.path.getsize(path),
        }


def read_extra(path, kind, start=0, end=0, addr="", cursor=0):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        if kind == "completed":
            if not (
                math.isfinite(start)
                and math.isfinite(end)
                and 0 <= start < end
                and 0 <= cursor < 2**63
            ):
                raise ValueError("Invalid period or cursor")
            return [
                dict(row)
                for row in db.execute(
                    """SELECT * FROM completed WHERE arrival>=? AND departure>=? AND departure<? AND id<?
                ORDER BY id DESC LIMIT 500""",
                    (start, start, end, cursor or 9223372036854775807),
                )
            ]
        if kind == "events":
            return [
                dict(r)
                for r in db.execute(
                    "SELECT rowid AS seq,* FROM events WHERE rowid<? ORDER BY rowid DESC LIMIT 500",
                    (int(start) or 9223372036854775807,),
                )
            ]
        if kind == "signals":
            return [
                dict(r)
                for r in db.execute(
                    """SELECT * FROM signals WHERE ts BETWEEN ? AND ? AND (?='' OR address=?) ORDER BY ts LIMIT 20001""",
                    (start, end, addr, addr),
                )
            ]
        if kind == "switches":
            return [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM events WHERE address=? AND event='scanner_changed' ORDER BY ts DESC LIMIT 100",
                    (addr,),
                )
            ]
        if kind == "history":
            return [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM visits WHERE address=? AND id<? ORDER BY id DESC LIMIT 1000",
                    (addr, int(start) or 9223372036854775807),
                )
            ]
        if kind == "backup":
            return {
                "profiles": [dict(r) for r in db.execute("SELECT * FROM profiles")],
                "maps": read_extra(path, "maps"),
            }
        row = db.execute("SELECT value FROM settings WHERE key=?", (kind,)).fetchone()
        return json.loads(row[0]) if row else None


def manage(path, action, data):
    with closing(sqlite3.connect(path)) as db, db:
        if action == "drop_run":
            for table in ("lessons", "spans", "runs"):
                db.execute("DELETE FROM " + table + " WHERE session=?", (data,))
        elif action == "classify":
            db.executemany(
                """INSERT INTO profiles VALUES(?,'','',?) ON CONFLICT(address) DO UPDATE SET category=excluded.category""",
                [(a, data["category"]) for a in data["addresses"]],
            )
        elif action in ("mode", "maps"):
            db.execute(
                "INSERT OR REPLACE INTO settings VALUES(?,?)",
                (action, json.dumps(data)),
            )
        elif action == "restore":
            db.executemany(
                "INSERT OR REPLACE INTO profiles VALUES(:address,:alias,:description,:category)",
                data["profiles"],
            )
            db.execute(
                "INSERT OR REPLACE INTO settings VALUES('maps',?)",
                (json.dumps(data["maps"]),),
            )
        elif action in ("clear", "delete"):
            for table in (
                "profiles",
                "completed",
                "visits",
                "events",
                "metadata",
                "signals",
                "lessons",
                "spans",
            ):
                db.execute(
                    "DELETE FROM "
                    + table
                    + (" WHERE address=?" if action == "delete" else ""),
                    (data,) if action == "delete" else (),
                )
            if action == "clear":
                db.execute("DELETE FROM settings")
                db.execute("DELETE FROM daily")
                db.execute("DELETE FROM runs")
        elif action == "compact":
            db.execute("VACUUM")


MIN_OBSERVED = 24 * 3600
MIN_DAY_NIGHT = 4 * 3600
MAX_CATCHUP = 15 * 60


def day_night_covered(run):
    return min(run["night"], run["observed"] - run["night"]) >= MIN_DAY_NIGHT


class Monitor(Tracker):
    def __init__(self, options, now, emit):
        super().__init__(options)
        self.emit = emit
        self.warmup = now + options.get("timeout", 120)
        self.mode = "normal"
        self.paused = 0
        self.segment = 0
        self.learning = 0
        self.one_day = False
        self.until = 0
        self.present = {}
        self.events = []
        self.completed = []
        self.meta = {}
        self.profiles = {}
        self.history = {}
        self.scanners = {}
        self.missing = {}
        self.offline = set()
        self.smooth = {}
        self.unknown = set()

    def record(self, event, now, address="", source="", rssi=None, previous=""):
        profile = self.profiles.get(address, {})
        msg = {
            "ts": now,
            "event": event,
            "address": address,
            "source": source,
            "rssi": rssi,
            "mode": self.mode,
            "previous": previous,
        }
        if now < self.warmup and event in (
            "arrived",
            "adapter_enter",
            "unknown_device",
            "signal_high",
        ):
            return
        self.events.append(msg)
        control = event in ("mode_changed", "learning_finished")
        if control or (
            now >= self.warmup
            and self.mode not in ("maintenance", "disabled")
            # A short learning overrun must not prolong the alert mute.
            and (self.mode != "learning" or (self.paused or now) >= self.until)
            and profile.get("category") != "ignored"
        ):
            self.emit(
                {
                    **msg,
                    "alias": profile.get("alias", ""),
                    "category": profile.get("category", "unknown"),
                }
            )

    def set_mode(self, mode, now):
        old = self.mode
        if mode == old:
            return
        self.mode = mode
        if old == "learning":
            self.until = min(self.until, self.paused or now)
            self.paused = 0
        if mode == "learning":
            self.segment = self.learning = now
            days = self.options.get("learn_days", 7)
            self.one_day = days == 1
            self.until = now + days * 86400
        if mode == "disabled":
            self.live.clear()
            self.present.clear()
            self.smooth.clear()
            self.unknown.clear()
        if old == "disabled":
            self.warmup = now + self.options.get("timeout", 120)
        self.record("mode_changed", now, previous=old)

    def catchup_deadline(self, now, run):
        """Return the fixed upper bound only while a short gap is recoverable."""
        if (
            self.mode != "learning"
            or self.paused
            or not self.one_day
            or now < self.until
            or not run
            or run["legacy"]
            or not day_night_covered(run)
        ):
            return 0
        deadline = self.until + MAX_CATCHUP
        missing = MIN_OBSERVED - run["observed"]
        return deadline if 0 < missing <= deadline - now else 0

    def adjust(self, action, now):
        if self.mode != "learning":
            raise ValueError("No active session")
        if action == "pause" and not self.paused:
            self.paused = now
        elif action == "resume" and self.paused:
            self.until += now - self.paused
            self.segment = now
            self.paused = 0
        elif action == "extend":
            self.one_day = False
            self.until += 86400
        else:
            raise ValueError("Invalid phase change")

    def state(self):
        return {
            "paused": self.paused,
            "segment": self.segment,
            "mode": self.mode,
            "learning": self.learning,
            "one_day": self.one_day,
            "until": self.until,
        }

    def ingest(self, address, src, name, rssi, now, company="", kind=""):
        o = self.options
        if self.mode == "disabled" or src in o.get("excluded", []):
            return
        cfg = o.get("calibration", {}).get(src, {})
        if not -127 <= rssi <= 0:
            return
        rssi = min(0, max(-127, rssi + cfg.get("offset", 0)))
        if rssi < o.get("floors", {}).get(src, o.get("floor", -90)):
            return
        key = address, src
        old = self.live.get(key)
        window = cfg.get("smoothing", o.get("smoothing", 10))
        if old and window:
            alpha = 1 - math.exp(-max(0.01, now - old[0]) / window)
            rssi = self.smooth.get(key, old[1]) * (1 - alpha) + rssi * alpha
        self.smooth[key] = rssi
        rssi = round(rssi)
        if company or kind:
            old_meta = self.meta.get(address, ("", ""))
            self.meta[address] = (company or old_meta[0], kind or old_meta[1])
        previous = self.history.get(address, {}).get("last")
        recovering = address in self.unknown
        self.unknown.discard(address)
        if address not in self.present:
            self.present[address] = {
                "start": now,
                "last": now,
                "best": src,
                "previous": "",
                "long": False,
                "candidate": "",
                "since": now,
            }
            if not recovering and now >= self.warmup:
                self.present[address]["entry_source"] = src
            for event, condition in (
                ("arrived", True),
                ("new_device", previous is None and address not in self.profiles),
                (
                    "returned",
                    previous is not None
                    and now - previous >= o.get("return_hours", 24) * 3600,
                ),
                (
                    "unknown_device",
                    self.profiles.get(address, {}).get("category", "unknown")
                    == "unknown",
                ),
            ):
                if (
                    not recovering
                    and condition
                    and self.allowed((address, ""), event, now)
                ):
                    self.record(event, now, address, src, rssi)
        self.present[address]["last"] = now
        for event in self.receive(address, src, name, rssi, now):
            self.record(event, now, address, src, rssi)

    def tick(self, now, active):
        if self.mode == "disabled":
            return
        o = self.options
        self.scanners.update(active)
        for src in self.scanners:
            if src in active:
                self.missing.pop(src, None)
                if src in self.offline:
                    self.offline.remove(src)
                    self.record("scanner_online", now, source=src)
            elif (
                now - self.missing.setdefault(src, now) >= o.get("outage", 30)
                and src not in self.offline
            ):
                self.offline.add(src)
                self.record("scanner_offline", now, source=src)
        for addr, src, rssi in self.expire(now, active):
            self.record("adapter_leave", now, addr, src, rssi)
        self.smooth = {k: v for k, v in self.smooth.items() if k in self.live}
        grouped = {}
        for (addr, src), (_, rssi) in self.live.items():
            grouped.setdefault(addr, {})[src] = rssi
        for addr, p in list(self.present.items()):
            signals = grouped.get(addr, {})
            best = p["best"]
            if not signals and best not in active:
                self.unknown.add(addr)
                del self.present[addr]
                continue
            if not signals and now - p["last"] >= o.get("timeout", 120):
                if "entry_source" in p:
                    self.completed.append(
                        (addr, p["start"], now, p["entry_source"], best, p["last"])
                    )
                if self.allowed((addr, ""), "departed", now):
                    self.record("departed", now, addr, best)
                del self.present[addr]
                continue
            if not signals:
                continue
            top = max(signals, key=signals.get)
            if top != best and (
                best not in signals
                or signals[top] - signals[best] >= o.get("margin", 5)
            ):
                if p["candidate"] != top:
                    p.update(candidate=top, since=now)
                if now - p["since"] >= o.get("hold", 15):
                    p.update(previous=best, best=top, candidate="")
                    if self.allowed((addr, top), "scanner_changed", now):
                        self.record(
                            "scanner_changed", now, addr, top, signals[top], best
                        )
            else:
                p["candidate"] = ""
            if not p["long"] and p["last"] - p["start"] >= o.get("dwell", 300):
                p["long"] = True
                if self.allowed((addr, ""), "dwell", now):
                    self.record("dwell", now, addr, top, signals[top])

    def distance(self, source, rssi):
        c = self.options.get("calibration", {}).get(source, {})
        return round(
            10
            ** (
                (c.get("reference", self.options.get("reference", -59)) - rssi)
                / (10 * c.get("attenuation", self.options.get("attenuation", 2)))
            ),
            1,
        )


def migrate_learning(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version > 5:
        raise ValueError("Database created by newer HomeSentinel")
    if version == 5:
        return
    db.execute(
        """CREATE TABLE IF NOT EXISTS runs(session REAL PRIMARY KEY,finish REAL,gap INTEGER,legacy INTEGER,observed REAL DEFAULT 0,night REAL DEFAULT 0,tick REAL DEFAULT 0)"""
    )
    db.execute("""INSERT OR IGNORE INTO runs(session,finish,gap,legacy)
        SELECT session,max(last),1800,1 FROM lessons GROUP BY session""")
    db.execute("""CREATE TABLE IF NOT EXISTS spans(session REAL,address TEXT,source TEXT,segment REAL,first REAL,last REAL,hour INTEGER,
        low INTEGER,high INTEGER,total REAL,n INTEGER,name TEXT,company TEXT,
        PRIMARY KEY(session,address,source,segment,first)) WITHOUT ROWID""")
    db.execute(
        "CREATE INDEX IF NOT EXISTS span_end ON spans(session,address,source,last DESC)"
    )
    db.execute("CREATE INDEX IF NOT EXISTS address_events ON events(address,event,ts)")
    db.execute("CREATE INDEX IF NOT EXISTS lesson_end ON lessons(last)")
    db.execute("PRAGMA user_version=5")


def observe(db, session, now, options):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    zone = ZoneInfo(options.get("_timezone", "UTC"))
    hour = datetime.fromtimestamp(now, zone).hour
    db.execute(
        "INSERT OR IGNORE INTO runs(session,finish,gap,legacy) VALUES(?,?,?,0)",
        (session, now, options.get("gap", 1800)),
    )
    tick = db.execute("SELECT tick FROM runs WHERE session=?", (session,)).fetchone()[0]
    # Never count the tail of a pause when the first resumed tick arrives.
    baseline = max(tick or session, options.get("_segment", session))
    seconds = min(6, max(0, now - baseline)) if options.get("_receiving", True) else 0
    db.execute(
        "UPDATE runs SET tick=?,finish=max(finish,?),observed=observed+?,night=night+? WHERE session=?",
        (now, now, seconds, seconds if hour < 6 or hour >= 22 else 0, session),
    )
    return zone


def record_span(
    db, session, addr, src, start, last, hour, name, low, peak, total, count, options
):
    prior = db.execute(
        "SELECT first,last,segment FROM spans WHERE session=? AND address=? AND source=? ORDER BY last DESC LIMIT 1",
        (session, addr, src),
    ).fetchone()
    segment = options.get("_segment", session)
    if (
        prior
        and prior[2] == segment
        and start - prior[1]
        < min(options.get("timeout", 120), options.get("gap", 1800))
        and int(last // 3600) == int(prior[1] // 3600)
    ):
        db.execute(
            """UPDATE spans SET last=?,low=min(low,?),high=max(high,?),total=total+?,n=n+?,name=coalesce(nullif(?,''),name),
        company=coalesce((select nullif(company,'') from metadata where address=?),company)
        WHERE session=? AND address=? AND source=? AND segment=? AND first=?""",
            (
                last,
                low,
                peak,
                total,
                count,
                name,
                addr,
                session,
                addr,
                src,
                segment,
                prior[0],
            ),
        )
    else:
        db.execute(
            """INSERT INTO spans VALUES(?,?,?,?,?,?,?,?,?,?,?,?,(SELECT company FROM metadata WHERE address=?))""",
            (
                session,
                addr,
                src,
                segment,
                start,
                last,
                hour,
                low,
                peak,
                total,
                count,
                name,
                addr,
            ),
        )


def learning_report(path, session, excluded=()):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        run = db.execute("SELECT * FROM runs WHERE session=?", (session,)).fetchone()
        if not run:
            return {"rows": [], "run": None}
        rows = {}
        for r in db.execute("SELECT * FROM lessons WHERE session=?", (session,)):
            if r["source"] in excluded:
                continue
            a = r["address"]
            item = rows.setdefault(
                a,
                {
                    "address": a,
                    "sources": {},
                    "days": set(),
                    "samples": 0,
                    "night": 0,
                    "first": r["first"],
                    "last": r["last"],
                    "hours": [0] * 24,
                    "segments": [],
                    "name": "",
                    "company": "",
                },
            )
            item["first"] = min(item["first"], r["first"])
            item["last"] = max(item["last"], r["last"])
            item["days"].add(r["day"])
            item["samples"] += r["n"]
            item["night"] += r["night"]
            src = item["sources"].setdefault(
                r["source"], {"samples": 0, "total": 0, "n": 0, "low": 0, "high": -128}
            )
            src["samples"] += r["n"]
        for r in db.execute(
            "SELECT * FROM spans WHERE session=? ORDER BY address,first", (session,)
        ):
            item = rows.get(r["address"])
            if not item or r["source"] not in item["sources"]:
                continue
            src = item["sources"][r["source"]]
            src["n"] += r["n"]
            src["low"] = min(src["low"], r["low"])
            src["high"] = max(src["high"], r["high"])
            src["total"] += r["total"]
            item["name"] = r["name"] or item["name"]
            item["company"] = r["company"] or item["company"]
            item["hours"][r["hour"]] += r["n"]
            item["segments"].append((r["first"], r["last"], r["segment"]))
        for item in rows.values():
            item["days"] = len(item["days"])
            spans = item.pop("segments")
            valid = {k: v for k, v in item["sources"].items() if v["n"]}
            n = sum(s["n"] for s in valid.values())
            item["complete"] = n == item["samples"] and not run["legacy"]
            for src in item["sources"].values():
                src["avg"] = round(src.pop("total") / src["n"], 2) if src["n"] else None
                if not src["n"]:
                    src.update(low=None, high=None)
            if n:
                best = max(valid, key=lambda k: valid[k]["avg"])
                item.update(
                    best=best,
                    avg=round(sum(s["avg"] * s["n"] for s in valid.values()) / n, 1),
                    high=max(s["high"] for s in valid.values()),
                    low=min(s["low"] for s in valid.values()),
                )
            item.update(status="insufficient", duration=None, visits=None)
            if not item["complete"]:
                continue
            end = None
            elapsed = visits = 0
            prev = None
            for first, last, segment in spans:
                if end is None or prev != segment or first - end >= run["gap"]:
                    visits += 1
                elapsed += max(0, last - max(first, end or first))
                end = max(last, end or last)
                prev = segment
            item.update(duration=elapsed, visits=visits)
            if run["observed"] < MIN_OBSERVED or not day_night_covered(run):
                continue
            item["status"] = (
                "constant"
                if elapsed >= 0.85 * run["observed"]
                else "once"
                if visits == 1
                else "night"
                if item["night"] == n
                else "day"
                if not item["night"]
                else "regular"
                if item["days"] >= 3
                else "occasional"
            )
        return {"run": dict(run), "rows": list(rows.values())}
