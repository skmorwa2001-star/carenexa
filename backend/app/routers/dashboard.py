from fastapi import APIRouter, Depends, Query
import sqlite3
import datetime
from typing import Optional

from backend.app.database import get_db, row_to_dict, rows_to_list
from backend.app.security.permissions import get_current_user
from backend.app.services.adherence_service import calculate_adherence_metrics

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])

@router.get("/summary")
def get_dashboard_summary(
    senior_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    role = current_user["role"]
    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # 1. Resolve Target Senior
    target_senior_id = None
    linked_seniors = []
    
    if role == "SENIOR":
        target_senior_id = current_user["id"]
    else:
        # Fetch all seniors linked with ACCEPTED status
        links = db.execute("""
            SELECT fl.id as link_id, fl.relationship_type, fl.can_view_vitals, fl.can_manage_meds,
                   u.id as senior_id, u.full_name, u.avatar_url, u.preferred_language, u.blood_group
            FROM family_links fl
            JOIN users u ON fl.senior_id = u.id
            WHERE fl.relative_id = ? AND fl.status = 'ACCEPTED'
        """, (current_user["id"],)).fetchall()
        linked_seniors = rows_to_list(links)
        
        if senior_id and any(s["senior_id"] == senior_id for s in linked_seniors):
            target_senior_id = senior_id
        elif linked_seniors:
            target_senior_id = linked_seniors[0]["senior_id"]

    # 2. Senior-Specific Metrics
    adherence = {}
    today_doses = []
    latest_vitals = None
    upcoming_appointments = []
    routine_tasks = []
    
    if target_senior_id:
        adherence = calculate_adherence_metrics(db, target_senior_id)
        
        # Today's dose summary
        dose_rows = db.execute("""
            SELECT d.id, d.status, d.scheduled_time, m.name, m.dosage, m.color_code, s.time_slot
            FROM dose_logs d
            JOIN medication_schedules s ON d.schedule_id = s.id
            JOIN medications m ON d.medication_id = m.id
            WHERE d.senior_id = ? AND d.dose_date = ?
            ORDER BY d.scheduled_time ASC
        """, (target_senior_id, today_str)).fetchall()
        today_doses = rows_to_list(dose_rows)
        
        # Latest vitals
        vital_row = db.execute("""
            SELECT systolic, diastolic, blood_sugar, sugar_context, heart_rate, spo2, is_abnormal, abnormal_reason, recorded_at
            FROM vitals_records
            WHERE senior_id = ?
            ORDER BY recorded_at DESC LIMIT 1
        """, (target_senior_id,)).fetchone()
        latest_vitals = row_to_dict(vital_row)
        
        # Upcoming appointments
        appt_rows = db.execute("""
            SELECT id, doctor_name, specialty, clinic_address, appointment_time, status, telehealth_url
            FROM appointments
            WHERE senior_id = ? AND status != 'CANCELLED'
            ORDER BY appointment_time ASC LIMIT 3
        """, (target_senior_id,)).fetchall()
        upcoming_appointments = rows_to_list(appt_rows)
        
        # Caregiver shift tasks
        task_rows = db.execute("""
            SELECT t.id, t.title, t.category, t.time_slot, l.status as log_status, l.notes
            FROM routine_tasks t
            LEFT JOIN routine_task_logs l ON t.id = l.task_id AND l.log_date = ?
            WHERE t.senior_id = ? AND t.is_active = 1
        """, (today_str, target_senior_id)).fetchall()
        routine_tasks = rows_to_list(task_rows)

    # 3. Recent Notifications / Family Activity Feed
    activity_query = """
        SELECT n.id, n.title, n.message, n.type, n.created_at, n.is_read, u.full_name as senior_name
        FROM notifications n
        LEFT JOIN users u ON n.senior_id = u.id
        WHERE n.user_id = ?
        ORDER BY n.created_at DESC LIMIT 10
    """
    activities = rows_to_list(db.execute(activity_query, (current_user["id"],)).fetchall())
    
    # 4. Check for Active Emergency SOS
    active_sos = None
    if target_senior_id:
        sos_row = db.execute("""
            SELECT id, triggered_at, latitude, longitude, status
            FROM emergency_alerts
            WHERE senior_id = ? AND status = 'ACTIVE'
            ORDER BY triggered_at DESC LIMIT 1
        """, (target_senior_id,)).fetchone()
        active_sos = row_to_dict(sos_row)

    return {
        "current_user": current_user,
        "selected_senior_id": target_senior_id,
        "linked_seniors": linked_seniors,
        "adherence": adherence,
        "today_doses": today_doses,
        "latest_vitals": latest_vitals,
        "upcoming_appointments": upcoming_appointments,
        "routine_tasks": routine_tasks,
        "recent_activities": activities,
        "active_emergency_sos": active_sos
    }
