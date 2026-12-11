import csv
import json
import os
import statistics
import time
import urllib.request

from nh65_segment import CACHE, haversine

HERE = os.path.dirname(os.path.abspath(__file__))
HOSPITALS = os.path.join(HERE, "..", "..", "data", "hospitals_nh65.csv")
OSRM = "https://router.project-osrm.org/table/v1/driving/"
NAKREKAL = "nakrekal_100bed"
CHUNK = 40


def load():
    pts = [(float(r["lat"]), float(r["lon"])) for r in csv.DictReader(open(os.path.join(CACHE, "samples.csv")))]
    hosp = list(csv.DictReader(open(HOSPITALS, encoding="utf8")))
    return pts, hosp


def drive_minutes(pts, dests):
    path = os.path.join(CACHE, "osrm_table.json")
    key = json.dumps([[round(p[0], 5), round(p[1], 5)] for p in pts] + [[round(d[0], 5), round(d[1], 5)] for d in dests])
    if os.path.exists(path):
        saved = json.load(open(path))
        if saved["key"] == key:
            return saved["minutes"], True
    rows = []
    try:
        for i in range(0, len(pts), CHUNK):
            part = pts[i : i + CHUNK]
            coords = ";".join("%f,%f" % (p[1], p[0]) for p in part + dests)
            url = OSRM + coords + "?sources=" + ";".join(map(str, range(len(part)))) + "&destinations=" + ";".join(str(len(part) + j) for j in range(len(dests)))
            body = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "crashcare-research/0.1"}), timeout=60))
            rows += [[None if v is None else v / 60 for v in r] for r in body["durations"]]
            time.sleep(2)
        json.dump({"key": key, "minutes": rows}, open(path, "w"))
        return rows, True
    except Exception as e:
        print("OSRM failed, straight line x1.4 at 50 km/h:", e)
        return [[haversine(p, d) * 1.4 / 50 * 60 for d in dests] for p in pts], False


def summarise(label, minutes, ed_idx, cap_idx):
    gaps, extras = 0, []
    for row in minutes:
        ed = min(ed_idx, key=lambda j: row[j])
        if ed in cap_idx:
            continue
        gaps += 1
        if cap_idx:
            extras.append(min(row[j] for j in cap_idx) - row[ed])
    m = len(minutes)
    line = "%s: N=%d of M=%d km (%.0f%%)" % (label, gaps, m, 100 * gaps / m)
    if extras:
        line += "; extra min median %.1f, max %.1f, min %.1f" % (statistics.median(extras), max(extras), min(extras))
    else:
        line += "; extra time undefined (no gap points or no capable hospital)"
    print(line)


if __name__ == "__main__":
    pts, hosp = load()
    pts = pts[:-1] if len(pts) == 151 else pts
    ed = [h for h in hosp if h["ed_24x7"] == "yes"]
    nak = [h for h in hosp if h["id"] and h["osm_id"] == "" and "Nakrekal" in h["name"]][0]
    dests = [h for h in ed] + [nak]
    coords = [(float(h["lat"]), float(h["lon"])) for h in dests]
    minutes, used_osrm = drive_minutes(pts, coords)
    print("routing:", "OSRM demo server (free-flow, car profile)" if used_osrm else "STRAIGHT LINE ESTIMATE")
    print("hospitals used as destinations:", [(h["name"], h["tier"]) for h in dests])
    n = len(ed)
    ed_idx = list(range(n))
    cap_a = [j for j in ed_idx if dests[j]["tier"] in ("T2", "T1")]
    summarise("Version A (Nakrekal unverified)", [r[:n] for r in minutes], ed_idx, cap_a)
    ed_b = ed_idx + [n]
    summarise("Version B (Nakrekal capable)", minutes, ed_b, cap_a + [n])
    summarise("Sensitivity (all confirmed-ED hospitals capable)", [r[:n] for r in minutes], ed_idx, ed_idx)
    nearest = [min(r[:n]) for r in minutes]
    print("minutes to nearest confirmed ED: median %.1f, max %.1f, share over 30 min %.0f%%, over 60 min %.0f%%" % (statistics.median(nearest), max(nearest), 100 * sum(x > 30 for x in nearest) / len(nearest), 100 * sum(x > 60 for x in nearest) / len(nearest)))
    for h in ed:
        print("nearest-ED km count", h["name"], sum(1 for r in minutes if min(range(n), key=lambda j: r[j]) == ed.index(h)))
