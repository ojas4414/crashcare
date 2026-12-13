import argparse
import asyncio
import json
import os
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

import websockets

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from theme3 import contracts, replay

PORT = 8101
URL = "http://127.0.0.1:%d" % PORT
S1_LIMIT_S, S2_LIMIT_S = 2.0, 1.0


def call(method, path, body=None):
    req = urllib.request.Request(URL + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def start(db):
    env = dict(os.environ, CRASHCARE_DEMO="1", CRASHCARE_T3_DB=db, PORT=str(PORT))
    proc = subprocess.Popen([sys.executable, "-m", "theme3.app"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            if call("GET", "/t3/health")["status"] == "ok":
                return proc
        except OSError:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("service did not start")


def event(i):
    return {"event_id": "slo-%d" % i, "camera_id": "slo-cam-%d" % i, "rule": "slo", "ts": contracts.now(), "point_id": "P%03d" % (3 * i % 150),
            "confidence": 0.8, "severity_hint": "P2", "replayed": True, "synthetic": True}


async def latencies(n):
    s1, s2 = [], []
    async with websockets.connect("ws://127.0.0.1:%d/ws/t3" % PORT) as ws:
        await ws.recv()
        await ws.recv()
        for i in range(n):
            t = time.perf_counter()
            res = await asyncio.get_running_loop().run_in_executor(None, call, "POST", "/t3/events", event(i))
            iid = res["incident"]["incident_id"]
            while json.loads(await ws.recv())["type"] != "incident.created":
                pass
            s1.append(time.perf_counter() - t)
            t = time.perf_counter()
            await asyncio.get_running_loop().run_in_executor(None, call, "POST", "/t3/incidents/%s/confirm" % iid, {})
            while True:
                msg = json.loads(await ws.recv())
                if msg["type"] == "assignment.proposed":
                    break
            s2.append(time.perf_counter() - t)
    return s1, s2


def stats(values, limit):
    ordered = sorted(values)
    within = sum(1 for v in values if v <= limit)
    return {"n": len(values), "p50_ms": round(statistics.median(values) * 1000, 1), "max_ms": round(ordered[-1] * 1000, 1),
            "within_limit": "%d of %d" % (within, len(values)), "pass": within == len(values)}


def outage(db, seconds, count):
    before = sqlite3.connect(db).execute("SELECT COUNT(*) FROM t3_events").fetchone()[0]
    lock = sqlite3.connect(db, isolation_level=None)
    lock.execute("BEGIN EXCLUSIVE")
    done = []

    def worker():
        for i in range(count):
            e = event(1000 + i)
            e["ts"] = contracts.now()
            done.append(replay.post(URL, e, 1.0)["disposition"])

    thread = threading.Thread(target=worker)
    start_at = time.perf_counter()
    thread.start()
    time.sleep(seconds)
    lock.execute("ROLLBACK")
    lock.close()
    thread.join(120)
    check = sqlite3.connect(db)
    events = check.execute("SELECT COUNT(*) FROM t3_events WHERE event_id LIKE 'slo-100%'").fetchone()[0]
    incidents = check.execute("SELECT COUNT(DISTINCT incident_id) FROM t3_events WHERE event_id LIKE 'slo-100%'").fetchone()[0]
    total = check.execute("SELECT COUNT(*) FROM t3_events").fetchone()[0] - before
    return {"outage_s": seconds, "posted": count, "accepted_responses": len(done), "event_rows": events, "incidents": incidents,
            "new_rows_total": total, "recovered_after_s": round(time.perf_counter() - start_at, 1), "pass": len(done) == count and events == count and incidents == count and total == count}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--outage", type=float, default=30.0)
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "slo-results.md"))
    a = ap.parse_args()
    folder = tempfile.mkdtemp(prefix="crashcare_slo_")
    db = os.path.join(folder, "slo.db")
    proc = start(db)
    try:
        call("POST", "/t3/demo/reset", {})
        s1, s2 = asyncio.run(latencies(a.n))
        r1, r2 = stats(s1, S1_LIMIT_S), stats(s2, S2_LIMIT_S)
        r6 = outage(db, a.outage, 5)
    finally:
        proc.kill()
    lines = [
        "# SLO gate results (Day 7)",
        "",
        "MEASURED on one machine, loopback, SQLite, the real service started by `theme3/scripts/slo_check.py` (a demo build: one user, tens of events). With this few samples a maximum is not a p99. Replayed and synthetic events. Not a performance claim for any deployment.",
        "",
        "| gate | what is timed | target | n | p50 (ms) | max (ms) | within target | result |",
        "|---|---|---|---|---|---|---|---|",
        "| S-1 | POST of an event until `incident.created` is received on `/ws/t3` | every sample within %.0f s (spec: 99%%) | %d | %s | %s | %s | %s |" % (S1_LIMIT_S, r1["n"], r1["p50_ms"], r1["max_ms"], r1["within_limit"], "PASS" if r1["pass"] else "FAIL"),
        "| S-2 | POST of confirm until `assignment.proposed` is received | every sample within %.0f s (spec: 99%%) | %d | %s | %s | %s | %s |" % (S2_LIMIT_S, r2["n"], r2["p50_ms"], r2["max_ms"], r2["within_limit"], "PASS" if r2["pass"] else "FAIL"),
        "| S-6 | events posted during a %.0f s database lock, retried by the replay client | 0 lost, 0 duplicated | %d | n/a | n/a | %d rows, %d incidents | %s |" % (r6["outage_s"], r6["posted"], r6["event_rows"], r6["incidents"], "PASS" if r6["pass"] else "FAIL"),
        "",
        "S-1 is the time to receive the message on a WebSocket client, not to paint it in a browser. Details of S-6: %s." % json.dumps(r6),
    ]
    open(a.out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if r1["pass"] and r2["pass"] and r6["pass"] else 1)


if __name__ == "__main__":
    main()
