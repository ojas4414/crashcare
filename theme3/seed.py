import csv
import json
import os

from theme3 import eta

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HOSPITALS = os.path.join(ROOT, "data", "hospitals_nh65.csv")
OVERLAY = os.path.join(ROOT, "data", "hospital_tier_overlay.csv")
AMBULANCES = os.path.join(ROOT, "theme3", "data", "ambulances.csv")
CAPABLE = ("T1", "T2")


def rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def crash_points():
    doc = eta.load()
    if not doc:
        return {}
    return {k: v for k, v in doc["meta"]["nodes"].items() if k.startswith("P")}


def hospitals():
    base = {r["id"]: r for r in rows(HOSPITALS)}
    out = []
    for o in rows(OVERLAY):
        h = dict(base[o["hospital_id"]])
        h["tier"], h["ed_24x7"] = o["assumed_tier"], o["assumed_ed_24x7"]
        h["designated"] = o["assumed_designated"] == "yes"
        h["tier_label"] = "assumed"
        h["capable"] = h["tier"] in CAPABLE
        h["lat"], h["lon"] = float(h["lat"]), float(h["lon"])
        out.append(h)
    return out


def ambulances():
    return rows(AMBULANCES)
