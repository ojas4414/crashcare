AMBULANCES = [
    {"ambulance_id": "A01", "name": "Unit 1", "point_id": "P010"},
    {"ambulance_id": "A02", "name": "Unit 2", "point_id": "P020"},
]


def event(event_id="cam07-a-1", point_id="P012", ts="2026-12-13T10:00:00.000Z", **extra):
    e = {"event_id": event_id, "camera_id": "cam07", "rule": "stopped_vehicle", "ts": ts,
         "detected_at": "2026-12-13T10:00:04.000Z", "lat": 17.1, "lon": 78.2, "point_id": point_id,
         "confidence": 0.8, "severity_hint": "UNKNOWN", "replayed": True}
    e.update(extra)
    return e


def call(event_id="call-1", **extra):
    c = {"event_id": event_id, "level": "P1", "point_id": "P030", "label": "near the toll plaza"}
    c.update(extra)
    return c


def new_incident(client, event_id="cam07-a-1", **kw):
    r = client.post("/t3/events", json=event(event_id, **kw))
    assert r.status_code == 201
    return r.json()["incident"]["incident_id"]


def do(client, incident_id, path, **data):
    return client.post("/t3/incidents/%s/%s" % (incident_id, path), json=data)
