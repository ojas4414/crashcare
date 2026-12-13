import json
import os

from theme3 import contracts, db, proposal

ACTIONS = {
    "confirm": (("REPORTED",), "CONFIRMED", "t_confirm"),
    "reject": (("REPORTED",), "REJECTED", None),
    "accept": (("CONFIRMED",), "DISPATCHED", "t_dispatch"),
    "scene": (("DISPATCHED",), "ON_SCENE", "t_scene"),
    "depart": (("ON_SCENE",), "TRANSPORTING", "t_depart"),
    "hospital": (("TRANSPORTING",), "AT_HOSPITAL", "t_hosp1"),
    "transfer": (("AT_HOSPITAL",), "TRANSFER", None),
    "capable": (("TRANSFER",), "AT_CAPABLE", "t_capable"),
    "close": (("AT_HOSPITAL", "AT_CAPABLE"), "CLOSED", None),
}


class Conflict(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code = code
        self.detail = detail


class NotFound(Exception):
    pass


def merge_window_s():
    return float(os.environ.get("MERGE_WINDOW_S", "120"))


def m1(doc):
    if doc["t0_basis"] == "report_time":
        return None
    return contracts.minutes_between(doc["ts"]["t0"], doc["ts"]["t_dispatch"])


def m2(doc):
    return contracts.minutes_between(doc["ts"]["t0"], doc["ts"]["t_capable"])


def m3(doc):
    return contracts.minutes_between(doc["ts"]["t0"], doc["ts"]["t_hosp1"])


def stamp(doc, key, at, sim_minutes):
    if sim_minutes is None:
        doc["ts"][key] = at
        return
    known = [v for k, v in doc["ts"].items() if v and k != "t0"]
    doc["ts"][key] = contracts.shift(max(known), sim_minutes)
    doc["simulated_motion"] = True


def already_applied(doc, action):
    froms, to, ts_key = ACTIONS[action]
    if doc["status"] == to:
        return True
    return ts_key is not None and doc["ts"][ts_key] is not None


def transition(doc, action, data, at):
    froms, to, ts_key = ACTIONS[action]
    if already_applied(doc, action):
        return False
    if doc["status"] not in froms:
        raise Conflict("invalid_transition", {"status": doc["status"], "action": action})
    sim = data.get("sim_minutes")
    if sim is not None and (isinstance(sim, bool) or not isinstance(sim, (int, float)) or sim < 0):
        raise ValueError("sim_minutes must be a non-negative number")
    if action == "reject":
        reason = data.get("reason", "OTHER")
        if reason not in contracts.REJECT_REASONS:
            raise ValueError("reason must be one of " + ", ".join(contracts.REJECT_REASONS))
        doc["reject_reason"] = reason
    if action == "depart":
        if data.get("crew_priority") not in contracts.CREW_PRIORITIES:
            raise ValueError("crew_priority must be RED, YELLOW or GREEN")
        doc["crew_priority"] = data["crew_priority"]
        doc["stabilise_first"] = bool(data.get("stabilise_first", False))
    if action == "hospital":
        if not isinstance(data.get("hospital_id"), str) or not isinstance(data.get("capable"), bool):
            raise ValueError("hospital_id (text) and capable (true or false) are required")
        doc["first_hospital_id"] = data["hospital_id"]
        doc["first_hospital_capable"] = data["capable"]
    if action == "transfer":
        if doc["first_hospital_capable"]:
            raise Conflict("invalid_transition", {"status": doc["status"], "action": action})
        if not isinstance(data.get("to_hospital_id"), str):
            raise ValueError("to_hospital_id is required")
        doc["transfer"] = {"needed": True, "to_hospital_id": data["to_hospital_id"]}
    if action == "close" and doc["status"] == "AT_HOSPITAL" and not doc["first_hospital_capable"]:
        raise Conflict("invalid_transition", {"status": doc["status"], "action": action})
    doc["status"] = to
    if ts_key:
        stamp(doc, ts_key, at, sim)
    if action == "hospital" and doc["first_hospital_capable"]:
        doc["ts"]["t_capable"] = doc["ts"]["t_hosp1"]
    return True


def release_ambulance(c, incident_id, at):
    rows = c.execute("SELECT ambulance_id FROM t3_ambulances WHERE incident_id=?", (incident_id,)).fetchall()
    c.execute("UPDATE t3_ambulances SET state='free', incident_id=NULL, updated_at=? WHERE incident_id=?", (at, incident_id))
    return [r["ambulance_id"] for r in rows]


def ambulance_message(c, ambulance_id):
    r = c.execute("SELECT * FROM t3_ambulances WHERE ambulance_id=?", (ambulance_id,)).fetchone()
    return ("ambulance.updated", dict(r))


def claim_ambulance(c, ambulance_id, incident_id, at):
    r = c.execute(
        "UPDATE t3_ambulances SET state='busy', incident_id=?, updated_at=? WHERE ambulance_id=? AND state='free'",
        (incident_id, at, ambulance_id),
    )
    if r.rowcount == 1:
        return
    exists = c.execute("SELECT 1 FROM t3_ambulances WHERE ambulance_id=?", (ambulance_id,)).fetchone()
    if not exists:
        raise ValueError("unknown ambulance_id")
    raise Conflict("ambulance_taken")


OVERRIDE_CODES = ("CREW_REQUEST_STABILISE_FIRST", "ROAD_BLOCKED_OR_ETA_WRONG", "HOSPITAL_CALLED_NOT_ACCEPTING", "LOCAL_PROTOCOL", "OTHER")
OVERRIDE_STATES = ("DISPATCHED", "ON_SCENE", "TRANSPORTING")


def destination_of(doc):
    a = doc.get("assignment") or {}
    return a.get("destination_hospital_id") or (a.get("recommended") or {}).get("hospital_id")


def override(c, incident_id, data, actor, at, hospital_ids):
    doc = db.get_incident(c, incident_id)
    if doc is None:
        raise NotFound(incident_id)
    if set(data) - {"to_hospital_id", "reason", "actor"}:
        raise ValueError("override accepts only to_hospital_id and reason")
    if data.get("reason") not in OVERRIDE_CODES:
        raise ValueError("reason must be one of " + ", ".join(OVERRIDE_CODES))
    to = data.get("to_hospital_id")
    if to not in hospital_ids:
        raise ValueError("to_hospital_id must be a known hospital")
    log = doc["override_log"]
    if log and log[-1]["to"] == to and log[-1]["reason"] == data["reason"] and destination_of(doc) == to:
        return doc, False, [], None
    if doc["status"] not in OVERRIDE_STATES or not doc.get("assignment"):
        raise Conflict("invalid_transition", {"status": doc["status"], "action": "override"})
    before = destination_of(doc)
    if before == to:
        raise ValueError("destination is already " + to)
    entry = {"at": at, "by": actor, "field": "destination_hospital", "from": before, "to": to, "reason": data["reason"]}
    log.append(entry)
    old_prealert = doc["assignment"].get("prealert_hospital_id")
    doc["assignment"].update({"status": "overridden", "destination_hospital_id": to, "override": entry, "prealert_hospital_id": to})
    row = c.execute("SELECT assignment_id FROM t3_assignments WHERE incident_id=? ORDER BY n DESC", (incident_id,)).fetchone()
    if row is None:
        raise Conflict("invalid_transition", {"status": doc["status"], "action": "override"})
    stored = json.loads(c.execute("SELECT doc FROM t3_assignments WHERE assignment_id=?", (row["assignment_id"],)).fetchone()["doc"])
    stored.update({"status": "overridden", "destination_hospital_id": to, "override": entry})
    c.execute("UPDATE t3_assignments SET status='overridden', updated_at=?, doc=? WHERE assignment_id=?", (at, json.dumps(stored), row["assignment_id"]))
    if not db.save_incident(c, doc, at):
        raise Conflict("version_conflict")
    db.add_timeline(c, incident_id, at, "override", actor, doc["status"], doc["status"], doc["version"], {"from": before, "to": to, "reason": data["reason"]})
    messages = [("incident.updated", contracts.operator_view(doc)), ("assignment.updated", stored)]
    return doc, True, messages, old_prealert


def act(c, incident_id, action, data, actor, at):
    doc = db.get_incident(c, incident_id)
    if doc is None:
        raise NotFound(incident_id)
    old_status = doc["status"]
    if action == "accept" and not already_applied(doc, action):
        if doc["status"] != "CONFIRMED":
            raise Conflict("invalid_transition", {"status": doc["status"], "action": action})
        if not isinstance(data.get("ambulance_id"), str):
            raise ValueError("ambulance_id is required")
    if not transition(doc, action, data, at):
        return doc, False, []
    messages = []
    if action == "accept":
        amb = data["ambulance_id"]
        proposed = proposal.propose(c, doc)
        claim_ambulance(c, amb, incident_id, at)
        n = c.execute("SELECT COUNT(*) AS n FROM t3_assignments WHERE incident_id=?", (incident_id,)).fetchone()["n"] + 1
        aid = "ASG-%s-%d" % (incident_id[4:], n)
        assignment = {"schema_version": 1, "assignment_id": aid, "incident_id": incident_id, "stage": "final",
                      "status": "accepted", "ambulance_id": amb}
        if proposed:
            assignment["proposal"] = {k: proposed[k] for k in ("nearest", "recommended", "eta_diff_min", "transfer_flag",
                                                                 "prealert_hospital_id", "reason_code", "reason", "eta_source")}
            if proposed["ambulance"] and proposed["ambulance"]["ambulance_id"] != amb:
                assignment["proposal"]["operator_chose_other_ambulance"] = True
        c.execute(
            "INSERT INTO t3_assignments (assignment_id, incident_id, n, stage, status, ambulance_id, created_at, updated_at, doc)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (aid, incident_id, n, "final", "accepted", amb, at, at, json.dumps(assignment)),
        )
        doc["ambulance_id"] = amb
        doc["assignment"] = {"assignment_id": aid, "status": "accepted", "ambulance_id": amb}
        if proposed:
            doc["assignment"].update({k: proposed[k] for k in ("recommended", "prealert_hospital_id", "transfer_flag", "reason", "eta_source")})
        payload = contracts.handoff_payload(doc, amb)
        c.execute(
            "INSERT INTO t3_handoff (handoff_id, incident_id, created_at, simulated, payload) VALUES (?,?,?,1,?)",
            (incident_id + ":1", incident_id, at, json.dumps(payload)),
        )
        messages.append(("assignment.updated", assignment))
        messages.append(ambulance_message(c, amb))
    if doc["status"] in ("CLOSED", "REJECTED"):
        for amb in release_ambulance(c, incident_id, at):
            messages.append(ambulance_message(c, amb))
    if not db.save_incident(c, doc, at):
        raise Conflict("version_conflict")
    kind = {"confirm": "confirmed", "reject": "rejected"}.get(action, "status")
    detail = {"action": action, "ts": doc["ts"]}
    if doc["simulated_motion"]:
        detail["sim"] = True
    db.add_timeline(c, incident_id, at, kind, actor, old_status, doc["status"], doc["version"], detail)
    if action == "accept":
        db.add_timeline(c, incident_id, at, "handoff", "system", None, None, doc["version"], {"simulated": True})
    messages.insert(0, ("incident.updated", contracts.operator_view(doc)))
    if action in ("confirm", "depart"):
        proposed = proposal.propose(c, doc)
        if proposed:
            messages.append(("assignment.proposed", proposed))
    return doc, True, messages


def find_merge(c, ev, speed):
    if ev["point_id"] is None:
        return None
    km = contracts.km_of(ev["point_id"])
    window = merge_window_s() / max(speed, 1e-9)
    rows = c.execute(
        "SELECT doc FROM t3_incidents WHERE source='camera' AND status NOT IN ('CLOSED','REJECTED') AND point_id IS NOT NULL"
        " ORDER BY last_event_ts DESC"
    ).fetchall()
    for r in rows:
        doc = json.loads(r["doc"])
        if abs(doc["location"]["km"] - km) > 1:
            continue
        gap = abs((contracts.parse(ev["ts"]) - contracts.parse(doc["last_event_ts"])).total_seconds())
        if gap <= window:
            return doc
    return None


def insert_event(c, event_id, source, point_id, event_ts, at, doc):
    r = c.execute(
        "INSERT INTO t3_events (event_id, source, incident_id, disposition, point_id, event_ts, received_at, doc)"
        " VALUES (?,?,NULL,NULL,?,?,?,?) ON CONFLICT(event_id) DO NOTHING",
        (event_id, source, point_id, event_ts, at, json.dumps(doc)),
    )
    return r.rowcount == 1


def finish_event(c, event_id, incident_id, disposition):
    c.execute("UPDATE t3_events SET incident_id=?, disposition=? WHERE event_id=?", (incident_id, disposition, event_id))


def existing_for(c, event_id):
    r = c.execute("SELECT incident_id FROM t3_events WHERE event_id=?", (event_id,)).fetchone()
    return db.get_incident(c, r["incident_id"]) if r and r["incident_id"] else None


def ingest_event(c, ev, at, speed=1.0):
    if not insert_event(c, ev["event_id"], "camera", ev["point_id"], ev["ts"], at, ev):
        return existing_for(c, ev["event_id"]), "duplicate", []
    doc = find_merge(c, ev, speed)
    if doc is None:
        doc = contracts.incident_from_event(ev, at)
        db.insert_incident(c, doc, at)
        db.add_timeline(c, doc["incident_id"], at, "created", "detector", None, "REPORTED", 1, {"event_id": ev["event_id"]})
        finish_event(c, ev["event_id"], doc["incident_id"], "created")
        return doc, "created", [("incident.created", contracts.operator_view(doc))]
    doc["event_count"] += 1
    doc["synthetic"] = doc.get("synthetic", False) or ev["synthetic"]
    if ev["severity_hint"] == "P2":
        doc["level"] = "P2"
    if ev["ts"] < doc["last_event_ts"]:
        if ev["ts"] < doc["ts"]["t0"]:
            doc["ts"]["t0"] = ev["ts"]
    else:
        doc["last_event_ts"] = ev["ts"]
    db.save_incident(c, doc, at)
    db.add_timeline(c, doc["incident_id"], at, "merged", "detector", doc["status"], doc["status"], doc["version"],
                    {"event_id": ev["event_id"], "event_count": doc["event_count"]})
    finish_event(c, ev["event_id"], doc["incident_id"], "merged")
    return doc, "merged", [("incident.updated", contracts.operator_view(doc))]


def ingest_call(c, call, actor, at):
    if not insert_event(c, call["event_id"], "call", call["point_id"], call["t0"] or at, at, call):
        return existing_for(c, call["event_id"]), "duplicate", []
    doc = contracts.incident_from_call(call, at)
    db.insert_incident(c, doc, at)
    db.add_timeline(c, doc["incident_id"], at, "created", actor, None, "REPORTED", 1, {"event_id": call["event_id"]})
    finish_event(c, call["event_id"], doc["incident_id"], "created")
    return doc, "created", [("incident.created", contracts.operator_view(doc))]
