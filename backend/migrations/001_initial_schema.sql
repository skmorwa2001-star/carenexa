-- ============================================================================
-- CareNexa Master Database Schema (Compatible with SQLite and PostgreSQL / Supabase)
-- ============================================================================

-- 1. USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('SENIOR', 'FAMILY', 'CAREGIVER', 'DOCTOR', 'ADMIN')),
    phone TEXT,
    avatar_url TEXT,
    preferred_language TEXT DEFAULT 'en' CHECK(preferred_language IN ('en', 'hi')),
    date_of_birth TEXT,
    blood_group TEXT,
    emergency_contact_name TEXT,
    emergency_contact_phone TEXT,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. FAMILY_LINKS TABLE (Consent-based relationships)
CREATE TABLE IF NOT EXISTS family_links (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    relative_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    relationship_type TEXT NOT NULL, -- e.g. 'DAUGHTER', 'SON', 'SPOUSE', 'PRIMARY_CAREGIVER'
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING', 'ACCEPTED', 'REJECTED', 'REVOKED')),
    can_view_vitals INTEGER DEFAULT 1,
    can_manage_meds INTEGER DEFAULT 1,
    can_receive_emergency_alerts INTEGER DEFAULT 1,
    location_sharing_consent INTEGER DEFAULT 0,
    invite_code TEXT UNIQUE,
    invited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    accepted_at TIMESTAMP,
    UNIQUE(senior_id, relative_id)
);

-- 3. MEDICATIONS TABLE
CREATE TABLE IF NOT EXISTS medications (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    dosage TEXT NOT NULL, -- e.g., '500mg', '10mg'
    form TEXT DEFAULT 'TABLET', -- TABLET, CAPSULE, SYRUP, INJECTION, DROPS
    instructions TEXT, -- e.g. 'Take with water after breakfast'
    instructions_hi TEXT, -- Hindi translation for audio speech
    total_stock INTEGER DEFAULT 30,
    low_stock_threshold INTEGER DEFAULT 5,
    prescribed_by TEXT, -- Doctor name
    start_date TEXT NOT NULL,
    end_date TEXT,
    color_code TEXT DEFAULT '#3B82F6',
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. MEDICATION_SCHEDULES TABLE
CREATE TABLE IF NOT EXISTS medication_schedules (
    id TEXT PRIMARY KEY,
    medication_id TEXT NOT NULL REFERENCES medications(id) ON DELETE CASCADE,
    time_slot TEXT NOT NULL CHECK(time_slot IN ('MORNING', 'AFTERNOON', 'EVENING', 'NIGHT')),
    scheduled_time TEXT NOT NULL, -- '08:00', '13:00', '19:00', '22:00'
    days_of_week TEXT DEFAULT 'MON,TUE,WED,THU,FRI,SAT,SUN',
    grace_period_minutes INTEGER DEFAULT 45,
    is_active INTEGER DEFAULT 1
);

-- 5. DOSE_LOGS TABLE (Adherence tracking)
CREATE TABLE IF NOT EXISTS dose_logs (
    id TEXT PRIMARY KEY,
    schedule_id TEXT NOT NULL REFERENCES medication_schedules(id) ON DELETE CASCADE,
    medication_id TEXT NOT NULL REFERENCES medications(id) ON DELETE CASCADE,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    dose_date TEXT NOT NULL, -- YYYY-MM-DD
    scheduled_time TEXT NOT NULL, -- HH:MM
    grace_until TEXT NOT NULL, -- ISO timestamp when grace expires
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING', 'TAKEN', 'SKIPPED', 'MISSED')),
    recorded_at TIMESTAMP,
    confirmed_by_id TEXT REFERENCES users(id),
    skip_reason TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(schedule_id, dose_date)
);

-- 6. VITALS_RECORDS TABLE
CREATE TABLE IF NOT EXISTS vitals_records (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    systolic REAL,
    diastolic REAL,
    blood_sugar REAL,
    sugar_context TEXT CHECK(sugar_context IN ('FASTING', 'POST_PRANDIAL', 'RANDOM', NULL)),
    heart_rate INTEGER,
    spo2 REAL,
    temperature REAL,
    weight REAL,
    is_abnormal INTEGER DEFAULT 0,
    abnormal_reason TEXT,
    recorded_by_id TEXT REFERENCES users(id),
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

-- 7. MEDICAL_CONDITIONS & ALLERGIES
CREATE TABLE IF NOT EXISTS medical_conditions (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    condition_name TEXT NOT NULL,
    diagnosed_date TEXT,
    severity TEXT DEFAULT 'MODERATE' CHECK(severity IN ('MILD', 'MODERATE', 'SEVERE')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS allergies (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    allergen TEXT NOT NULL, -- e.g. 'Penicillin', 'Peanuts'
    reaction TEXT, -- e.g. 'Rash, breathing difficulty'
    severity TEXT DEFAULT 'SEVERE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. APPOINTMENTS TABLE
CREATE TABLE IF NOT EXISTS appointments (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    doctor_id TEXT REFERENCES users(id),
    doctor_name TEXT NOT NULL,
    specialty TEXT NOT NULL,
    clinic_address TEXT,
    appointment_time TEXT NOT NULL, -- ISO timestamp
    status TEXT NOT NULL DEFAULT 'SCHEDULED' CHECK(status IN ('SCHEDULED', 'CONFIRMED', 'COMPLETED', 'CANCELLED')),
    telehealth_url TEXT,
    symptoms_notes TEXT,
    doctor_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 9. HEALTHCARE_DOCUMENTS TABLE (Prescriptions, Lab Reports)
CREATE TABLE IF NOT EXISTS healthcare_documents (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    doc_type TEXT NOT NULL CHECK(doc_type IN ('PRESCRIPTION', 'LAB_REPORT', 'DISCHARGE_SUMMARY', 'INSURANCE', 'OTHER')),
    file_path TEXT NOT NULL,
    file_size INTEGER,
    mime_type TEXT,
    ocr_extracted_text TEXT,
    doctor_name TEXT,
    uploaded_by_id TEXT REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 10. ROUTINE_TASKS & LOGS (Caregiver shift checklist)
CREATE TABLE IF NOT EXISTS routine_tasks (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('HYGIENE', 'NUTRITION', 'EXERCISE', 'MEDICATION', 'SOCIAL', 'CHECKIN')),
    time_slot TEXT DEFAULT 'MORNING',
    description TEXT,
    assigned_caregiver_id TEXT REFERENCES users(id),
    is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS routine_task_logs (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL REFERENCES routine_tasks(id) ON DELETE CASCADE,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING', 'COMPLETED', 'SKIPPED')),
    completed_at TIMESTAMP,
    completed_by_id TEXT REFERENCES users(id),
    notes TEXT,
    UNIQUE(task_id, log_date)
);

-- 11. EMERGENCY_ALERTS TABLE (SOS)
CREATE TABLE IF NOT EXISTS emergency_alerts (
    id TEXT PRIMARY KEY,
    senior_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE', 'ACKNOWLEDGED', 'RESOLVED')),
    latitude REAL,
    longitude REAL,
    location_accuracy REAL,
    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    resolved_by_id TEXT REFERENCES users(id),
    resolution_notes TEXT
);

-- 12. NOTIFICATIONS TABLE (In-app and Email Tracking)
CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    senior_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('DOSE_REMINDER', 'DOSE_MISSED', 'VITALS_WARNING', 'EMERGENCY_SOS', 'APPOINTMENT_REMINDER', 'REFILL_ALERT', 'GENERAL')),
    channel TEXT DEFAULT 'IN_APP',
    email_status TEXT DEFAULT 'PENDING' CHECK(email_status IN ('PENDING', 'SENT', 'DELIVERED', 'FAILED', 'NOT_APPLICABLE')),
    email_recipient TEXT,
    email_error TEXT,
    is_read INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 13. AUDIT_LOGS TABLE (Security & Compliance)
CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    actor_id TEXT REFERENCES users(id),
    action TEXT NOT NULL, -- e.g. 'LOGIN', 'VIEW_VITALS', 'UPDATE_DOSE', 'TRIGGER_SOS', 'GRANT_CONSENT'
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    ip_address TEXT,
    user_agent TEXT,
    details TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_dose_logs_lookup ON dose_logs(senior_id, dose_date, status);
CREATE INDEX IF NOT EXISTS idx_vitals_senior ON vitals_records(senior_id, recorded_at);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, is_read);
CREATE INDEX IF NOT EXISTS idx_family_links_senior ON family_links(senior_id, status);
