import csv
import json
import os
import time
import urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "..", "data")
OUT = os.path.join(HERE, "..", "data", "eta_matrix.json")
SAMPLES = os.path.join(HERE, "cache", "samples.csv")
OSRM = "https://router.project-osrm.org/table/v1/driving/"
SRC_CHUNK, DST_CHUNK = 20, 80


def nodes():
    out = []
    for i, r in enumerate(csv.DictReader(open(SAMPLES))):
        if i < 150:
            out.append(("P%03d" % i, float(r["lat"]), float(r["lon"])))
    by_id = {r["id"]: r for r in csv.DictReader(open(os.path.join(DATA, "hospitals_nh65.csv"), encoding="utf8"))}
    for r in csv.DictReader(open(os.path.join(DATA, "hospital_tier_overlay.csv"), encoding="utf8")):
        h = by_id[r["hospital_id"]]
        out.append((h["id"], float(h["lat"]), float(h["lon"])))
    return out


def table(rows, cols):
    coords = ";".join("%f,%f" % (n[2], n[1]) for n in rows + cols)
    url = OSRM + coords + "?sources=" + ";".join(map(str, range(len(rows)))) + "&destinations=" + ";".join(str(len(rows) + j) for j in range(len(cols)))
    req = urllib.request.Request(url, headers={"User-Agent": "crashcare-research/0.1"})
    return json.load(urllib.request.urlopen(req, timeout=60))["durations"]


def main():
    ns = nodes()
    minutes = {n[0]: {} for n in ns}
    for i in range(0, len(ns), SRC_CHUNK):
        rows = ns[i : i + SRC_CHUNK]
        for j in range(0, len(ns), DST_CHUNK):
            cols = ns[j : j + DST_CHUNK]
            for src, line in zip(rows, table(rows, cols)):
                for dst, v in zip(cols, line):
                    if v is not None and src[0] != dst[0]:
                        minutes[src[0]][dst[0]] = round(v / 60, 1)
            time.sleep(2)
    meta = {
        "engine": "OSRM public demo server (router.project-osrm.org), profile driving (car), free-flow",
        "osm_snapshot": "not published by the demo server; matrix built on the build date",
        "built": date.today().isoformat(),
        "nodes": {n[0]: [n[1], n[2]] for n in ns},
        "points": 150,
        "hospitals": [n[0] for n in ns[150:]],
        "directional": True,
    }
    json.dump({"meta": meta, "minutes": minutes}, open(OUT, "w"), separators=(",", ":"))
    pairs = sum(len(v) for v in minutes.values())
    print("wrote %s: %d nodes, %d pairs" % (OUT, len(ns), pairs))


main()
