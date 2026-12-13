import json
import math
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "eta_matrix.json")
DETOUR = 1.3
KMH = 60.0
SPEED_FACTOR = 1.0
FAULTS = {"matrix_off": False}

_cache = {}


def load(path=PATH):
    if path not in _cache:
        try:
            _cache[path] = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            _cache[path] = None
    return _cache[path]


def set_fault(name, on):
    if name not in FAULTS:
        raise ValueError("unknown fault " + name)
    FAULTS[name] = bool(on)


def haversine_km(a, b):
    p = math.pi / 180
    h = math.sin((b[0] - a[0]) * p / 2) ** 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin((b[1] - a[1]) * p / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def straight_minutes(a, b):
    return haversine_km((a["lat"], a["lon"]), (b["lat"], b["lon"])) * DETOUR / KMH * 60


def eta_matrix(sources, targets, speed_factor=None):
    factor = SPEED_FACTOR if speed_factor is None else speed_factor
    doc = None if FAULTS["matrix_off"] else load()
    table = doc["minutes"] if doc else {}
    out, weakest = {}, "precomputed" if doc else "straightline"
    for s in sources:
        row = out[s["id"]] = {}
        for t in targets:
            if s["id"] == t["id"]:
                row[t["id"]] = 0.0
                continue
            v = table.get(s["id"], {}).get(t["id"])
            if v is None:
                v = straight_minutes(s, t)
                weakest = "straightline"
            row[t["id"]] = v / factor
    meta = dict(doc["meta"], nodes=None) if doc else {"note": "precomputed matrix unavailable"}
    meta.pop("nodes", None)
    return {"minutes": out, "source": weakest, "meta": meta}
