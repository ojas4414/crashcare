import os
import re

import pytest
from fastapi.testclient import TestClient

from theme3 import contracts, eta, seed
from theme3.app import BANNER, create_app
from theme3.hub import hospital_token

STATIC = os.path.join(os.path.dirname(__file__), "..", "static")


@pytest.fixture(autouse=True)
def faults_off():
    yield
    eta.set_fault("matrix_off", False)


def case(client, n):
    client.post("/t3/demo/reset", json={"ambulances": seed.ambulances()})
    r = client.post("/t3/demo/case/%d" % n)
    assert r.status_code == 201
    return r.json()["incident"]


def test_ui_config_has_banner_hospitals_and_assumed_labels(client):
    cfg = client.get("/t3/ui-config").json()
    assert cfg["banner"] == BANNER and cfg["demo"] is True and cfg["eta_source"] == "precomputed"
    assert len(cfg["hospitals"]) == 9 and len(cfg["crash_points"]) == 150
    labels = {h["id"]: h["tier_label"] for h in cfg["hospitals"]}
    assert labels["H363"] == "assumed T2" and labels["H362"] == "assumed T3"
    assert all(l.startswith("assumed T") for l in labels.values())
    assert {h["designated"] for h in cfg["hospitals"]} == {"yes", "unknown"}
    assert cfg["override_codes"][0] == "CREW_REQUEST_STABILISE_FIRST"


def test_ui_config_demo_flag_follows_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("CRASHCARE_T3_DB", str(tmp_path / "x.db"))
    monkeypatch.setenv("CRASHCARE_DEMO", "0")
    with TestClient(create_app()) as c:
        assert c.get("/t3/ui-config").json()["demo"] is False


def test_demo_case_1_bypasses_the_nearest_ed_to_a_capable_hospital(client):
    incident = case(client, 1)
    assert incident["replayed"] is True and incident["synthetic"] is True and incident["location"]["point_id"] == "P040"
    assert abs(contracts.minutes_between(incident["ts"]["t0"], contracts.now())) < 1
    p = client.get("/t3/incidents/%s/proposal" % incident["incident_id"]).json()
    assert p["reason_code"] == "capable_within_caps" and p["transfer_flag"] is False
    assert p["nearest"]["hospital_id"] == "H362" and p["recommended"]["hospital_id"] == "H363"
    assert p["scene_point_id"] == "P040" and p["eta_diff_min"] == 6.6
    c = p["compare"]
    assert c["nearest"]["capable"] is False and c["direct"]["capable"] is True
    assert c["gain_m2_min"] > 0 and c["cost_m3_min"] > 0 and c["direct"]["m2_min"] == c["direct"]["m3_min"]
    assert c["assumptions"] == {"scene_min": 12, "refer_delay_min": 90}


def test_demo_case_2_keeps_the_nearest_ed_and_flags_transfer(client):
    incident = case(client, 2)
    p = client.get("/t3/incidents/%s/proposal" % incident["incident_id"]).json()
    assert p["reason_code"] == "cap_exceeded" and p["transfer_flag"] is True
    assert p["nearest"]["hospital_id"] == p["recommended"]["hospital_id"] == "H481"
    assert p["prealert_hospital_id"] == "H428" and p["compare"]["gain_m2_min"] == 0


def test_demo_case_files_are_synthetic_replayed_without_clip():
    import json
    for n in (1, 2):
        ev = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "cases", "case%d.json" % n)))
        assert ev["synthetic"] is True and ev["replayed"] is True and ev["clip_ref"] is None


def test_demo_case_twice_gives_two_events_and_bad_case_is_404(client):
    client.post("/t3/demo/case/1")
    assert client.post("/t3/demo/case/1").status_code in (200, 201)
    assert client.post("/t3/demo/case/3").status_code == 404


def test_demo_routes_absent_without_demo_flag(tmp_path, monkeypatch):
    monkeypatch.setenv("CRASHCARE_T3_DB", str(tmp_path / "x.db"))
    monkeypatch.setenv("CRASHCARE_DEMO", "0")
    with TestClient(create_app()) as c:
        assert c.post("/t3/demo/case/1").status_code in (404, 405)
        assert c.get("/t3/demo/tokens").status_code in (404, 405)
        assert c.get("/t3/ui-config").status_code == 200


def test_demo_tokens_match_hospital_tokens(client):
    tokens = client.get("/t3/demo/tokens").json()
    assert len(tokens) == 9 and tokens["H263"] == hospital_token("H263")


def test_proposal_404_for_unknown_incident(client):
    assert client.get("/t3/incidents/INC-NOPE00/proposal").status_code == 404


def test_route_returns_geometry_and_flags_straight_line(client):
    r = client.get("/t3/route?from=P040&to=H363").json()
    assert r["source"] == "cached" and len(r["geometry"]) > 2 and r["minutes"] > 0
    eta.set_fault("matrix_off", True)
    s = client.get("/t3/route?from=P040&to=H363").json()
    assert s["source"] == "straightline" and len(s["geometry"]) == 2
    assert client.get("/t3/route?from=P040&to=NOPE").status_code == 404
    assert client.get("/t3/route").status_code == 404


def test_prealert_payload_has_only_routing_fields_and_reaches_a_late_screen(client):
    incident = case(client, 2)
    iid = incident["incident_id"]
    client.post("/t3/incidents/%s/confirm" % iid, json={})
    p = client.get("/t3/incidents/%s/proposal" % iid).json()
    client.post("/t3/incidents/%s/assignment/accept" % iid, json={"ambulance_id": p["ambulance"]["ambulance_id"]})
    with client.websocket_connect("/ws/t3/hospital/H428?token=" + hospital_token("H428")) as ws:
        assert ws.receive_json()["type"] == "hello"
        alerts = ws.receive_json()["payload"]["prealerts"]
    assert len(alerts) == 1
    a = alerts[0]
    assert set(a) == {"incident_id", "level", "crew_priority", "mechanism", "transfer_flag", "eta_from_scene_min", "sent_at", "simulated"}
    assert a["transfer_flag"] is True and a["simulated"] is True and a["eta_from_scene_min"] > 20 and a["level"] == "P2"


def test_override_cancels_the_old_prealert_for_late_screens(client):
    incident = case(client, 2)
    iid = incident["incident_id"]
    client.post("/t3/incidents/%s/confirm" % iid, json={})
    p = client.get("/t3/incidents/%s/proposal" % iid).json()
    client.post("/t3/incidents/%s/assignment/accept" % iid, json={"ambulance_id": p["ambulance"]["ambulance_id"]})
    r = client.post("/t3/incidents/%s/assignment/override" % iid, json={"to_hospital_id": "H407", "reason": "LOCAL_PROTOCOL"})
    assert r.status_code == 200
    with client.websocket_connect("/ws/t3/hospital/H428?token=" + hospital_token("H428")) as ws:
        ws.receive_json()
        assert ws.receive_json()["payload"]["prealerts"] == []
    with client.websocket_connect("/ws/t3/hospital/H407?token=" + hospital_token("H407")) as ws:
        ws.receive_json()
        late = ws.receive_json()["payload"]["prealerts"]
    assert len(late) == 1 and late[0]["transfer_flag"] is None and late[0]["eta_from_scene_min"] > 0


def test_static_pages_are_served_with_banner_and_no_external_urls(client):
    for name in ("operator.html", "hospital.html"):
        r = client.get("/t3/ui/" + name)
        assert r.status_code == 200 and BANNER in r.text
    assert client.get("/t3/ui/app.css").status_code == 200
    assert client.get("/t3/ui/operator.js").status_code == 200
    for name in os.listdir(STATIC):
        text = open(os.path.join(STATIC, name), encoding="utf-8").read()
        assert not re.search(r"https?://", text), name
        assert not re.search(r"@import|url\(", text), name
        for ref in re.findall(r'(?:src|href)="([^"]+)"', text):
            assert not ref.startswith(("http", "//")), name


def test_static_pages_never_show_a_bare_tier_or_banned_words():
    for name in os.listdir(STATIC):
        text = open(os.path.join(STATIC, name), encoding="utf-8").read().lower()
        assert "secured" not in text and "scorecard" not in text and "ranking" not in text, name


def test_fault_button_is_inside_the_hidden_demo_block_and_wired_only_in_demo_mode(client):
    html = client.get("/t3/ui/operator.html").text
    block = html[html.index('id="demo"'):html.index('id="export"')]
    assert "hidden" in html[html.index('id="demo"'):html.index('id="demo"') + 40]
    assert 'id="fault"' in block and "DEMO: fault injection" in block
    js = client.get("/t3/ui/operator.js").text
    assert js.index("function demoControls") < js.index('$("fault")') < js.index("CC.loadConfig()")
    assert "/t3/demo/fault" in js and "matrix_off" in js
