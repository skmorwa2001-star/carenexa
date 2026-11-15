-- ============================================================================
-- CareNexa Supabase Row Level Security (RLS) Policies
-- Run this migration in Supabase SQL Editor for production deployment
-- ============================================================================

-- Enable RLS across all tables containing sensitive health or personal data
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE family_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE medications ENABLE ROW LEVEL SECURITY;
ALTER TABLE medication_schedules ENABLE ROW LEVEL SECURITY;
ALTER TABLE dose_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE vitals_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE medical_conditions ENABLE ROW LEVEL SECURITY;
ALTER TABLE allergies ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE healthcare_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE routine_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE routine_task_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE emergency_alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- 1. USERS POLICIES
CREATE POLICY "Users can view their own profile"
ON users FOR SELECT
USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile"
ON users FOR UPDATE
USING (auth.uid() = id);

-- 2. FAMILY_LINKS POLICIES
CREATE POLICY "Seniors and relatives can view their link"
ON family_links FOR SELECT
USING (auth.uid() = senior_id OR auth.uid() = relative_id);

CREATE POLICY "Seniors can update consent permissions"
ON family_links FOR UPDATE
USING (auth.uid() = senior_id);

-- 3. MEDICATIONS & DOSE LOGS POLICIES
CREATE POLICY "Seniors can view their medications"
ON medications FOR SELECT
USING (auth.uid() = senior_id);

CREATE POLICY "Authorized relatives can view medications"
ON medications FOR SELECT
USING (
    EXISTS (
        SELECT 1 FROM family_links
        WHERE family_links.senior_id = medications.senior_id
          AND family_links.relative_id = auth.uid()
          AND family_links.status = 'ACCEPTED'
    )
);

CREATE POLICY "Authorized relatives can update dose logs"
ON dose_logs FOR UPDATE
USING (
    auth.uid() = senior_id OR
    EXISTS (
        SELECT 1 FROM family_links
        WHERE family_links.senior_id = dose_logs.senior_id
          AND family_links.relative_id = auth.uid()
          AND family_links.status = 'ACCEPTED'
          AND family_links.can_manage_meds = 1
    )
);

-- 4. VITALS POLICIES (Strict consent verification)
CREATE POLICY "Seniors can view and insert own vitals"
ON vitals_records FOR ALL
USING (auth.uid() = senior_id);

CREATE POLICY "Family members with consent can view vitals"
ON vitals_records FOR SELECT
USING (
    EXISTS (
        SELECT 1 FROM family_links
        WHERE family_links.senior_id = vitals_records.senior_id
          AND family_links.relative_id = auth.uid()
          AND family_links.status = 'ACCEPTED'
          AND family_links.can_view_vitals = 1
    )
);

-- 5. EMERGENCY ALERTS POLICIES
CREATE POLICY "Emergency alerts viewable by senior and authorized contacts"
ON emergency_alerts FOR SELECT
USING (
    auth.uid() = senior_id OR
    EXISTS (
        SELECT 1 FROM family_links
        WHERE family_links.senior_id = emergency_alerts.senior_id
          AND family_links.relative_id = auth.uid()
          AND family_links.status = 'ACCEPTED'
          AND family_links.can_receive_emergency_alerts = 1
    )
);

-- 6. AUDIT LOGS POLICY (Append-only by system, viewable only by admins)
CREATE POLICY "Admins view audit logs"
ON audit_logs FOR SELECT
USING (
    EXISTS (
        SELECT 1 FROM users
        WHERE users.id = auth.uid()
          AND users.role = 'ADMIN'
    )
);
