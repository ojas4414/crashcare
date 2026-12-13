DEFAULTS = {
    "mode": "capable",
    "caps": {"red": {"abs": 60, "extra": 30}, "yellow": {"abs": 60, "extra": 20}},
    "margin": {"red": 10, "yellow": 15},
    "crew_priority": None,
    "stabilise_first": False,
    "scene_min": 12,
    "refer_delay_min": 90,
    "redispatch_min": 0,
    "dispatch_min": None,
    "ambulance_eta_min": None,
}
PRIORITY = {"P1": "RED", "P2": "YELLOW", "UNKNOWN": "YELLOW", "P3": "GREEN"}
SELECTABLE = ("T1", "T2", "T3")


def merged(params, base=None):
    out = {}
    for k, v in (DEFAULTS if base is None else base).items():
        out[k] = merged({}, v) if isinstance(v, dict) else v
    for k, v in (params or {}).items():
        out[k] = merged(v, out[k]) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def level_used(incident, params):
    colour = params["crew_priority"] or incident.get("crew_priority")
    if colour:
        return colour, "final"
    return PRIORITY[incident["level"]], "provisional"


def stabilise_first(incident, params):
    return bool(params["stabilise_first"] or incident.get("stabilise_first"))


def open_ed(h):
    return h.get("ed_24x7") == "yes"


def pick(hospital, minutes):
    return {"hospital_id": hospital["id"], "tier": hospital["tier"], "eta_min": round(minutes, 1),
            "designated": bool(hospital.get("designated"))}


def choose_destination(colour, hospitals, from_scene, params, stabilise=False):
    ranked = sorted((h for h in hospitals if h["tier"] in SELECTABLE and open_ed(h) and h["id"] in from_scene), key=lambda h: (from_scene[h["id"]], h["id"]))
    if not ranked:
        return None
    n = ranked[0]
    n_eta = from_scene[n["id"]]
    base = {"nearest": pick(n, n_eta), "prealert": None}

    def done(h, code, extra=None):
        d = dict(base, recommended=pick(h, from_scene[h["id"]]), reason_code=code, caps=None, margin=None)
        d["transfer_flag"] = code in ("cap_exceeded", "no_capable_found", "stabilise_first") and h["tier"] not in ("T1", "T2")
        d.update(extra or {})
        return d

    if params["mode"] == "nearest":
        return done(n, "mode_nearest")
    capable = [h for h in ranked if h["tier"] in ("T1", "T2")]
    if stabilise:
        return done(n, "stabilise_first", {"prealert": capable[0]["id"] if capable and capable[0]["id"] != n["id"] else None})
    if colour == "GREEN":
        return done(n, "green_nearest")
    key = "red" if colour == "RED" else "yellow"
    caps, margin = params["caps"][key], params["margin"][key]
    if not capable:
        return done(n, "no_capable_found", {"caps": caps, "margin": margin})
    c = capable[0]
    c_eta = from_scene[c["id"]]
    within = [h for h in capable if from_scene[h["id"]] <= caps["abs"] and from_scene[h["id"]] - n_eta <= caps["extra"]]
    if not within or c is not within[0]:
        return done(n, "cap_exceeded", {"prealert": c["id"], "caps": caps, "margin": margin})
    best = c
    for h in within:
        if h.get("designated") and from_scene[h["id"]] <= c_eta + margin:
            best = h
            break
    code = "designated_preferred" if best is not c else "capable_within_caps"
    return done(best, code, {"caps": caps, "margin": margin})


def sentence(d, colour, stage):
    n, r = d["nearest"], d["recommended"]
    code, caps = d["reason_code"], d["caps"]
    diff = round(r["eta_min"] - n["eta_min"], 1)
    where = "%s (assumed %s), about %.0f min (free-flow estimate)" % (r["hospital_id"], r["tier"], r["eta_min"])
    who = "Crew priority %s" % colour if stage == "final" else "Provisional priority %s from the alert level" % colour
    if code == "mode_nearest":
        return "Nearest-hospital mode: %s." % where
    if code == "green_nearest":
        return "Recommended: %s, the nearest emergency department." % where
    if code == "stabilise_first":
        tail = "; transfer flagged, pre-alert %s" % d["prealert"] if r["tier"] not in ("T1", "T2") and d["prealert"] else ""
        return "Stabilise-first is set. Recommended: %s, the nearest emergency department%s." % (where, tail)
    if code == "no_capable_found":
        return "No T2-or-above hospital is in the ETA data. Recommended: %s, the nearest emergency department; transfer flagged." % where
    if code == "cap_exceeded":
        return ("%s. The nearest capable hospital %s is about %.0f min away, %.0f min further than the nearest emergency department %s (assumed %s); "
                "the limits are %d min away and %d min further, so recommended: %s; transfer flagged."
                % (who, d["prealert"], d["capable_eta"], d["capable_eta"] - n["eta_min"], n["hospital_id"], n["tier"],
                   caps["abs"], caps["extra"], n["hospital_id"]))
    if r["hospital_id"] == n["hospital_id"]:
        return "Recommended: %s. The nearest emergency department is itself assumed-capable." % where
    if code == "designated_preferred":
        return ("%s. Recommended: designated assumed-capable (%s) hospital %s, about %.0f min further than the nearest emergency department %s (assumed %s) "
                "and no more than %d min beyond the nearest capable one; within the %d min limit."
                % (who, r["tier"], r["hospital_id"], diff, n["hospital_id"], n["tier"], d["margin"], caps["extra"]))
    return ("%s. Recommended: assumed-capable (%s) hospital %s, about %.0f min further than the nearest emergency department %s (assumed %s), "
            "within the %d min limit; no inter-hospital transfer expected."
            % (who, r["tier"], r["hospital_id"], diff, n["hospital_id"], n["tier"], caps["extra"]))


def decide(incident, scene_id, hospitals, eta_matrix, params, cache=None):
    p = merged(params)
    colour, stage = level_used(incident, p)
    stab = stabilise_first(incident, p)
    key = (scene_id, colour, stab, p["mode"], repr(p["caps"]), repr(p["margin"]))
    if cache is not None and key in cache:
        return cache[key], p, colour, stage, stab
    from_scene = {h["id"]: eta_matrix["minutes"][scene_id][h["id"]] for h in hospitals if h["id"] in eta_matrix["minutes"].get(scene_id, {})}
    d = choose_destination(colour, hospitals, from_scene, p, stab)
    if d is None:
        return None, p, colour, stage, stab
    capable = [h for h in hospitals if h["tier"] in ("T1", "T2") and open_ed(h) and h["id"] in from_scene]
    if capable:
        d["capable_eta"] = min(from_scene[h["id"]] for h in capable)
    d["reason"] = sentence(d, colour, stage)
    if cache is not None:
        cache[key] = d
    return d, p, colour, stage, stab


def choose_ambulance(scene_id, ambulances, eta_matrix):
    free = [a for a in ambulances if a.get("state", "free") == "free" and a["point_id"] in eta_matrix["minutes"]]
    best = None
    for a in sorted(free, key=lambda a: a["ambulance_id"]):
        e = eta_matrix["minutes"][a["point_id"]].get(scene_id)
        if e is not None and (best is None or e < best[1]):
            best = (a, e)
    return {"ambulance_id": best[0]["ambulance_id"], "eta_to_scene_min": round(best[1], 1)} if best else None


def assign(incident, ambulances, hospitals, eta_matrix, params=None, cache=None):
    scene_id = incident["location"]["point_id"]
    d, p, colour, stage, stab = decide(incident, scene_id, hospitals, eta_matrix, params, cache)
    if d is None:
        return None
    nearest, rec = d["nearest"], d["recommended"]
    prealert = d["prealert"] or (rec["hospital_id"] if rec["tier"] in ("T1", "T2") else None)
    return {
        "schema_version": 1, "incident_id": incident["incident_id"], "stage": stage, "status": "proposed",
        "ambulance": choose_ambulance(scene_id, ambulances, eta_matrix),
        "nearest": nearest, "recommended": rec,
        "eta_diff_min": round(rec["eta_min"] - nearest["eta_min"], 1),
        "transfer_flag": d["transfer_flag"], "prealert_hospital_id": prealert,
        "reason_code": d["reason_code"], "reason": d["reason"],
        "inputs": {"level_used": colour, "crew_priority": p["crew_priority"] or incident.get("crew_priority"),
                   "stabilise_first": stab, "caps": d["caps"], "margin_min": d["margin"], "tier_required": "T3" if colour == "GREEN" else "T2"},
        "eta_source": eta_matrix["source"], "override": None,
    }


def outcome(hospital_id, scene_id, depart, hospitals, eta_matrix, params):
    by_id = {h["id"]: h for h in hospitals}
    minutes = eta_matrix["minutes"]
    m3 = depart + minutes[scene_id][hospital_id]
    if by_id[hospital_id]["tier"] in ("T1", "T2"):
        return {"hospital_id": hospital_id, "capable": True, "m2_min": round(m3, 1), "m3_min": round(m3, 1)}
    onward = [minutes[hospital_id][h["id"]] for h in hospitals if h["tier"] in ("T1", "T2") and open_ed(h) and h["id"] in minutes[hospital_id]]
    m2 = m3 + params["refer_delay_min"] + params["redispatch_min"] + min(onward) if onward else None
    return {"hospital_id": hospital_id, "capable": False, "m2_min": None if m2 is None else round(m2, 1), "m3_min": round(m3, 1)}


def compare_destinations(incident, scene_point_id, hospitals, eta_matrix, params=None, cache=None):
    d, p, colour, stage, stab = decide(incident, scene_point_id, hospitals, eta_matrix, params, cache)
    if d is None:
        return None
    ts = incident.get("ts") or {}
    dispatch = p["dispatch_min"]
    if dispatch is None:
        dispatch = _minutes(ts.get("t0"), ts.get("t_dispatch")) or 0.0
    amb = p["ambulance_eta_min"] or 0.0
    depart = dispatch + amb + p["scene_min"]
    nearest = outcome(d["nearest"]["hospital_id"], scene_point_id, depart, hospitals, eta_matrix, p)
    direct = outcome(d["recommended"]["hospital_id"], scene_point_id, depart, hospitals, eta_matrix, p)
    gain = None if nearest["m2_min"] is None or direct["m2_min"] is None else round(nearest["m2_min"] - direct["m2_min"], 1)
    return {"nearest": nearest, "direct": direct, "gain_m2_min": gain,
            "cost_m3_min": round(direct["m3_min"] - nearest["m3_min"], 1), "reason_code": d["reason_code"]}


def _minutes(a, b):
    if a is None or b is None:
        return None
    from theme3 import contracts
    return contracts.minutes_between(a, b)
