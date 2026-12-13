import json
import sqlite3

import pytest

from theme3 import contracts, db, hub, incidents, replay
from helpers import AMBULANCES, call, do, event, new_incident


def dispatch(client, incident_id, ambulance="A01"):
    assert do(client, incident_id, "confirm").status_code == 200
    return do(client, incident_id, "assignment/accept", ambulance_id=ambulance)


def timeline_kinds(client, incident_id):
    return [t["kind"] for t in client.get("/t3/incidents/" + incident_id).json()["timeline"]]


def test_event_replay_is_idempotent(client):
    first = client.post("/t3/events", json=event())
    second = client.post("/t3/events", json=event())
    assert first.status_code == 201 and second.status_code == 200
    assert second.json()["duplicate"] is True
    assert first.json()["incident"]["incident_id"] == second.json()["incident"]["incident_id"]
    assert len(client.get("/t3/incidents").json()["incidents"]) == 1
    assert timeline_kinds(client, first.json()["incident"]["incident_id"]) == ["created"]
    assert second.json()["incident"]["version"] == 1


def test_call_entry_is_idempotent_and_validates(client):
    a = client.post("/t3/incidents", json=call())
    b = client.post("/t3/incidents", json=call())
    assert a.status_code == 201 and b.status_code == 200
    assert a.json()["incident"]["incident_id"] == b.json()["incident"]["incident_id"]
    assert client.post("/t3/incidents", json=call("call-2", level="P9")).status_code == 422
    assert client.post("/t3/incidents", json=call("call-3", label="x" * 200)).status_code == 422
    assert client.post("/t3/incidents", json=call("call-4", mechanism=["telepathy"])).status_code == 422


def test_camera_cannot_send_p1_or_p3(client):
    for level in ("P1", "P3"):
        assert client.post("/t3/events", json=event(severity_hint=level)).status_code == 422
    assert client.post("/t3/events", json={"event_id": "x"}).status_code == 422


def test_nearby_camera_events_merge_and_far_ones_do_not(client):
    first = new_incident(client)
    r = client.post("/t3/events", json=event("cam08-a-1", point_id="P013", ts="2026-12-13T10:01:00.000Z", severity_hint="P2"))
    assert r.status_code == 200 and r.json()["disposition"] == "merged"
    merged = r.json()["incident"]
    assert merged["incident_id"] == first and merged["event_count"] == 2 and merged["level"] == "P2"
    far = client.post("/t3/events", json=event("cam09-a-1", point_id="P040"))
    assert far.status_code == 201
    late = client.post("/t3/events", json=event("cam07-a-9", ts="2026-12-13T10:10:00.000Z"))
    assert late.status_code == 201
    assert late.json()["incident"]["incident_id"] != first


def test_rejected_incident_is_not_merged_into(client):
    first = new_incident(client)
    assert do(client, first, "reject", reason="FALSE_ALARM").status_code == 200
    r = client.post("/t3/events", json=event("cam07-a-2", ts="2026-12-13T10:00:30.000Z"))
    assert r.status_code == 201 and r.json()["incident"]["incident_id"] != first


def test_lifecycle_timestamps_and_metrics(client):
    i = new_incident(client)
    assert dispatch(client, i).status_code == 200
    steps = [
        ("scene", {"sim_minutes": 9}),
        ("depart", {"sim_minutes": 6, "crew_priority": "RED", "stabilise_first": False}),
        ("hospital", {"sim_minutes": 12, "hospital_id": "H001", "capable": False}),
        ("transfer", {"to_hospital_id": "H002"}),
        ("capable", {"sim_minutes": 30}),
        ("close", {}),
    ]
    for action, data in steps:
        r = do(client, i, "advance", action=action, **data)
        assert r.status_code == 200 and r.json()["applied"], (action, r.text)
    doc = client.get("/t3/incidents/" + i).json()
    inc = doc["incident"]
    assert inc["status"] == "CLOSED" and inc["simulated_motion"] is True
    ts = inc["ts"]
    assert all(ts[k] for k in ("t0", "t_report", "t_confirm", "t_dispatch", "t_scene", "t_depart", "t_hosp1", "t_capable"))
    assert ts["t0"] == "2026-12-13T10:00:00.000Z"
    assert contracts.minutes_between(ts["t_dispatch"], ts["t_scene"]) == pytest.approx(9)
    assert contracts.minutes_between(ts["t_scene"], ts["t_depart"]) == pytest.approx(6)
    assert doc["m3"] == pytest.approx(contracts.minutes_between(ts["t0"], ts["t_hosp1"]))
    assert doc["m2"] == pytest.approx(doc["m3"] + 30)
    assert doc["m1"] == pytest.approx(contracts.minutes_between(ts["t0"], ts["t_dispatch"]))
    assert inc["transfer"] == {"needed": True, "to_hospital_id": "H002"}
    kinds = timeline_kinds(client, i)
    assert kinds[0] == "created" and "confirmed" in kinds and "handoff" in kinds
    assert [t["version"] for t in doc["timeline"]] == sorted(t["version"] for t in doc["timeline"])


def test_capable_first_hospital_sets_m2_equal_m3(client):
    i = new_incident(client)
    dispatch(client, i)
    do(client, i, "advance", action="scene")
    do(client, i, "advance", action="depart", crew_priority="YELLOW")
    assert do(client, i, "advance", action="hospital", hospital_id="H009", capable=True).status_code == 200
    doc = client.get("/t3/incidents/" + i).json()
    assert doc["m2"] == doc["m3"]
    assert do(client, i, "advance", action="transfer", to_hospital_id="H1").status_code == 409
    assert do(client, i, "advance", action="close").json()["incident"]["status"] == "CLOSED"


def test_duplicate_transitions_are_idempotent(client):
    i = new_incident(client)
    first = do(client, i, "confirm").json()
    second = do(client, i, "confirm")
    assert second.status_code == 200 and second.json()["already_applied"] is True
    assert second.json()["incident"]["version"] == first["incident"]["version"]
    assert second.json()["incident"]["ts"]["t_confirm"] == first["incident"]["ts"]["t_confirm"]
    assert do(client, i, "assignment/accept", ambulance_id="A01").status_code == 200
    again = do(client, i, "assignment/accept", ambulance_id="A02")
    assert again.status_code == 200 and again.json()["already_applied"] is True
    assert again.json()["incident"]["ambulance_id"] == "A01"
    stale = do(client, i, "confirm")
    assert stale.status_code == 200 and stale.json()["already_applied"] is True
    assert timeline_kinds(client, i).count("confirmed") == 1


def test_out_of_order_transitions_are_rejected(client):
    i = new_incident(client)
    assert do(client, i, "assignment/accept", ambulance_id="A01").status_code == 409
    assert do(client, i, "advance", action="scene").status_code == 409
    assert do(client, i, "advance", action="close").status_code == 409
    do(client, i, "confirm")
    assert do(client, i, "reject").status_code == 409
    assert do(client, i, "advance", action="depart", crew_priority="RED").status_code == 409
    assert do(client, i, "advance", action="confirm").status_code == 422
    assert client.get("/t3/incidents/" + i).json()["incident"]["status"] == "CONFIRMED"
    assert do(client, "INC-NOPE00", "confirm").status_code == 404


def test_invalid_action_data_is_rejected_without_change(client):
    i = new_incident(client)
    dispatch(client, i)
    do(client, i, "advance", action="scene")
    assert do(client, i, "advance", action="depart", crew_priority="PURPLE").status_code == 422
    assert do(client, i, "advance", action="depart").status_code == 422
    assert client.get("/t3/incidents/" + i).json()["incident"]["status"] == "ON_SCENE"


def test_two_incidents_cannot_take_one_ambulance(client):
    a = new_incident(client, "e1", point_id="P010")
    b = new_incident(client, "e2", point_id="P100")
    assert dispatch(client, a, "A01").status_code == 200
    r = dispatch(client, b, "A01")
    assert r.status_code == 409 and r.json()["error"] == "ambulance_taken"
    inc = client.get("/t3/incidents/" + b).json()["incident"]
    assert inc["status"] == "CONFIRMED" and inc["ts"]["t_dispatch"] is None
    assert "handoff" not in timeline_kinds(client, b)
    assert do(client, b, "assignment/accept", ambulance_id="A02").status_code == 200
    assert do(client, b, "assignment/accept", ambulance_id="NOPE").status_code == 200
    snap = client.get("/t3/snapshot").json()
    assert {x["ambulance_id"]: x["state"] for x in snap["ambulances"]} == {"A01": "busy", "A02": "busy"}


def test_ambulance_released_on_close_and_reject(client):
    a = new_incident(client)
    dispatch(client, a, "A01")
    do(client, a, "advance", action="scene")
    do(client, a, "advance", action="depart", crew_priority="GREEN")
    do(client, a, "advance", action="hospital", hospital_id="H1", capable=True)
    do(client, a, "advance", action="close")
    states = {x["ambulance_id"]: x["state"] for x in client.get("/t3/snapshot").json()["ambulances"]}
    assert states["A01"] == "free"
    assert client.get("/t3/snapshot").json()["incidents"] == []


def test_unknown_ambulance_is_422_and_rolls_back(client):
    i = new_incident(client)
    do(client, i, "confirm")
    assert do(client, i, "assignment/accept", ambulance_id="NOPE").status_code == 422
    assert client.get("/t3/incidents/" + i).json()["incident"]["status"] == "CONFIRMED"


def test_reset_clears_state_and_allows_replay_again(client):
    i = new_incident(client)
    dispatch(client, i)
    r = client.post("/t3/demo/reset", json={"ambulances": AMBULANCES[:1]})
    assert r.status_code == 200
    assert client.get("/t3/incidents").json()["incidents"] == []
    snap = client.get("/t3/snapshot").json()
    assert [a["state"] for a in snap["ambulances"]] == ["free"] and len(snap["ambulances"]) == 1
    again = client.post("/t3/events", json=event())
    assert again.status_code == 201
    with db.conn() as c:
        for t in ("t3_timeline", "t3_assignments", "t3_handoff"):
            assert c.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] <= 1


def test_demo_endpoints_only_when_demo_flag_set(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from theme3.app import create_app
    monkeypatch.setenv("CRASHCARE_T3_DB", str(tmp_path / "x.db"))
    monkeypatch.setenv("CRASHCARE_DEMO", "0")
    with TestClient(create_app()) as c:
        assert c.post("/t3/demo/reset", json={}).status_code == 404
        assert c.get("/t3/health").status_code == 200


def test_health_has_five_fields_and_db_failure_is_503(client, monkeypatch):
    h = client.get("/t3/health").json()
    assert sorted(h) == ["db_ok", "eta_source", "last_event_at", "status", "tiers_assumed"]
    assert h["status"] == "ok" and h["last_event_at"] is None
    new_incident(client)
    assert client.get("/t3/health").json()["last_event_at"]

    def boom():
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(db, "connect", boom)
    r = client.post("/t3/events", json=event("later-1"))
    assert r.status_code == 503 and r.headers["retry-after"] == "5"
    assert client.get("/t3/health").json()["status"] == "degraded"
    monkeypatch.undo()


def test_busy_timeout_is_two_seconds(client):
    assert db.BUSY_TIMEOUT_S == 2
    with db.conn() as c:
        assert c.execute("PRAGMA busy_timeout").fetchone()[0] == 2000


def test_six_tables_exist(client):
    with db.conn() as c:
        names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 't3_%'")}
    assert names == set(db.TABLES) and len(names) == 6


def test_two_channels_broadcast_with_independent_seq(client):
    hub_ops = client.app.state.hubs
    token = hub.hospital_token("H001")
    with client.websocket_connect("/ws/t3") as ops, client.websocket_connect("/ws/t3/hospital/H001?token=" + token) as hosp:
        hello = ops.receive_json()
        snap = ops.receive_json()
        assert hello["type"] == "hello" and snap["type"] == "snapshot"
        assert snap["payload"]["incidents"] == [] and len(snap["payload"]["ambulances"]) == 2
        assert hosp.receive_json()["type"] == "hello"
        hsnap = hosp.receive_json()
        assert hsnap["type"] == "snapshot" and hsnap["seq"] == 0
        i = new_incident(client)
        created = ops.receive_json()
        assert created["type"] == "incident.created" and created["seq"] == snap["seq"] + 1
        assert created["payload"]["incident_id"] == i and created["ts"]
        do(client, i, "confirm")
        updated = ops.receive_json()
        assert updated["type"] == "incident.updated" and updated["seq"] == created["seq"] + 1
        assert updated["payload"]["status"] == "CONFIRMED"
        assert ops.receive_json()["type"] == "assignment.proposed"
        client.post("/t3/events", json=event())
        do(client, i, "confirm")
        do(client, i, "assignment/accept", ambulance_id="A01")
        types = [ops.receive_json()["type"] for _ in range(4)]
        assert types == ["incident.updated", "assignment.updated", "ambulance.updated", "prealert.status"]
        assert hub_ops.hospital("H001").seq == 0
        assert hub_ops.operator.seq == snap["seq"] + 7


def test_hospital_channel_rejects_bad_token(client):
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect) as e:
        with client.websocket_connect("/ws/t3/hospital/H001?token=wrong"):
            pass
    assert e.value.code == 1008


def test_heartbeat_does_not_advance_seq(client, monkeypatch):
    monkeypatch.setattr(hub, "HEARTBEAT_S", 0.05)
    with client.websocket_connect("/ws/t3") as ops:
        ops.receive_json()
        snap = ops.receive_json()
        beat = ops.receive_json()
        assert beat["type"] == "hb" and beat["seq"] == snap["seq"] and beat["epoch"] == snap["payload"]["epoch"]


def test_slow_client_is_disconnected_when_queue_fills():
    h = hub.Hub()
    slow = hub.Client()
    h.clients.add(slow)
    for n in range(hub.QUEUE_MAX):
        h.publish("x", {"n": n})
    assert slow in h.clients and not slow.dead
    h.publish("x", {})
    assert slow.dead and slow not in h.clients
    assert h.seq == hub.QUEUE_MAX + 1


def test_no_clinical_field_leaks(client):
    raw = event(serious=True, triage="RED", immediate_threat=True, injuries="head trauma")
    i = client.post("/t3/events", json=raw).json()["incident"]["incident_id"]
    dispatch(client, i)
    with client.websocket_connect("/ws/t3") as ops:
        seen = [ops.receive_json(), ops.receive_json()]
        do(client, i, "advance", action="scene", serious=True)
        do(client, i, "advance", action="depart", crew_priority="RED", stabilise_first=True, triage="RED", serious=True)
        do(client, i, "advance", action="hospital", hospital_id="H1", capable=True)
        seen += [ops.receive_json() for _ in range(3)]
    payloads = list(seen)
    payloads.append(client.get("/t3/incidents/" + i).json())
    payloads.append(client.get("/t3/incidents").json())
    payloads.append(client.get("/t3/snapshot").json())
    for p in payloads:
        assert contracts.find_forbidden(p) == []
    inc = client.get("/t3/incidents/" + i).json()["incident"]
    assert inc["crew_priority"] == "RED" and inc["stabilise_first"] is True
    assert not {"serious", "triage", "immediate_threat", "injuries"} & set(inc)
    with db.conn() as c:
        for t in db.TABLES:
            dump = json.dumps([list(map(str, r)) for r in c.execute("SELECT * FROM " + t)])
            for word in ("serious", "immediate_threat", "triage", "head trauma"):
                assert word not in dump, (t, word)
        handoff = json.loads(c.execute("SELECT payload FROM t3_handoff").fetchone()[0])
        assert c.execute("SELECT simulated FROM t3_handoff").fetchone()[0] == 1
    assert handoff["simulated"] is True
    assert set(handoff) == {"simulated", "incident_id", "level", "crew_priority", "stabilise_first", "point_id",
                            "km", "label", "ambulance_id", "t_dispatch"}


def test_find_forbidden_detects_nested_keys():
    assert contracts.find_forbidden({"a": [{"serious": 1}]}) == ["/a/0/serious"]
    assert contracts.find_forbidden({"a": {"crew_priority": "RED"}}) == []


def test_replay_rebase_preserves_gaps_and_latency():
    events = [event("a", ts="2026-01-01T00:00:00.000Z", detected_at="2026-01-01T00:00:04.000Z"),
              event("b", ts="2026-01-01T00:01:00.000Z", detected_at="2026-01-01T00:01:03.000Z")]
    out = replay.rebase(events, "2026-12-13T12:00:00.000Z")
    assert out[0]["ts"] == "2026-12-13T11:59:56.000Z" and out[0]["detected_at"] == "2026-12-13T12:00:00.000Z"
    assert out[1]["ts"] == "2026-12-13T12:00:56.000Z"
    assert all(e["replayed"] for e in out)


def test_merge_window_scales_with_replay_speed(client):
    first = new_incident(client)
    far_in_time = event("cam07-a-5", ts="2026-12-13T10:01:00.000Z")
    r = client.post("/t3/events", json=far_in_time, headers={"X-Replay-Speed": "10"})
    assert r.status_code == 201 and r.json()["incident"]["incident_id"] != first


def test_synthetic_flag_reaches_operator_view_and_survives_merge(client):
    r = client.post("/t3/events", json=event("cam07-s-1", synthetic=True))
    view = r.json()["incident"]
    assert view["synthetic"] is True and view["replayed"] is True
    r = client.post("/t3/events", json=event("cam07-s-2", ts="2026-12-13T10:00:02.000Z"))
    assert r.json()["incident"]["synthetic"] is True
    plain = client.post("/t3/events", json=event("cam09-p-1", point_id="P090", camera_id="cam09"))
    assert plain.json()["incident"]["synthetic"] is False
    assert client.post("/t3/incidents", json=call("call-s")).json()["incident"]["synthetic"] is False
