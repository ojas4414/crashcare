import math
import random

from theme3 import eta, rules, seed
from theme3.simulator import params as P

ARMS = ("baseline", "detection_only", "matching_only", "full")
MODE = {"baseline": "nearest", "detection_only": "nearest", "matching_only": "capable", "full": "capable"}
CAMERA = ("detection_only", "full")
REGIMES = ("E3-calibrated", "NHAI-rule")


def world():
    nodes = eta.load()["meta"]["nodes"]
    items = [{"id": i, "lat": v[0], "lon": v[1]} for i, v in nodes.items()]
    matrix = eta.eta_matrix(items, items)
    if matrix["source"] != "precomputed":
        raise RuntimeError("an ETA pair fell back to a straight-line estimate; the simulator refuses to run")
    return {"matrix": matrix, "hospitals": seed.hospitals(), "ambulances": seed.ambulances(), "points": sorted(seed.crash_points())}


def draws(seed_no, i, n_amb):
    r = random.Random(seed_no * 1000003 + i)
    return {"point": r.randrange(150), "hour": r.random() * 24, "serious": r.random(), "z": r.gauss(0, 1),
            "handling": r.random(), "confirm": r.random(), "covered": r.random(), "detected": r.random(),
            "busy": [r.random() for _ in range(n_amb)], "entrap": r.random(), "mobil": r.random(),
            "stabilise": r.random(), "retriage": r.random(), "rule": r.random()}


def between(pair, u):
    return pair[0] + (pair[1] - pair[0]) * u


def one(w, p, d, arm, regime, cache):
    night = d["hour"] >= 18 or d["hour"] < 6
    median = p["report_median_night"] if night else p["report_median_day"]
    phone = median * math.exp(p["report_sigma"] * d["z"])
    camera_ok = d["covered"] < p["coverage"] and d["detected"] < p["recall"]
    report, first = phone, "phone"
    if arm in CAMERA and camera_ok:
        cam = p["pipeline_latency_min"] + between(p["confirm_min"], d["confirm"])
        if cam < report:
            report, first = cam, "camera"
    if regime == "NHAI-rule" and p["baseline_atms_alerts"] and p["atms_delay_min"] < report:
        report, first = p["atms_delay_min"], "atms"
    m1 = report + between(p["handling_min"], d["handling"])
    ambulances = [dict(a, state="busy" if d["busy"][k] < p["busy"] else "free") for k, a in enumerate(w["ambulances"])]
    scene = w["points"][d["point"]]
    level = "UNKNOWN" if first == "camera" else p["phone_level"]
    crew = None
    if p["use_crew_priority"]:
        crew = "GREEN" if d["retriage"] < p["undertriage"] else "RED"
    inc = {"incident_id": "SIM", "level": level, "location": {"point_id": scene}, "crew_priority": crew,
           "stabilise_first": d["stabilise"] < p["stabilise_share"], "ts": {}}
    base = {"mode": MODE[arm], "caps": p["caps"], "margin": p["margin"], "refer_delay_min": p["refer_delay_min"],
            "redispatch_min": p["redispatch_min"], "scene_min": p["scene_min"] + (p["entrapment_extra_min"] if d["entrap"] < p["entrapment_share"] else 0.0)}
    a = rules.assign(inc, ambulances, w["hospitals"], w["matrix"], base, cache)
    eta_amb = a["ambulance"]["eta_to_scene_min"] if a["ambulance"] else p["no_ambulance_eta_min"]
    if regime == "E3-calibrated":
        eta_amb += between(p["mobilisation_min"], d["mobil"])
    elif d["rule"] < p["nhai_share"]:
        eta_amb = min(eta_amb, 10.0)
    res = rules.compare_destinations(inc, scene, w["hospitals"], w["matrix"], dict(base, dispatch_min=m1, ambulance_eta_min=eta_amb), cache)
    out = res["direct"]
    return {"arm": arm, "night": night, "m1": m1, "scene": m1 + eta_amb, "m2": out["m2_min"], "m3": out["m3_min"],
            "moved": res["direct"]["hospital_id"] != res["nearest"]["hospital_id"], "gain": res["gain_m2_min"],
            "cost": res["cost_m3_min"], "nearest_capable": res["nearest"]["capable"]}


def run(w, p, regime, hospitals=None):
    w = dict(w, hospitals=hospitals or w["hospitals"])
    cache = {}
    rows = {arm: [] for arm in ARMS}
    for s in range(p["seeds"]):
        for i in range(p["crashes"]):
            d = draws(s, i, len(w["ambulances"]))
            if d["serious"] >= p["serious_share"]:
                continue
            for arm in ARMS:
                rows[arm].append(one(w, p, d, arm, regime, cache))
    return rows


def quantile(values, q):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    return values[min(len(values) - 1, int(math.ceil(q * len(values))) - 1)]


def summary(rows, key, night=None):
    vals = [r[key] for r in rows if night is None or r["night"] == night]
    return {"n": len(vals), "median": quantile(vals, 0.5), "p90": quantile(vals, 0.9)}


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def matching(rows):
    mine = rows["full"]
    moved = [r for r in mine if r["moved"]]
    unmatched = [r for r in mine if not r["nearest_capable"]]
    n = len(mine)
    return {"n": n, "p_not_capable": len(unmatched) / n if n else None, "p_moved": len(moved) / n if n else None,
            "capability_share": (sum(1 for r in moved if not r["nearest_capable"]) / len(moved)) if moved else None,
            "share_worse": (sum(1 for r in moved if r["gain"] is not None and r["gain"] < 0) / len(moved)) if moved else None,
            "gain_given_moved": mean(r["gain"] for r in moved), "cost_given_moved": mean(r["cost"] for r in moved),
            "mean_gain": mean(r["gain"] for r in mine), "mean_cost": mean(r["cost"] for r in mine)}


def break_even_d(w, p, hospitals):
    m = matching(run(w, dict(p, refer_delay_min=0.0), "E3-calibrated", hospitals))
    if not m["capability_share"]:
        return None
    return (m["cost_given_moved"] - m["gain_given_moved"]) / m["capability_share"]
