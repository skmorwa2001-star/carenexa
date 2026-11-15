"""Authentication and authorization tests. Run from the project folder: python -m pytest"""
import pytest
from fastapi.testclient import TestClient

PASSWORDS = {
    "margaret": "margaret-test-pass-1",
    "sarah": "sarah-test-pass-22",
    "priya": "priya-test-pass-333",
    "dr_patel": "patel-test-pass-4444",
}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CARENEXA_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("CARENEXA_SECRET", "t" * 48)
    monkeypatch.delenv("CARENEXA_DEMO", raising=False)
    from app import db, seed
    from app.main import app

    db.init_db()
    seed.seed(PASSWORDS)
    return TestClient(app)


def login(client, username, password=None):
    return client.post("/api/auth/login", json={"username": username, "password": password or PASSWORDS[username]})


def auth(client, username):
    return {"Authorization": "Bearer " + login(client, username).json()["access_token"]}


def test_correct_login_returns_token_and_role(client):
    r = login(client, "sarah")
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "family"
    assert body["access_token"]


def test_wrong_password_is_rejected(client):
    r = login(client, "sarah", "wrong-password-value")
    assert r.status_code == 401


def test_unknown_user_gets_the_same_message(client):
    wrong_pw = login(client, "sarah", "wrong-password-value").json()["detail"]
    unknown = login(client, "nobody", "whatever-password").json()["detail"]
    assert wrong_pw == unknown


def test_account_locks_after_repeated_failures(client):
    for _ in range(5):
        assert login(client, "sarah", "bad-password-xxxx").status_code == 401
    assert login(client, "sarah").status_code == 429


def test_requests_without_a_token_are_rejected(client):
    assert client.get("/api/patients").status_code == 401


def test_tampered_token_is_rejected(client):
    r = client.get("/api/patients", headers={"Authorization": "Bearer not.a.real-token"})
    assert r.status_code == 401


def test_senior_cannot_open_another_patients_record(client):
    h = auth(client, "margaret")
    assert client.get("/api/patients/1", headers=h).status_code == 200
    assert client.get("/api/patients/2", headers=h).status_code == 404


def test_family_cannot_change_medicine_status(client):
    h = auth(client, "sarah")
    r = client.post("/api/patients/1/meds/1/toggle", headers=h)
    assert r.status_code == 403


def test_caretaker_can_change_medicine_status(client):
    h = auth(client, "priya")
    before = client.get("/api/patients/1", headers=h).json()["meds"][1]["taken"]
    r = client.post("/api/patients/1/meds/2/toggle", headers=h)
    assert r.status_code == 200
    assert r.json()["taken"] == (not before)


def test_family_cannot_see_clinical_notes(client):
    assert "notes" not in client.get("/api/patients/1", headers=auth(client, "sarah")).json()


def test_doctor_can_see_clinical_notes(client):
    assert "notes" in client.get("/api/patients/1", headers=auth(client, "dr_patel")).json()


def test_demo_login_is_off_by_default(client):
    assert client.get("/api/config").json()["demo"] is False
    assert client.post("/api/demo/login/sarah").status_code == 404


def test_demo_login_signs_in_each_seeded_role_when_enabled(client, monkeypatch):
    monkeypatch.setenv("CARENEXA_DEMO", "1")
    assert client.get("/api/config").json()["demo"] is True
    expected = {"margaret": "senior", "sarah": "family", "priya": "caretaker", "dr_patel": "doctor"}
    for username, role in expected.items():
        r = client.post(f"/api/demo/login/{username}")
        assert r.status_code == 200
        assert r.json()["role"] == role
        h = {"Authorization": "Bearer " + r.json()["access_token"]}
        assert client.get("/api/auth/me", headers=h).json()["role"] == role


def test_demo_login_rejects_accounts_that_are_not_demo(client, monkeypatch):
    monkeypatch.setenv("CARENEXA_DEMO", "1")
    assert client.post("/api/demo/login/nobody").status_code == 404


def test_senior_can_raise_sos_and_family_sees_it(client):
    senior = auth(client, "margaret")
    r = client.post("/api/patients/1/sos", headers=senior)
    assert r.status_code == 201
    alerts = client.get("/api/patients/1", headers=auth(client, "sarah")).json()["alerts"]
    assert alerts and alerts[0]["acknowledged_at"] is None
    assert "SOS" in alerts[0]["message"]


def test_family_cannot_raise_sos(client):
    assert client.post("/api/patients/1/sos", headers=auth(client, "sarah")).status_code == 403


def test_caretaker_can_acknowledge_sos(client):
    client.post("/api/patients/1/sos", headers=auth(client, "margaret"))
    alert_id = client.get("/api/patients/1", headers=auth(client, "priya")).json()["alerts"][0]["id"]
    r = client.post(f"/api/alerts/{alert_id}/acknowledge", headers=auth(client, "priya"))
    assert r.status_code == 200
    alerts = client.get("/api/patients/1", headers=auth(client, "priya")).json()["alerts"]
    assert alerts[0]["acknowledged_at"] is not None
    assert alerts[0]["acknowledged_by"] == "Priya Nair"


def test_senior_cannot_acknowledge_their_own_sos(client):
    client.post("/api/patients/1/sos", headers=auth(client, "margaret"))
    alert_id = client.get("/api/patients/1", headers=auth(client, "margaret")).json()["alerts"][0]["id"]
    assert client.post(f"/api/alerts/{alert_id}/acknowledge", headers=auth(client, "margaret")).status_code == 403


def test_family_can_acknowledge_alert_for_their_patient_and_unknown_alerts_are_404(client):
    client.post("/api/patients/1/sos", headers=auth(client, "margaret"))
    alert_id = client.get("/api/patients/1", headers=auth(client, "priya")).json()["alerts"][0]["id"]
    # Sarah is assigned to patient 1, so she may acknowledge its alert.
    assert client.post(f"/api/alerts/{alert_id}/acknowledge", headers=auth(client, "sarah")).status_code == 200
    assert client.post("/api/alerts/99999/acknowledge", headers=auth(client, "dr_patel")).status_code == 404


def test_config_reports_emergency_number(client, monkeypatch):
    monkeypatch.setenv("CARENEXA_EMERGENCY_NUMBER", "+91 112")
    assert client.get("/api/config").json()["emergency_number"] == "+91112"


def test_autoseed_creates_demo_accounts_on_startup(tmp_path, monkeypatch):
    monkeypatch.setenv("CARENEXA_DB", str(tmp_path / "auto.db"))
    monkeypatch.setenv("CARENEXA_SECRET", "t" * 48)
    monkeypatch.setenv("CARENEXA_DEMO", "1")
    monkeypatch.setenv("CARENEXA_AUTOSEED", "1")
    from app.main import app
    with TestClient(app) as c:
        assert c.post("/api/demo/login/sarah").json()["role"] == "family"
