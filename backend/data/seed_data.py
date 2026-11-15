"""
CareNexa Realistic Healthcare Seed Data Generator
Populates realistic senior, family, caregiver, doctor profiles,
medication schedules, vitals logs, and routine tasks.
"""

import sqlite3
import uuid
import datetime
from datetime import timedelta
import bcrypt

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

# Fixed UUIDs for predictable testing and demo accounts
USER_SENIOR_ID = "11111111-1111-4111-8111-111111111111"  # Eleanor Vance (78, en)
USER_SENIOR_HI_ID = "22222222-2222-4222-8222-222222222222" # Ramesh Patel (74, hi)
USER_FAMILY_ID = "33333333-3333-4333-8333-333333333333"  # Sarah Vance (Daughter)
USER_CAREGIVER_ID = "44444444-4444-4444-8444-444444444444" # Marcus Chen (RN)
USER_DOCTOR_ID = "55555555-5555-4555-8555-555555555555" # Dr. Aris Thorne (MD)
USER_ADMIN_ID = "66666666-6666-4666-8666-666666666666"  # System Admin

MED_LISINOPRIL_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
MED_METFORMIN_ID = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
MED_ATORVASTATIN_ID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
MED_VITAMIN_D_ID = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"

def seed_database(conn: sqlite3.Connection):
    cursor = conn.cursor()
    
    # Check if already seeded
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] > 0:
        return  # Already seeded
    
    print("[CareNexa] Seeding initial healthcare data...")
    now = datetime.datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    default_pw_hash = hash_password("CareNexa@2026")
    
    # 1. Users
    users = [
        (
            USER_SENIOR_ID, "eleanor@carenexa.health", default_pw_hash, "Eleanor Vance",
            "SENIOR", "+1 (555) 234-5678", "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=150",
            "en", "1948-04-12", "O+", "Sarah Vance (Daughter)", "+1 (555) 345-6789", 1
        ),
        (
            USER_SENIOR_HI_ID, "ramesh@carenexa.health", default_pw_hash, "Ramesh Patel",
            "SENIOR", "+91 98765 43210", "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150",
            "hi", "1952-08-20", "B+", "Sarah Vance (Guardian)", "+1 (555) 345-6789", 1
        ),
        (
            USER_FAMILY_ID, "sarah@carenexa.health", default_pw_hash, "Sarah Vance",
            "FAMILY", "+1 (555) 345-6789", "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150",
            "en", "1982-11-05", "A+", "Marcus Chen", "+1 (555) 456-7890", 1
        ),
        (
            USER_CAREGIVER_ID, "marcus@carenexa.health", default_pw_hash, "Marcus Chen, RN",
            "CAREGIVER", "+1 (555) 456-7890", "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150",
            "en", "1990-03-15", "O+", "St. Jude Geriatric Care", "+1 (555) 999-0000", 1
        ),
        (
            USER_DOCTOR_ID, "dr.thorne@carenexa.health", default_pw_hash, "Dr. Aris Thorne, MD",
            "DOCTOR", "+1 (555) 789-0123", "https://images.unsplash.com/photo-1622253692010-333f2da6031d?w=150",
            "en", "1975-06-22", "AB+", "Heart & Vascular Clinic", "+1 (555) 789-0123", 1
        ),
        (
            USER_ADMIN_ID, "admin@carenexa.health", default_pw_hash, "CareNexa Administrator",
            "ADMIN", "+1 (555) 000-1111", None, "en", "1988-01-01", "O-", None, None, 1
        )
    ]
    cursor.executemany("""
        INSERT INTO users (id, email, password_hash, full_name, role, phone, avatar_url, preferred_language, date_of_birth, blood_group, emergency_contact_name, emergency_contact_phone, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, users)

    # 2. FamilyLinks (Sarah linked to Eleanor & Ramesh with consent)
    family_links = [
        (str(uuid.uuid4()), USER_SENIOR_ID, USER_FAMILY_ID, "DAUGHTER", "ACCEPTED", 1, 1, 1, 1, "INV-ELEANOR-SARAH", (now - timedelta(days=60)).isoformat(), (now - timedelta(days=60)).isoformat()),
        (str(uuid.uuid4()), USER_SENIOR_HI_ID, USER_FAMILY_ID, "GUARDIAN", "ACCEPTED", 1, 1, 1, 1, "INV-RAMESH-SARAH", (now - timedelta(days=30)).isoformat(), (now - timedelta(days=30)).isoformat()),
        (str(uuid.uuid4()), USER_SENIOR_ID, USER_CAREGIVER_ID, "PRIMARY_CAREGIVER", "ACCEPTED", 1, 1, 1, 0, "INV-ELEANOR-MARCUS", (now - timedelta(days=45)).isoformat(), (now - timedelta(days=45)).isoformat()),
    ]
    cursor.executemany("""
        INSERT INTO family_links (id, senior_id, relative_id, relationship_type, status, can_view_vitals, can_manage_meds, can_receive_emergency_alerts, location_sharing_consent, invite_code, invited_at, accepted_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, family_links)

    # 3. Medications (For Eleanor)
    meds = [
        (
            MED_LISINOPRIL_ID, USER_SENIOR_ID, "Lisinopril", "10mg", "TABLET",
            "Take 1 tablet every morning with a full glass of water.",
            "सुबह एक गिलास पानी के साथ 1 गोली लें।",
            24, 5, "Dr. Aris Thorne", (now - timedelta(days=60)).strftime("%Y-%m-%d"), None, "#2563EB", 1
        ),
        (
            MED_METFORMIN_ID, USER_SENIOR_ID, "Metformin HCl", "500mg", "TABLET",
            "Take 1 tablet twice daily with breakfast and dinner to avoid upset stomach.",
            "नाश्ते और रात के खाने के साथ 1 गोली लें।",
            12, 10, "Dr. Aris Thorne", (now - timedelta(days=90)).strftime("%Y-%m-%d"), None, "#059669", 1
        ),
        (
            MED_ATORVASTATIN_ID, USER_SENIOR_ID, "Atorvastatin", "20mg", "TABLET",
            "Take 1 tablet at bedtime. Avoid grapefruit juice.",
            "सोते समय 1 गोली लें। मौसमी या अंगूर के रस से बचें।",
            4, 7, "Dr. Aris Thorne", (now - timedelta(days=45)).strftime("%Y-%m-%d"), None, "#D97706", 1
        ),
        (
            MED_VITAMIN_D_ID, USER_SENIOR_ID, "Vitamin D3", "1000 IU", "CAPSULE",
            "Take 1 softgel daily after lunch.",
            "दोपहर के खाने के बाद 1 कैप्सूल लें।",
            45, 10, "Dr. Aris Thorne", (now - timedelta(days=30)).strftime("%Y-%m-%d"), None, "#8B5CF6", 1
        )
    ]
    cursor.executemany("""
        INSERT INTO medications (id, senior_id, name, dosage, form, instructions, instructions_hi, total_stock, low_stock_threshold, prescribed_by, start_date, end_date, color_code, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, meds)

    # 4. Medication Schedules
    SCHED_LISINOPRIL_MORN = "s-1111-1111-1111"
    SCHED_METFORMIN_MORN = "s-2222-2222-2222"
    SCHED_METFORMIN_EVE = "s-2222-2222-3333"
    SCHED_VITAMIN_AFT = "s-3333-3333-3333"
    SCHED_ATORVASTATIN_BED = "s-4444-4444-4444"

    schedules = [
        (SCHED_LISINOPRIL_MORN, MED_LISINOPRIL_ID, "MORNING", "08:00", "MON,TUE,WED,THU,FRI,SAT,SUN", 45, 1),
        (SCHED_METFORMIN_MORN, MED_METFORMIN_ID, "MORNING", "08:00", "MON,TUE,WED,THU,FRI,SAT,SUN", 45, 1),
        (SCHED_VITAMIN_AFT, MED_VITAMIN_D_ID, "AFTERNOON", "13:00", "MON,TUE,WED,THU,FRI,SAT,SUN", 45, 1),
        (SCHED_METFORMIN_EVE, MED_METFORMIN_ID, "EVENING", "19:00", "MON,TUE,WED,THU,FRI,SAT,SUN", 45, 1),
        (SCHED_ATORVASTATIN_BED, MED_ATORVASTATIN_ID, "NIGHT", "22:00", "MON,TUE,WED,THU,FRI,SAT,SUN", 45, 1),
    ]
    cursor.executemany("""
        INSERT INTO medication_schedules (id, medication_id, time_slot, scheduled_time, days_of_week, grace_period_minutes, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, schedules)

    # 5. Historical & Today's Dose Logs (7-day adherence history)
    dose_logs = []
    for day_offset in range(6, 0, -1):
        past_date = (now - timedelta(days=day_offset)).strftime("%Y-%m-%d")
        for sched_id, med_id, time_slot, sched_time, _, grace, _ in schedules:
            # 95% taken on time, 1 skip on day 4
            if day_offset == 4 and sched_id == SCHED_METFORMIN_EVE:
                status = "SKIPPED"
                skip_reason = "Mild nausea after light dinner"
                rec_at = f"{past_date}T19:20:00"
            else:
                status = "TAKEN"
                skip_reason = None
                rec_at = f"{past_date}T{sched_time}:05"

            grace_until = f"{past_date}T{sched_time}:45"
            dose_logs.append((
                str(uuid.uuid4()), sched_id, med_id, USER_SENIOR_ID, past_date, sched_time, grace_until,
                status, rec_at, USER_SENIOR_ID, skip_reason, "Historical routine log"
            ))

    # Today's dose logs: Morning TAKEN, Afternoon PENDING, Evening & Night PENDING
    grace_morn = f"{today_str}T08:45:00"
    grace_aft = f"{today_str}T13:45:00"
    grace_eve = f"{today_str}T19:45:00"
    grace_bed = f"{today_str}T22:45:00"

    dose_logs.append((
        str(uuid.uuid4()), SCHED_LISINOPRIL_MORN, MED_LISINOPRIL_ID, USER_SENIOR_ID, today_str, "08:00", grace_morn,
        "TAKEN", f"{today_str}T08:05:12", USER_SENIOR_ID, None, "Taken with breakfast"
    ))
    dose_logs.append((
        str(uuid.uuid4()), SCHED_METFORMIN_MORN, MED_METFORMIN_ID, USER_SENIOR_ID, today_str, "08:00", grace_morn,
        "TAKEN", f"{today_str}T08:06:01", USER_SENIOR_ID, None, "Taken with morning oats"
    ))
    dose_logs.append((
        str(uuid.uuid4()), SCHED_VITAMIN_AFT, MED_VITAMIN_D_ID, USER_SENIOR_ID, today_str, "13:00", grace_aft,
        "PENDING", None, None, None, None
    ))
    dose_logs.append((
        str(uuid.uuid4()), SCHED_METFORMIN_EVE, MED_METFORMIN_ID, USER_SENIOR_ID, today_str, "19:00", grace_eve,
        "PENDING", None, None, None, None
    ))
    dose_logs.append((
        str(uuid.uuid4()), SCHED_ATORVASTATIN_BED, MED_ATORVASTATIN_ID, USER_SENIOR_ID, today_str, "22:00", grace_bed,
        "PENDING", None, None, None, None
    ))

    cursor.executemany("""
        INSERT INTO dose_logs (id, schedule_id, medication_id, senior_id, dose_date, scheduled_time, grace_until, status, recorded_at, confirmed_by_id, skip_reason, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, dose_logs)

    # 6. Vitals Records (Last 5 days)
    vitals = [
        (str(uuid.uuid4()), USER_SENIOR_ID, 120.0, 78.0, 105.0, "FASTING", 72, 98.0, 98.4, 68.2, 0, None, USER_CAREGIVER_ID, (now - timedelta(days=4)).isoformat(), "Normal morning check"),
        (str(uuid.uuid4()), USER_SENIOR_ID, 122.0, 80.0, 138.0, "POST_PRANDIAL", 74, 98.5, 98.6, 68.0, 0, None, USER_SENIOR_ID, (now - timedelta(days=3)).isoformat(), "After lunch check"),
        (str(uuid.uuid4()), USER_SENIOR_ID, 145.0, 92.0, 112.0, "FASTING", 80, 97.0, 98.7, 68.1, 1, "Elevated Blood Pressure: 145/92 mmHg", USER_CAREGIVER_ID, (now - timedelta(days=2)).isoformat(), "Felt slightly fatigued in morning"),
        (str(uuid.uuid4()), USER_SENIOR_ID, 124.0, 82.0, 108.0, "FASTING", 70, 98.0, 98.2, 68.0, 0, None, USER_CAREGIVER_ID, (now - timedelta(days=1)).isoformat(), "BP stabilized after rest"),
        (str(uuid.uuid4()), USER_SENIOR_ID, 118.0, 76.0, 102.0, "FASTING", 68, 99.0, 98.4, 67.9, 0, None, USER_CAREGIVER_ID, now.isoformat(), "Today's check: excellent reading"),
    ]
    cursor.executemany("""
        INSERT INTO vitals_records (id, senior_id, systolic, diastolic, blood_sugar, sugar_context, heart_rate, spo2, temperature, weight, is_abnormal, abnormal_reason, recorded_by_id, recorded_at, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, vitals)

    # 7. Medical Conditions & Allergies
    conditions = [
        (str(uuid.uuid4()), USER_SENIOR_ID, "Essential Hypertension", "2018-05-10", "MODERATE", "Managed with Lisinopril 10mg daily"),
        (str(uuid.uuid4()), USER_SENIOR_ID, "Type 2 Diabetes Mellitus", "2019-11-22", "MODERATE", "Well-controlled with Metformin and diet"),
        (str(uuid.uuid4()), USER_SENIOR_ID, "Mild Osteoarthritis (Right Knee)", "2021-02-14", "MILD", "Gentle walking recommended"),
    ]
    cursor.executemany("""
        INSERT INTO medical_conditions (id, senior_id, condition_name, diagnosed_date, severity, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, conditions)

    allergies = [
        (str(uuid.uuid4()), USER_SENIOR_ID, "Penicillin", "Anaphylaxis and hives", "SEVERE"),
        (str(uuid.uuid4()), USER_SENIOR_ID, "Sulfa Antibiotics", "Skin rash and itching", "MODERATE"),
    ]
    cursor.executemany("""
        INSERT INTO allergies (id, senior_id, allergen, reaction, severity)
        VALUES (?, ?, ?, ?, ?)
    """, allergies)

    # 8. Appointments
    appts = [
        (
            str(uuid.uuid4()), USER_SENIOR_ID, USER_DOCTOR_ID, "Dr. Aris Thorne, MD", "Cardiology",
            "Heart & Vascular Institute, Suite 402", (now + timedelta(days=3, hours=2)).strftime("%Y-%m-%d 10:30"),
            "CONFIRMED", "https://carenexa.health/telehealth/room-thorne-vance", "Quarterly blood pressure and lipid review",
            "Please bring recent BP logs"
        ),
        (
            str(uuid.uuid4()), USER_SENIOR_ID, None, "Dr. Anita Desai, DDS", "Geriatric Dentistry",
            "Downtown Dental Care, 5th Floor", (now + timedelta(days=12, hours=4)).strftime("%Y-%m-%d 14:00"),
            "SCHEDULED", None, "Routine dental cleaning and checkup", None
        )
    ]
    cursor.executemany("""
        INSERT INTO appointments (id, senior_id, doctor_id, doctor_name, specialty, clinic_address, appointment_time, status, telehealth_url, symptoms_notes, doctor_notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, appts)

    # 9. Routine Tasks for Caregiver Marcus
    tasks = [
        ("task-1", USER_SENIOR_ID, "Morning 20-min Garden Walk", "EXERCISE", "MORNING", "Assisted gentle walking with walker", USER_CAREGIVER_ID, 1),
        ("task-2", USER_SENIOR_ID, "Vitals Check & Blood Sugar Log", "CHECKIN", "MORNING", "Measure BP and fasting sugar", USER_CAREGIVER_ID, 1),
        ("task-3", USER_SENIOR_ID, "Hydration Check (2 glasses water)", "NUTRITION", "AFTERNOON", "Encourage warm water with lemon", USER_CAREGIVER_ID, 1),
        ("task-4", USER_SENIOR_ID, "Knee Mobility Stretching", "EXERCISE", "AFTERNOON", "Gentle seated leg extensions", USER_CAREGIVER_ID, 1),
    ]
    cursor.executemany("""
        INSERT INTO routine_tasks (id, senior_id, title, category, time_slot, description, assigned_caregiver_id, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, tasks)

    # Today's task logs
    task_logs = [
        (str(uuid.uuid4()), "task-1", USER_SENIOR_ID, today_str, "COMPLETED", f"{today_str}T07:45:00", USER_CAREGIVER_ID, "Completed 18 mins walk around garden, mood happy"),
        (str(uuid.uuid4()), "task-2", USER_SENIOR_ID, today_str, "COMPLETED", f"{today_str}T08:00:00", USER_CAREGIVER_ID, "BP 118/76, Sugar 102 mg/dL"),
        (str(uuid.uuid4()), "task-3", USER_SENIOR_ID, today_str, "PENDING", None, None, None),
        (str(uuid.uuid4()), "task-4", USER_SENIOR_ID, today_str, "PENDING", None, None, None),
    ]
    cursor.executemany("""
        INSERT INTO routine_task_logs (id, task_id, senior_id, log_date, status, completed_at, completed_by_id, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, task_logs)

    # 10. Sample Healthcare Documents
    docs = [
        (str(uuid.uuid4()), USER_SENIOR_ID, "Cardiology Consultation Summary", "DISCHARGE_SUMMARY", "prescriptions/cardio_summary.pdf", 450200, "application/pdf", "Diagnosis: Essential Hypertension. Continue Lisinopril 10mg daily. Next follow-up in 3 months.", "Dr. Aris Thorne", USER_DOCTOR_ID),
        (str(uuid.uuid4()), USER_SENIOR_ID, "Comprehensive Blood Panel (Lipids & HbA1c)", "LAB_REPORT", "prescriptions/blood_report.pdf", 780400, "application/pdf", "HbA1c: 6.4% (Good control). Total Cholesterol: 185 mg/dL. Triglycerides: 140 mg/dL.", "Quest Diagnostics", USER_CAREGIVER_ID)
    ]
    cursor.executemany("""
        INSERT INTO healthcare_documents (id, senior_id, title, doc_type, file_path, file_size, mime_type, ocr_extracted_text, doctor_name, uploaded_by_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, docs)

    # 11. Notifications
    notifs = [
        (str(uuid.uuid4()), USER_FAMILY_ID, USER_SENIOR_ID, "Morning Medication Confirmed", "Eleanor Vance took Lisinopril (10mg) and Metformin (500mg) at 8:05 AM.", "DOSE_REMINDER", "IN_APP", "DELIVERED", "sarah@carenexa.health", None, 0),
        (str(uuid.uuid4()), USER_FAMILY_ID, USER_SENIOR_ID, "Vitals Check: Excellent", "Morning Blood Pressure 118/76 mmHg and Blood Sugar 102 mg/dL.", "GENERAL", "IN_APP", "DELIVERED", "sarah@carenexa.health", None, 0),
        (str(uuid.uuid4()), USER_SENIOR_ID, USER_SENIOR_ID, "Refill Alert: Atorvastatin", "You have 4 tablets of Atorvastatin remaining. Refill ordered.", "REFILL_ALERT", "IN_APP", "NOT_APPLICABLE", None, None, 0),
        (str(uuid.uuid4()), USER_FAMILY_ID, USER_SENIOR_ID, "Refill Alert: Atorvastatin (4 days left)", "Eleanor has 4 tablets left of Atorvastatin 20mg. Refill recommended.", "REFILL_ALERT", "EMAIL", "SENT", "sarah@carenexa.health", None, 0),
    ]
    cursor.executemany("""
        INSERT INTO notifications (id, user_id, senior_id, title, message, type, channel, email_status, email_recipient, email_error, is_read)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, notifs)

    # 12. Initial Audit Log
    cursor.execute("""
        INSERT INTO audit_logs (id, actor_id, action, resource_type, resource_id, ip_address, details)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (str(uuid.uuid4()), USER_ADMIN_ID, "SYSTEM_SEED", "SYSTEM", None, "127.0.0.1", "Initial healthcare demo data loaded successfully"))

    conn.commit()
    print("[CareNexa] Database initialized and seeded with 6 user profiles, schedules, vitals, and routines.")
