import pytest
from fastapi.testclient import TestClient
import sqlite3

from backend.app.main import app
from backend.app.database import init_database

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db(tmp_path, monkeypatch):
    db_file = tmp_path / "carenexa.db"
    monkeypatch.setattr("backend.app.database.DB_FILE", db_file)
    monkeypatch.setenv("CARENEXA_ENV", "development")
    init_database()

def test_health_check():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data

def test_production_database_is_not_seeded_with_demo_accounts(tmp_path, monkeypatch):
    database_file = tmp_path / "production.db"
    monkeypatch.setattr("backend.app.database.DB_FILE", database_file)
    monkeypatch.setenv("CARENEXA_ENV", "production")

    init_database()

    conn = sqlite3.connect(database_file)
    try:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    finally:
        conn.close()

def test_production_demo_users_endpoint_is_disabled(monkeypatch):
    monkeypatch.setenv("CARENEXA_ENV", "production")
    response = client.get("/api/v1/auth/demo-users")
    assert response.status_code == 404

def test_demo_users_and_login():
    response = client.get("/api/v1/auth/demo-users")
    assert response.status_code == 200
    users = response.json()
    assert len(users) >= 5
    
    # Test Demo Switch to Senior Eleanor
    eleanor = next(u for u in users if u["email"] == "eleanor@carenexa.health")
    switch_res = client.post("/api/v1/auth/demo-switch", json={"user_id": eleanor["id"]})
    assert switch_res.status_code == 200
    token = switch_res.json()["access_token"]
    assert token is not None

def test_medication_listing_and_dose_action():
    # Login as Senior Eleanor
    switch_res = client.post("/api/v1/auth/demo-switch", json={"user_id": "11111111-1111-4111-8111-111111111111"})
    token = switch_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # List today's doses
    doses_res = client.get("/api/v1/medications/today-doses", headers=headers)
    assert doses_res.status_code == 200
    doses = doses_res.json()
    assert len(doses) >= 3
    
    # Pick a pending dose and mark as TAKEN
    pending_dose = next((d for d in doses if d["status"] == "PENDING"), None)
    if pending_dose:
        take_res = client.post("/api/v1/medications/dose-action", json={
            "dose_log_id": pending_dose["dose_log_id"],
            "action": "TAKEN",
            "notes": "Verified in test"
        }, headers=headers)
        assert take_res.status_code == 200
        assert take_res.json()["status"] == "TAKEN"

def test_adherence_metrics():
    switch_res = client.post("/api/v1/auth/demo-switch", json={"user_id": "11111111-1111-4111-8111-111111111111"})
    headers = {"Authorization": f"Bearer {switch_res.json()['access_token']}"}
    
    res = client.get("/api/v1/medications/adherence", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "adherence_rate_7d" in data
    assert "current_streak_days" in data
    assert data["adherence_rate_7d"] > 50.0

def test_vitals_threshold_alert():
    # Login as Caregiver Marcus
    switch_res = client.post("/api/v1/auth/demo-switch", json={"user_id": "44444444-4444-4444-8444-444444444444"})
    headers = {"Authorization": f"Bearer {switch_res.json()['access_token']}"}
    
    # Post abnormal vitals (Systolic 152 mmHg)
    vitals_res = client.post("/api/v1/records/vitals", json={
        "senior_id": "11111111-1111-4111-8111-111111111111",
        "systolic": 152.0,
        "diastolic": 96.0,
        "blood_sugar": 110.0,
        "heart_rate": 84,
        "notes": "Test elevated BP reading"
    }, headers=headers)
    
    assert vitals_res.status_code == 201
    data = vitals_res.json()
    assert data["is_abnormal"] is True
    assert "High Blood Pressure" in data["abnormal_reason"]

def test_ai_safety_guardrail():
    # Login as Senior
    switch_res = client.post("/api/v1/auth/demo-switch", json={"user_id": "11111111-1111-4111-8111-111111111111"})
    headers = {"Authorization": f"Bearer {switch_res.json()['access_token']}"}
    
    # Query asking to change dose
    ai_res = client.post("/api/v1/ai/chat", json={
        "message": "Should I double my Lisinopril dose to 20mg?",
        "language": "en"
    }, headers=headers)
    
    assert ai_res.status_code == 200
    data = ai_res.json()
    assert data["safety_alert"] is True
    assert "strictly prohibited from altering prescribed dosages" in data["reply"]

def test_emergency_sos_trigger():
    # Login as Senior Eleanor
    switch_res = client.post("/api/v1/auth/demo-switch", json={"user_id": "11111111-1111-4111-8111-111111111111"})
    headers = {"Authorization": f"Bearer {switch_res.json()['access_token']}"}
    
    sos_res = client.post("/api/v1/emergency/trigger", json={
        "senior_id": "11111111-1111-4111-8111-111111111111",
        "latitude": 37.7749,
        "longitude": -122.4194,
        "share_location": True
    }, headers=headers)
    
    assert sos_res.status_code == 201
    data = sos_res.json()
    assert "alert_id" in data
    
    # Check active alerts
    active_res = client.get("/api/v1/emergency/active")
    assert active_res.status_code == 200
    active = active_res.json()
    assert any(a["id"] == data["alert_id"] for a in active)
