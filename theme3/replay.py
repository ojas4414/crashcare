import argparse
import glob
import json
import os
import sys
import time
import urllib.error
import urllib.request

from theme3 import contracts


def load(directory):
    events = []
    for path in sorted(glob.glob(os.path.join(directory, "*.json"))):
        with open(path) as f:
            data = json.load(f)
        events += data if isinstance(data, list) else [data]
    return sorted(events, key=lambda e: e["ts"])


def rebase(events, at):
    if not events:
        return []
    first = events[0]
    lag = contracts.minutes_between(first["ts"], first.get("detected_at", first["ts"])) or 0
    start = contracts.shift(at, -lag)
    delta = contracts.parse(start) - contracts.parse(first["ts"])
    out = []
    for e in events:
        e = dict(e)
        e["ts"] = contracts.fmt(contracts.parse(e["ts"]) + delta)
        if e.get("detected_at"):
            e["detected_at"] = contracts.fmt(contracts.parse(e["detected_at"]) + delta)
        e["replayed"] = True
        out.append(e)
    return out


def post(url, event, speed):
    req = urllib.request.Request(
        url + "/t3/events", json.dumps(event).encode(),
        {"Content-Type": "application/json", "X-Replay-Speed": str(speed)},
    )
    for wait in (1, 2, 4, 8, 10, 10, 10, 10, 10, 10, None):
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code < 500 or wait is None:
                raise
        except urllib.error.URLError:
            if wait is None:
                raise
        time.sleep(wait)


def run(directory, url, speed):
    original = load(directory)
    events = rebase(original, contracts.now())
    previous = None
    for orig, e in zip(original, events):
        if previous is not None:
            time.sleep(max(contracts.minutes_between(previous, orig["ts"]) * 60 / speed, 0))
        previous = orig["ts"]
        result = post(url, e, speed)
        print(e["event_id"], result["disposition"], result["incident"]["incident_id"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("directory")
    ap.add_argument("--url", default="http://127.0.0.1:8100")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()
    run(a.directory, a.url, a.speed)
