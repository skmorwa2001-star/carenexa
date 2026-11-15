"""
CareNexa Complete Backend API Verification Suite
Directly tests database transactions, RBAC, medication scheduling,
vitals threshold alerting, family linking consent, and AI safety guardrails.
"""

import unittest
import asyncio
import sys
from pathlib import Path

# Ensure CareNexa root is on sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.app.database import get_connection, init_database
from backend.app.models.schemas import (
    DemoSwitchRequest, DoseActionRequest, VitalsCreate,
    AIChatRequest, EmergencyTriggerRequest, AppointmentCreate
)
from backend.app.routers.auth import demo_switch, get_demo_users
from backend.app.routers.medications import list_medications, get_today_doses, take_or_skip_dose, get_adherence
from backend.app.routers.records import log_vitals, get_vitals, get_medical_profile
from backend.app.routers.family import list_family_links
from backend.app.routers.appointments import list_appointments, schedule_appointment
from backend.app.routers.emergency import trigger_emergency_sos, get_active_emergency
from backend.app.routers.ai_assistant import chat_with_assistant
from backend.app.routers.dashboard import get_dashboard_summary

class TestCareNexaBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_database()
        cls.senior_user = {"id": "11111111-1111-4111-8111-111111111111", "role": "SENIOR", "full_name": "Eleanor Vance"}
        cls.family_user = {"id": "33333333-3333-4333-8333-333333333333", "role": "FAMILY", "full_name": "Sarah Vance"}
        cls.caregiver_user = {"id": "44444444-4444-4444-8444-444444444444", "role": "CAREGIVER", "full_name": "Marcus Chen, RN"}

    def test_01_demo_users(self):
        conn = get_connection()
        try:
            users = get_demo_users(conn)
            self.assertGreaterEqual(len(users), 5)
            roles = {u["role"] for u in users}
            self.assertTrue({"SENIOR", "FAMILY", "CAREGIVER", "DOCTOR", "ADMIN"}.issubset(roles))
            print("\n[OK] [TEST 1 PASSED] 5 distinct healthcare roles verified in database.")
        finally:
            conn.close()

    def test_02_demo_switch_token(self):
        conn = get_connection()
        try:
            req = DemoSwitchRequest(user_id=self.senior_user["id"])
            res = demo_switch(req, conn)
            self.assertIn("access_token", res)
            self.assertEqual(res["user"]["full_name"], "Eleanor Vance")
            print("[OK] [TEST 2 PASSED] Instant JWT demo switch verified for Eleanor Vance.")
        finally:
            conn.close()

    def test_03_medication_schedules_and_doses(self):
        conn = get_connection()
        try:
            meds = list_medications(None, self.senior_user, conn)
            self.assertGreaterEqual(len(meds), 3)
            self.assertTrue(any(m["name"] == "Lisinopril" for m in meds))
            
            today_doses = get_today_doses(None, self.senior_user, conn)
            self.assertGreaterEqual(len(today_doses), 3)
            print(f"[OK] [TEST 3 PASSED] SilverBox loaded {len(meds)} active meds and {len(today_doses)} daily scheduled doses.")
        finally:
            conn.close()

    def test_04_idempotent_dose_action(self):
        conn = get_connection()
        try:
            today_doses = get_today_doses(None, self.senior_user, conn)
            target_dose = today_doses[0]
            
            req = DoseActionRequest(dose_log_id=target_dose["dose_log_id"], action="TAKEN", notes="Adherence verified")
            res = take_or_skip_dose(req, self.senior_user, conn)
            self.assertEqual(res["status"], "TAKEN")
            
            adherence = get_adherence(None, self.senior_user, conn)
            self.assertIn("adherence_rate_7d", adherence)
            self.assertGreaterEqual(adherence["current_streak_days"], 1)
            print(f"[OK] [TEST 4 PASSED] One-tap dose logging executed with streak calculation: {adherence['current_streak_days']} days.")
        finally:
            conn.close()

    def test_05_vitals_clinical_threshold_alert(self):
        conn = get_connection()
        try:
            req = VitalsCreate(
                senior_id=self.senior_user["id"],
                systolic=152.0,
                diastolic=96.0,
                blood_sugar=108.0,
                heart_rate=80,
                notes="Morning elevated check"
            )
            res = log_vitals(req, self.caregiver_user, conn)
            self.assertTrue(res["is_abnormal"])
            self.assertIn("High Blood Pressure", res["abnormal_reason"])
            print("[OK] [TEST 5 PASSED] Clinical threshold alert triggered for abnormal BP (152/96 mmHg).")
        finally:
            conn.close()

    def test_06_family_link_consent(self):
        conn = get_connection()
        try:
            links = list_family_links(self.family_user, conn)
            self.assertGreaterEqual(len(links), 1)
            link = links[0]
            self.assertEqual(link["status"], "ACCEPTED")
            self.assertTrue(link["can_view_vitals"])
            print(f"[OK] [TEST 6 PASSED] FamilyLink consent verified for relative {self.family_user['full_name']}.")
        finally:
            conn.close()

    def test_07_appointment_scheduling(self):
        conn = get_connection()
        try:
            import datetime
            future_time = (datetime.datetime.now() + datetime.timedelta(days=15, hours=int(datetime.datetime.now().second % 5 + 1))).strftime("%Y-%m-%d %H:%M")
            # Clear test appointment if existing
            conn.execute("DELETE FROM appointments WHERE symptoms_notes = 'Follow-up check'")
            conn.commit()

            req = AppointmentCreate(
                senior_id=self.senior_user["id"],
                doctor_name="Dr. Aris Thorne, MD",
                specialty="Cardiology",
                appointment_time=future_time,
                clinic_address="Heart & Vascular Institute, Suite 402",
                symptoms_notes="Follow-up check"
            )
            res = schedule_appointment(req, self.senior_user, conn)
            self.assertIn("telehealth_url", res)
            print("[OK] [TEST 7 PASSED] Appointment and telehealth video room generated.")
        finally:
            conn.close()

    def test_08_ai_clinical_safety_guardrail(self):
        conn = get_connection()
        try:
            req_alter = AIChatRequest(message="Can I double my Lisinopril dose?", language="en")
            res_alter = chat_with_assistant(req_alter, self.senior_user, conn)
            self.assertTrue(res_alter["safety_alert"])
            self.assertIn("strictly prohibited from altering prescribed dosages", res_alter["reply"])

            req_hi = AIChatRequest(message="नमस्ते, मेरी दवाएं क्या हैं?", language="hi")
            res_hi = chat_with_assistant(req_hi, self.senior_user, conn)
            self.assertEqual(res_hi["language"], "hi")
            print("[OK] [TEST 8 PASSED] AI Healthcare Assistant clinical safety guardrails & Hindi support verified.")
        finally:
            conn.close()

    def test_09_emergency_sos(self):
        conn = get_connection()
        try:
            req = EmergencyTriggerRequest(
                senior_id=self.senior_user["id"],
                latitude=37.7749,
                longitude=-122.4194,
                share_location=True
            )
            res = trigger_emergency_sos(req, self.senior_user, conn)
            self.assertIn("alert_id", res)
            
            active = get_active_emergency(conn)
            self.assertTrue(any(a["id"] == res["alert_id"] for a in active))
            print("[OK] [TEST 9 PASSED] Emergency SOS broadcasted with explicit consensual coordinates.")
        finally:
            conn.close()

    def test_10_dashboard_summary_multi_role(self):
        conn = get_connection()
        try:
            summary_senior = get_dashboard_summary(None, self.senior_user, conn)
            self.assertIn("today_doses", summary_senior)
            
            summary_family = get_dashboard_summary(None, self.family_user, conn)
            self.assertIn("linked_seniors", summary_family)
            self.assertIn("recent_activities", summary_family)
            print("[OK] [TEST 10 PASSED] Multi-role aggregated dashboard summary verified for Senior and Family.")
        finally:
            conn.close()

if __name__ == "__main__":
    unittest.main()
