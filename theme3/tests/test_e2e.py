import os

from theme3 import contracts, db, proposal, replay, seed

EVENTS = os.path.join(os.path.dirname(__file__), "..", "data", "events")


def test_replayed_event_to_timeline_over_websocket(client):
    client.post("/t3/demo/reset", json={"ambulances": seed.ambulances()})
    event = replay.rebase(replay.load(EVENTS), contracts.now())[0]
    with client.websocket_connect("/ws/t3") as ops:
        ops.receive_json()
        ops.receive_json()
        r = client.post("/t3/events", json=event)
        incident = r.json()["incident"]
        iid = incident["incident_id"]
        assert incident["replayed"] is True and incident["synthetic"] is True and incident["status"] == "REPORTED"
        assert ops.receive_json()["type"] == "incident.created"

        assert client.post("/t3/incidents/%s/confirm" % iid, json={}).status_code == 200
        assert ops.receive_json()["payload"]["status"] == "CONFIRMED"
        proposed = ops.receive_json()
        assert proposed["type"] == "assignment.proposed"
        a = proposed["payload"]
        assert a["reason"] and a["eta_source"] == "precomputed" and a["ambulance"] and a["stage"] == "provisional"
        assert a["recommended"]["tier"] in ("T1", "T2", "T3")

        accepted = client.post("/t3/incidents/%s/assignment/accept" % iid, json={"ambulance_id": a["ambulance"]["ambulance_id"]})
        assert accepted.status_code == 200
        types = [ops.receive_json()["type"] for _ in range(4)]
        assert types == ["incident.updated", "assignment.updated", "ambulance.updated", "prealert.status"]

        for action, data in (("scene", {}), ("depart", {"crew_priority": "YELLOW"}),
                             ("hospital", {"hospital_id": a["recommended"]["hospital_id"], "capable": a["recommended"]["tier"] != "T3"})):
            assert client.post("/t3/incidents/%s/advance" % iid, json=dict(data, action=action, sim_minutes=10)).status_code == 200

    final = client.get("/t3/incidents/" + iid).json()
    assert final["m1"] is not None and final["m3"] is not None
    assert final["incident"]["assignment"]["recommended"]["hospital_id"] == a["recommended"]["hospital_id"]
    kinds = [t["kind"] for t in final["timeline"]]
    for kind in ("created", "confirmed", "handoff", "prealert"):
        assert kind in kinds
    assert contracts.find_forbidden(final) == []


def test_prealert_reaches_only_the_target_hospital(client):
    client.post("/t3/demo/reset", json={"ambulances": seed.ambulances()})
    event = replay.rebase(replay.load(EVENTS), contracts.now())[0]
    iid = client.post("/t3/events", json=event).json()["incident"]["incident_id"]
    client.post("/t3/incidents/%s/confirm" % iid, json={})
    with db.conn() as c:
        proposed = proposal.propose(c, db.get_incident(c, iid))
    client.post("/t3/incidents/%s/assignment/accept" % iid, json={"ambulance_id": proposed["ambulance"]["ambulance_id"]})
    hospitals = client.app.state.hubs.hospitals
    target = proposed["prealert_hospital_id"]
    assert hospitals[target].seq == 1
    assert all(h.seq == 0 for k, h in hospitals.items() if k != target)
