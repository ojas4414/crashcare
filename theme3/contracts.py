import re
import uuid
from datetime import datetime, timezone, timedelta

LEVELS = ("P1", "P2", "P3", "UNKNOWN")
CAMERA_LEVELS = ("P2", "UNKNOWN")
CREW_PRIORITIES = ("RED", "YELLOW", "GREEN")
REJECT_REASONS = ("FALSE_ALARM", "DUPLICATE", "OTHER")
MECHANISM_FLAGS = ("two_wheeler", "pedestrian", "cyclist", "car", "heavy_vehicle", "bus", "rollover", "fire", "ejection", "entrapment")
LABEL_MAX = 80
POINT_RE = re.compile(r"^P\d{3}$")

VIEW_KEYS = (
    "schema_version", "incident_id", "source", "source_ref", "status", "level", "level_set_by",
    "location", "camera_id", "t0_basis", "ts", "crew_priority", "stabilise_first", "ambulance_id",
    "assignment", "first_hospital_id", "first_hospital_capable", "transfer", "override_log",
    "reject_reason", "simulated_motion", "event_count", "mechanism", "casualty_count", "replayed", "synthetic", "version",
)

FORBIDDEN_KEYS = ("serious", "triage", "immediate_threat")


def fmt(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (dt.microsecond // 1000)


def now():
    return fmt(datetime.now(timezone.utc))


def parse(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def shift(s, minutes):
    return fmt(parse(s) + timedelta(minutes=minutes))


def minutes_between(a, b):
    if a is None or b is None:
        return None
    return (parse(b) - parse(a)).total_seconds() / 60


def km_of(point_id):
    return int(point_id[1:]) if point_id else None


def new_incident_id():
    return "INC-" + uuid.uuid4().hex[:6].upper()


def _time(d, key, required):
    v = d.get(key)
    if v is None:
        if required:
            raise ValueError(key + " is required")
        return None
    try:
        return fmt(parse(v))
    except (ValueError, TypeError, AttributeError):
        raise ValueError(key + " must be an ISO-8601 time")


def _text(d, key, required, maxlen=80):
    v = d.get(key)
    if v is None or v == "":
        if required:
            raise ValueError(key + " is required")
        return None
    if not isinstance(v, str) or len(v) > maxlen:
        raise ValueError("%s must be text of at most %d characters" % (key, maxlen))
    return v


def _point(d):
    v = d.get("point_id")
    if v is None:
        return None
    if not isinstance(v, str) or not POINT_RE.match(v):
        raise ValueError("point_id must look like P012")
    return v


def _number(d, key):
    v = d.get(key)
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(key + " must be a number")
    return float(v)


def validate_event(d):
    if not isinstance(d, dict):
        raise ValueError("body must be an object")
    level = d.get("severity_hint", "UNKNOWN")
    if level not in CAMERA_LEVELS:
        raise ValueError("severity_hint must be UNKNOWN or P2 for a camera")
    conf = _number(d, "confidence")
    if conf is not None and not 0 <= conf <= 1:
        raise ValueError("confidence must be between 0 and 1")
    ts = _time(d, "ts", True)
    return {
        "schema_version": 1,
        "event_id": _text(d, "event_id", True, 120),
        "camera_id": _text(d, "camera_id", True, 60),
        "rule": _text(d, "rule", False, 60),
        "ts": ts,
        "detected_at": _time(d, "detected_at", False) or ts,
        "lat": _number(d, "lat"),
        "lon": _number(d, "lon"),
        "point_id": _point(d),
        "confidence": conf,
        "severity_hint": level,
        "snapshot_ref": _text(d, "snapshot_ref", False, 200),
        "clip_ref": _text(d, "clip_ref", False, 200),
        "source_clip": _text(d, "source_clip", False, 120),
        "replayed": bool(d.get("replayed", False)),
        "synthetic": bool(d.get("synthetic", False)),
    }


def validate_call(d):
    if not isinstance(d, dict):
        raise ValueError("body must be an object")
    level = d.get("level", "P2")
    if level not in LEVELS:
        raise ValueError("level must be P1, P2, P3 or UNKNOWN")
    flags = d.get("mechanism", [])
    if not isinstance(flags, list) or any(f not in MECHANISM_FLAGS for f in flags):
        raise ValueError("mechanism must be a list of known flags")
    count = d.get("casualty_count")
    if count is not None and (isinstance(count, bool) or not isinstance(count, int) or count < 0):
        raise ValueError("casualty_count must be a non-negative integer")
    return {
        "schema_version": 1,
        "event_id": _text(d, "event_id", True, 120),
        "level": level,
        "point_id": _point(d),
        "label": _text(d, "label", False, LABEL_MAX),
        "lat": _number(d, "lat"),
        "lon": _number(d, "lon"),
        "t0": _time(d, "t0", False),
        "mechanism": sorted(set(flags)),
        "casualty_count": count,
    }


def validate_ambulance(d):
    if not isinstance(d, dict):
        raise ValueError("ambulance must be an object")
    return {
        "ambulance_id": _text(d, "ambulance_id", True, 40),
        "base_id": _text(d, "base_id", False, 40),
        "name": _text(d, "name", False, 80),
        "kind": d.get("kind", "108") if d.get("kind", "108") in ("108", "NHAI") else "108",
        "point_id": _point(d),
        "lat": _number(d, "lat"),
        "lon": _number(d, "lon"),
        "source": _text(d, "source", False, 120) or "synthetic",
    }


def blank_ts():
    return {k: None for k in ("t0", "t_report", "t_confirm", "t_dispatch", "t_scene", "t_depart", "t_hosp1", "t_capable")}


def location(point_id, lat, lon, label):
    return {"point_id": point_id, "km": km_of(point_id), "lat": lat, "lon": lon, "label": label}


def incident_from_event(ev, t_report):
    ts = blank_ts()
    ts["t0"] = ev["ts"]
    ts["t_report"] = t_report
    return {
        "schema_version": 1, "incident_id": new_incident_id(), "source": "camera", "source_ref": ev["event_id"],
        "status": "REPORTED", "level": ev["severity_hint"], "level_set_by": "camera",
        "location": location(ev["point_id"], ev["lat"], ev["lon"], None), "camera_id": ev["camera_id"],
        "t0_basis": "frame_timestamp", "ts": ts, "crew_priority": None, "stabilise_first": False,
        "ambulance_id": None, "assignment": None, "first_hospital_id": None, "first_hospital_capable": None,
        "transfer": {"needed": False, "to_hospital_id": None}, "override_log": [], "reject_reason": None,
        "simulated_motion": False, "event_count": 1, "mechanism": [], "casualty_count": None,
        "replayed": ev["replayed"], "synthetic": ev["synthetic"], "last_event_ts": ev["ts"], "version": 1,
    }


def incident_from_call(call, t_report):
    ts = blank_ts()
    ts["t_report"] = t_report
    ts["t0"] = call["t0"] or t_report
    return {
        "schema_version": 1, "incident_id": new_incident_id(), "source": "call", "source_ref": call["event_id"],
        "status": "REPORTED", "level": call["level"], "level_set_by": "operator",
        "location": location(call["point_id"], call["lat"], call["lon"], call["label"]), "camera_id": None,
        "t0_basis": "operator_estimate" if call["t0"] else "report_time", "ts": ts, "crew_priority": None,
        "stabilise_first": False, "ambulance_id": None, "assignment": None, "first_hospital_id": None,
        "first_hospital_capable": None, "transfer": {"needed": False, "to_hospital_id": None},
        "override_log": [], "reject_reason": None, "simulated_motion": False, "event_count": 1,
        "mechanism": call["mechanism"], "casualty_count": call["casualty_count"], "replayed": False, "synthetic": False,
        "last_event_ts": None, "version": 1,
    }


def operator_view(doc):
    return {k: doc[k] for k in VIEW_KEYS if k in doc}


def handoff_payload(doc, ambulance_id):
    loc = doc["location"]
    return {
        "simulated": True,
        "incident_id": doc["incident_id"],
        "level": doc["level"],
        "crew_priority": doc["crew_priority"],
        "stabilise_first": doc["stabilise_first"],
        "point_id": loc["point_id"],
        "km": loc["km"],
        "label": loc["label"],
        "ambulance_id": ambulance_id,
        "t_dispatch": doc["ts"]["t_dispatch"],
    }


def find_forbidden(obj, path=""):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS:
                found.append(path + "/" + k)
            found += find_forbidden(v, path + "/" + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found += find_forbidden(v, path + "/" + str(i))
    return found
