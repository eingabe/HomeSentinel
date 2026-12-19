"""SQLite operations run only on a worker thread."""

import json
import math
import os
import sqlite3
from contextlib import closing


def update(path, samples, now, options, events=(), metadata=None, learning=0):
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
                from zoneinfo import ZoneInfo

                hour = datetime.fromtimestamp(
                    last, ZoneInfo(options.get("_timezone", "UTC"))
                ).hour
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
        db.execute(
            "DELETE FROM lessons WHERE last<?",
            (now - options.get("lesson_days", 30) * 86400,),
        )
        db.execute(
            "DELETE FROM visits WHERE last < ?",
            (now - options.get("days", 30) * 86400,),
        )
        db.execute(
            "DELETE FROM events WHERE ts<?",
            (now - options.get("event_days", 30) * 86400,),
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


def dashboard(path, since=0, excluded=()):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        return {
            "events": [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM events ORDER BY ts DESC,rowid DESC LIMIT 500"
                )
            ],
            "profiles": {
                r["address"]: dict(r) for r in db.execute("SELECT * FROM profiles")
            },
            "stats": {
                r["address"]: dict(r)
                for r in db.execute("""SELECT address,min(start) first,max(last) last,count(*) visits,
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


def read_extra(path, kind, start=0, end=0, addr=""):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        if kind == "signals":
            return [
                dict(r)
                for r in db.execute(
                    """SELECT * FROM signals WHERE ts BETWEEN ? AND ? AND (?='' OR address=?) ORDER BY ts LIMIT 20001""",
                    (start, end, addr, addr),
                )
            ]
        if kind == "history":
            return [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM visits WHERE address=? ORDER BY last DESC LIMIT 1000",
                    (addr,),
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
        if action in ("mode", "maps"):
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
                "visits",
                "events",
                "metadata",
                "signals",
                "lessons",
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
        elif action == "compact":
            db.execute("VACUUM")


class Monitor(Tracker):
    def __init__(self, options, now, emit):
        super().__init__(options)
        self.emit = emit
        self.warmup = now + options.get("timeout", 120)
        self.mode = "normal"
        self.learning = 0
        self.until = 0
        self.present = {}
        self.events = []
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
        self.events.append(msg)
        control = event in ("mode_changed", "learning_finished")
        if control or (
            now >= self.warmup
            and self.mode not in ("learning", "maintenance", "disabled")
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
            self.until = min(self.until, now)
        if mode == "learning":
            self.learning = now
            self.until = now + self.options.get("learn_days", 7) * 86400
        if mode == "disabled":
            self.live.clear()
            self.present.clear()
            self.smooth.clear()
            self.unknown.clear()
        if old == "disabled":
            self.warmup = now + self.options.get("timeout", 120)
        self.record("mode_changed", now, previous=old)

    def state(self):
        return {"mode": self.mode, "learning": self.learning, "until": self.until}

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
