import os

import pytest

from theme3 import eta, seed


@pytest.fixture(autouse=True)
def faults_off():
    yield
    eta.set_fault("matrix_off", False)


def nodes(*ids):
    doc = eta.load()["meta"]["nodes"]
    return [{"id": i, "lat": doc[i][0], "lon": doc[i][1]} for i in ids]


def test_matrix_is_complete_including_hospital_to_hospital():
    doc = eta.load()
    ids = list(doc["meta"]["nodes"])
    assert len(ids) == 159 and len(seed.crash_points()) == 150
    for a in ids:
        assert len(doc["minutes"][a]) == 158
    hospitals = [h["id"] for h in seed.hospitals()]
    assert len(hospitals) == 9
    assert all(doc["minutes"][a][b] > 0 for a in hospitals for b in hospitals if a != b)


def test_precomputed_lookup_and_speed_factor():
    items = nodes("P000", "H210")
    m = eta.eta_matrix(items[:1], items[1:])
    assert m["source"] == "precomputed" and m["minutes"]["P000"]["H210"] == 20.3
    slow = eta.eta_matrix(items[:1], items[1:], speed_factor=0.5)
    assert slow["minutes"]["P000"]["H210"] == pytest.approx(40.6)
    assert m["meta"]["built"] and "nodes" not in m["meta"]


def test_unknown_id_falls_back_to_straight_line_and_is_flagged():
    a = {"id": "X1", "lat": 17.0, "lon": 78.0}
    b = {"id": "X2", "lat": 17.0, "lon": 79.0}
    m = eta.eta_matrix([a], [b])
    assert m["source"] == "straightline"
    assert m["minutes"]["X1"]["X2"] == pytest.approx(eta.haversine_km((17.0, 78.0), (17.0, 79.0)) * 1.3, rel=1e-6)


def test_matrix_off_fault_forces_straight_line():
    items = nodes("P000", "H210")
    eta.set_fault("matrix_off", True)
    m = eta.eta_matrix(items[:1], items[1:])
    assert m["source"] == "straightline" and m["minutes"]["P000"]["H210"] != 20.3
    with pytest.raises(ValueError):
        eta.set_fault("nope", True)


def test_fault_endpoint_exists_only_in_demo_mode(client, monkeypatch):
    r = client.post("/t3/demo/fault", json={"matrix_off": True})
    assert r.status_code == 200 and r.json()["eta_source"] == "straightline"
    assert client.get("/t3/health").json()["eta_source"] == "straightline"
    client.post("/t3/demo/fault", json={"matrix_off": False})
    assert client.get("/t3/health").json()["eta_source"] == "precomputed"
    from fastapi.testclient import TestClient
    from theme3.app import create_app
    monkeypatch.delenv("CRASHCARE_DEMO")
    with TestClient(create_app()) as plain:
        assert plain.post("/t3/demo/fault", json={"matrix_off": True}).status_code in (404, 405)


def test_health_has_five_fields_and_shows_the_estimate_state(client):
    h = client.get("/t3/health").json()
    assert set(h) == {"status", "db_ok", "eta_source", "tiers_assumed", "last_event_at"}
    assert h["status"] == "ok" and h["eta_source"] == "precomputed" and h["tiers_assumed"] is True
    client.post("/t3/demo/fault", json={"matrix_off": True})
    assert client.get("/t3/health").json()["eta_source"] == "straightline"
    client.post("/t3/demo/fault", json={"matrix_off": False})
