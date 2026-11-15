from fastapi import APIRouter, Depends, HTTPException, status, Query
import sqlite3
import uuid
import datetime
from typing import Optional

from backend.app.database import get_db, row_to_dict, rows_to_list
from backend.app.models.schemas import AppointmentCreate, AppointmentStatusUpdate
from backend.app.security.permissions import get_current_user
from backend.app.security.audit import record_audit_event
from backend.app.services.email_service import send_healthcare_email

router = APIRouter(prefix="/api/v1/appointments", tags=["Appointments & Telehealth"])

@router.get("")
def list_appointments(
    senior_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    role = current_user["role"]
    if role == "DOCTOR":
        rows = db.execute("""
            SELECT a.*, u.full_name as senior_name, u.phone as senior_phone, u.blood_group
            FROM appointments a
            JOIN users u ON a.senior_id = u.id
            WHERE a.doctor_id = ?
            ORDER BY a.appointment_time ASC
        """, (current_user["id"],)).fetchall()
        return rows_to_list(rows)
        
    target_senior_id = senior_id or current_user["id"]
    if role != "SENIOR" and not senior_id:
        row = db.execute("SELECT senior_id FROM family_links WHERE relative_id = ? AND status = 'ACCEPTED' LIMIT 1", (current_user["id"],)).fetchone()
        if row:
            target_senior_id = row["senior_id"]

    rows = db.execute("""
        SELECT a.*, u.full_name as senior_name
        FROM appointments a
        JOIN users u ON a.senior_id = u.id
        WHERE a.senior_id = ?
        ORDER BY a.appointment_time ASC
    """, (target_senior_id,)).fetchall()
    return rows_to_list(rows)

@router.post("", status_code=status.HTTP_201_CREATED)
def schedule_appointment(
    payload: AppointmentCreate,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = payload.senior_id or current_user["id"]
    appt_id = str(uuid.uuid4())
    
    # Conflict Prevention Check
    conflict = db.execute("""
        SELECT id FROM appointments
        WHERE senior_id = ? AND appointment_time = ? AND status != 'CANCELLED'
    """, (target_senior_id, payload.appointment_time)).fetchone()
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conflict detected: An appointment is already scheduled at this exact time"
        )
        
    telehealth_url = f"https://carenexa.health/telehealth/room-{appt_id[:8]}"
    
    db.execute("""
        INSERT INTO appointments (id, senior_id, doctor_name, specialty, clinic_address, appointment_time, status, telehealth_url, symptoms_notes)
        VALUES (?, ?, ?, ?, ?, ?, 'SCHEDULED', ?, ?)
    """, (appt_id, target_senior_id, payload.doctor_name, payload.specialty, payload.clinic_address, payload.appointment_time, telehealth_url, payload.symptoms_notes))
    
    # Send email reminder
    senior = db.execute("SELECT email, full_name FROM users WHERE id = ?", (target_senior_id,)).fetchone()
    if senior:
        email_body = f"""
        <p>Dear {senior['full_name']},</p>
        <p>Your appointment has been confirmed with <strong>{payload.doctor_name} ({payload.specialty})</strong>.</p>
        <p><strong>Scheduled Time:</strong> {payload.appointment_time}</p>
        <p><strong>Location:</strong> {payload.clinic_address or 'Telehealth Virtual Room'}</p>
        <p>Virtual Consultation Link: <a href="{telehealth_url}">{telehealth_url}</a></p>
        """
        send_healthcare_email(db, senior["email"], f"Appointment Confirmation: {payload.doctor_name}", email_body)
        
    db.commit()
    record_audit_event(db, current_user["id"], "SCHEDULE_APPOINTMENT", "APPOINTMENT", appt_id, details=f"With {payload.doctor_name} at {payload.appointment_time}")
    
    return {"message": "Appointment scheduled successfully", "id": appt_id, "telehealth_url": telehealth_url}

@router.put("/{appointment_id}/status")
def update_appointment_status(
    appointment_id: str,
    payload: AppointmentStatusUpdate,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    appt = db.execute("SELECT * FROM appointments WHERE id = ?", (appointment_id,)).fetchone()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
        
    db.execute("""
        UPDATE appointments
        SET status = ?, doctor_notes = COALESCE(?, doctor_notes)
        WHERE id = ?
    """, (payload.status, payload.doctor_notes, appointment_id))
    db.commit()
    
    record_audit_event(db, current_user["id"], "UPDATE_APPOINTMENT_STATUS", "APPOINTMENT", appointment_id, details=f"Status changed to {payload.status}")
    return {"message": f"Appointment status updated to {payload.status}"}
