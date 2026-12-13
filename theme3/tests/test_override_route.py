import os

import pytest

from theme3 import contracts, eta, replay, seed
from helpers import do, new_incident

EVENTS = os.path.join(os.path.dirname(__file__), "..", "data", "events")


def dispatched(client):
    client.post("/t3/demo/reset", json={"ambulances": seed.ambulances()})
    event = replay.rebase(replay.load(EVENTS), contracts.now())[0]
    iid = client.post("/t3/events", json=event).json()["incident"]["incident_id"]
    do(client, iid, "confirm")
    do(client, iid, "assignment/accept", ambulance_id="A01")
    return iid


def test_override_logs_enumerated_reason_and_moves_the_prealert(client):
    iid = dispatched(client)
    first = client.get("/t3/incidents/" + iid).json()["incident"]["assignment"]["prealert_hospital_id"]
    other = next(h["id"] for h in seed.hospitals() if h["id"] != first)
    r = do(client, iid, "assignment/override", to_hospital_id=other, reason="ROAD_BLOCKED_OR_ETA_WRONG")
    assert r.status_code == 200 and r.json()["applied"] is True
    inc = r.json()["incident"]
    assert inc["assignment"]["status"] == "overridden" and inc["assignment"]["destination_hospital_id"] == other
    log = inc["override_log"]
    assert len(log) == 1 and log[0]["from"] and log[0]["to"] == other and log[0]["reason"] == "ROAD_BLOCKED_OR_ETA_WRONG"
    again = do(client, iid, "assignment/override", to_hospital_id=other, reason="ROAD_BLOCKED_OR_ETA_WRONG")
    assert again.status_code == 200 and again.json()["applied"] is False
    assert len(client.get("/t3/incidents/" + iid).json()["incident"]["override_log"]) == 1
    kinds = [t["kind"] for t in client.get("/t3/incidents/" + iid).json()["timeline"]]
    assert "override" in kinds


@pytest.mark.parametrize("data", [
    {"to_hospital_id": "H210", "reason": "because the road looked bad"},
    {"to_hospital_id": "H210"},
    {"to_hospital_id": "NOPE", "reason": "OTHER"},
    {"to_hospital_id": "H210", "reason": "OTHER", "note": "free text"},
])
def test_override_rejects_free_text_unknown_hospital_and_missing_code(client, data):
    iid = dispatched(client)
    assert do(client, iid, "assignment/override", **data).status_code == 422


def test_override_needs_a_dispatched_incident(client):
    client.post("/t3/demo/reset", json={"ambulances": seed.ambulances()})
    iid = new_incident(client)
    assert do(client, iid, "assignment/override", to_hospital_id="H210", reason="OTHER").status_code == 409


def test_route_uses_cached_geometry_and_falls_back_to_straight_line():
    nodes = eta.load()["meta"]["nodes"]
    n = lambda i: {"id": i, "lat": nodes[i][0], "lon": nodes[i][1]}
    cached = eta.route(n("P040"), n("H362"))
    assert cached["source"] == "cached" and len(cached["geometry"]) > 2 and cached["distance_km"] > 0 and cached["minutes"] > 0
    far = eta.route(n("P001"), n("H362"))
    assert far["source"] == "straightline" and len(far["geometry"]) == 2
    eta.set_fault("matrix_off", True)
    try:
        assert eta.route(n("P040"), n("H362"))["source"] == "straightline"
    finally:
        eta.set_fault("matrix_off", False)
