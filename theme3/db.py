import json
import os
import sqlite3
from contextlib import contextmanager

BUSY_TIMEOUT_S = 2

TABLES = ("t3_events", "t3_incidents", "t3_timeline", "t3_assignments", "t3_ambulances", "t3_handoff")

SCHEMA = """
CREATE TABLE IF NOT EXISTS t3_events (
    event_id TEXT PRIMARY KEY, source TEXT, incident_id TEXT, disposition TEXT,
    point_id TEXT, event_ts TEXT, received_at TEXT, doc TEXT);
CREATE INDEX IF NOT EXISTS t3_events_incident ON t3_events (incident_id);
CREATE TABLE IF NOT EXISTS t3_incidents (
    incident_id TEXT PRIMARY KEY, version INTEGER, status TEXT, level TEXT, source TEXT, point_id TEXT,
    ambulance_id TEXT, last_event_ts TEXT, created_at TEXT, updated_at TEXT, doc TEXT);
CREATE INDEX IF NOT EXISTS t3_incidents_status ON t3_incidents (status);
CREATE INDEX IF NOT EXISTS t3_incidents_point ON t3_incidents (point_id, last_event_ts);
CREATE TABLE IF NOT EXISTS t3_timeline (
    id INTEGER PRIMARY KEY AUTOINCREMENT, incident_id TEXT, at TEXT, kind TEXT, actor TEXT,
    from_status TEXT, to_status TEXT, version INTEGER, data TEXT);
CREATE INDEX IF NOT EXISTS t3_timeline_incident ON t3_timeline (incident_id, id);
CREATE TABLE IF NOT EXISTS t3_assignments (
    assignment_id TEXT PRIMARY KEY, incident_id TEXT, n INTEGER, stage TEXT, status TEXT,
    ambulance_id TEXT, created_at TEXT, updated_at TEXT, doc TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS t3_assignments_n ON t3_assignments (incident_id, n);
CREATE TABLE IF NOT EXISTS t3_ambulances (
    ambulance_id TEXT PRIMARY KEY, base_id TEXT, name TEXT, kind TEXT, point_id TEXT, lat REAL, lon REAL,
    source TEXT, state TEXT, incident_id TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS t3_handoff (
    handoff_id TEXT PRIMARY KEY, incident_id TEXT, created_at TEXT, simulated INTEGER, payload TEXT);
"""


def path():
    return os.environ.get("CRASHCARE_T3_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "t3.db")


def connect():
    c = sqlite3.connect(path(), timeout=BUSY_TIMEOUT_S, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    return c


@contextmanager
def conn(write=False):
    c = connect()
    try:
        if write:
            c.execute("BEGIN IMMEDIATE")
        yield c
        if write:
            c.execute("COMMIT")
    except BaseException:
        if c.in_transaction:
            c.execute("ROLLBACK")
        raise
    finally:
        c.close()


def init_db():
    with conn() as c:
        c.executescript(SCHEMA)


def reset_all(ambulances):
    with conn(write=True) as c:
        for t in TABLES:
            c.execute("DELETE FROM " + t)
        for a in ambulances:
            c.execute(
                "INSERT INTO t3_ambulances (ambulance_id, base_id, name, kind, point_id, lat, lon, source, state, incident_id, updated_at)"
                " VALUES (?,?,?,?,?,?,?,?, 'free', NULL, NULL)",
                (a["ambulance_id"], a["base_id"], a["name"], a["kind"], a["point_id"], a["lat"], a["lon"], a["source"]),
            )


def get_incident(c, incident_id):
    r = c.execute("SELECT doc FROM t3_incidents WHERE incident_id=?", (incident_id,)).fetchone()
    return json.loads(r["doc"]) if r else None


def insert_incident(c, doc, at):
    c.execute(
        "INSERT INTO t3_incidents (incident_id, version, status, level, source, point_id, ambulance_id, last_event_ts, created_at, updated_at, doc)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (doc["incident_id"], doc["version"], doc["status"], doc["level"], doc["source"], doc["location"]["point_id"],
         doc["ambulance_id"], doc["last_event_ts"], at, at, json.dumps(doc)),
    )


def save_incident(c, doc, at):
    old = doc["version"]
    doc["version"] = old + 1
    r = c.execute(
        "UPDATE t3_incidents SET version=?, status=?, level=?, ambulance_id=?, last_event_ts=?, updated_at=?, doc=?"
        " WHERE incident_id=? AND version=?",
        (doc["version"], doc["status"], doc["level"], doc["ambulance_id"], doc["last_event_ts"], at,
         json.dumps(doc), doc["incident_id"], old),
    )
    return r.rowcount == 1


def add_timeline(c, incident_id, at, kind, actor, from_status, to_status, version, data=None):
    c.execute(
        "INSERT INTO t3_timeline (incident_id, at, kind, actor, from_status, to_status, version, data) VALUES (?,?,?,?,?,?,?,?)",
        (incident_id, at, kind, actor, from_status, to_status, version, json.dumps(data or {})),
    )


def timeline(c, incident_id):
    rows = c.execute("SELECT * FROM t3_timeline WHERE incident_id=? ORDER BY id", (incident_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["data"] = json.loads(d["data"])
        out.append(d)
    return out


def list_incidents(c, open_only=False):
    q = "SELECT doc FROM t3_incidents"
    if open_only:
        q += " WHERE status NOT IN ('CLOSED','REJECTED')"
    return [json.loads(r["doc"]) for r in c.execute(q + " ORDER BY created_at, incident_id")]


def list_ambulances(c):
    return [dict(r) for r in c.execute("SELECT * FROM t3_ambulances ORDER BY ambulance_id")]


def last_event_at(c):
    r = c.execute("SELECT MAX(received_at) AS m FROM t3_events").fetchone()
    return r["m"]
