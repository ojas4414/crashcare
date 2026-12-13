import os
import tempfile

os.environ["CRASHCARE_T3_DB"] = os.path.join(tempfile.mkdtemp(), "boot.db")

import pytest
from fastapi.testclient import TestClient

from theme3.app import create_app

from helpers import AMBULANCES


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CRASHCARE_T3_DB", str(tmp_path / "t3.db"))
    monkeypatch.setenv("CRASHCARE_DEMO", "1")
    app = create_app()
    with TestClient(app) as c:
        c.post("/t3/demo/reset", json={"ambulances": AMBULANCES})
        yield c
