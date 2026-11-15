from fastapi import APIRouter, Depends, HTTPException, status, Query
import sqlite3
import uuid
import datetime
from datetime import timedelta
from typing import Optional

from backend.app.database import get_db, row_to_dict, rows_to_list
from backend.app.models.schemas import MedicationCreate, MedicationUpdate, DoseActionRequest, StockRefillRequest
from backend.app.security.permissions import get_current_user, verify_family_consent
from backend.app.services.websocket_hub import ws_hub
from backend.app.services.adherence_service import calculate_adherence_metrics, evaluate_grace_periods
from backend.app.services.email_service import send_healthcare_email
from backend.app.security.audit import record_audit_event

router = APIRouter(prefix="/api/v1/medications", tags=["SilverBox - Medication Management"])

def _resolve_senior_id(current_user: dict, requested_senior_id: Optional[str], db: sqlite3.Connection) -> str:
    """Helper to determine the target senior ID and enforce consent validation."""
    if current_user["role"] == "SENIOR":
        return current_user["id"]
    
    if not requested_senior_id:
        # Default to the first linked senior with accepted status
        row = db.execute("""
            SELECT senior_id FROM family_links
            WHERE relative_id = ? AND status = 'ACCEPTED'
            LIMIT 1
        """, (current_user["id"],)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No accepted elderly profile linked to your account")
        return row["senior_id"]
        
    if not verify_family_consent(db, requested_senior_id, current_user["id"], "can_manage_meds"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Consent required: You do not have permission to access or manage this senior's medications"
        )
    return requested_senior_id

@router.get("")
def list_medications(
    senior_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = _resolve_senior_id(current_user, senior_id, db)
    rows = db.execute("""
        SELECT * FROM medications
        WHERE senior_id = ? AND is_active = 1
        ORDER BY created_at DESC
    """, (target_senior_id,)).fetchall()
    
    medications = rows_to_list(rows)
    for med in medications:
        sched_rows = db.execute("""
            SELECT * FROM medication_schedules
            WHERE medication_id = ? AND is_active = 1
            ORDER BY scheduled_time ASC
        """, (med["id"],)).fetchall()
        med["schedules"] = rows_to_list(sched_rows)
        
    return medications

@router.post("", status_code=status.HTTP_201_CREATED)
def create_medication(
    payload: MedicationCreate,
    senior_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = _resolve_senior_id(current_user, senior_id, db)
    med_id = str(uuid.uuid4())
    
    db.execute("""
        INSERT INTO medications (id, senior_id, name, dosage, form, instructions, instructions_hi, total_stock, low_stock_threshold, prescribed_by, start_date, end_date, color_code)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        med_id, target_senior_id, payload.name, payload.dosage, payload.form,
        payload.instructions, payload.instructions_hi, payload.total_stock,
        payload.low_stock_threshold, payload.prescribed_by, payload.start_date,
        payload.end_date, payload.color_code
    ))
    
    # Insert schedules
    for slot, time_str in zip(payload.time_slots, payload.scheduled_times):
        sched_id = str(uuid.uuid4())
        db.execute("""
            INSERT INTO medication_schedules (id, medication_id, time_slot, scheduled_time, grace_period_minutes)
            VALUES (?, ?, ?, ?, ?)
        """, (sched_id, med_id, slot, time_str, 45))
        
    db.commit()
    record_audit_event(db, current_user["id"], "CREATE_MEDICATION", "MEDICATION", med_id, details=f"Added {payload.name} {payload.dosage}")
    
    return {"message": "Medication registered successfully", "id": med_id}

@router.get("/today-doses")
def get_today_doses(
    senior_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """
    Returns today's doses for the senior, evaluating grace periods.
    Automatically initializes PENDING dose records for today if not yet created.
    """
    target_senior_id = _resolve_senior_id(current_user, senior_id, db)
    evaluate_grace_periods(db) # Run safety check on grace periods
    
    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # Check all active schedules for this senior
    active_schedules = db.execute("""
        SELECT s.id as schedule_id, s.time_slot, s.scheduled_time, s.grace_period_minutes,
               m.id as medication_id, m.name, m.dosage, m.form, m.instructions, m.instructions_hi,
               m.color_code, m.total_stock, m.low_stock_threshold
        FROM medication_schedules s
        JOIN medications m ON s.medication_id = m.id
        WHERE m.senior_id = ? AND m.is_active = 1 AND s.is_active = 1
        ORDER BY s.scheduled_time ASC
    """, (target_senior_id,)).fetchall()
    
    # Ensure a dose_log entry exists for each schedule today
    for sched in active_schedules:
        existing = db.execute("""
            SELECT id FROM dose_logs
            WHERE schedule_id = ? AND dose_date = ?
        """, (sched["schedule_id"], today_str)).fetchone()
        
        if not existing:
            # Calculate grace expiration timestamp
            sched_time_parts = sched["scheduled_time"].split(":")
            hour = int(sched_time_parts[0])
            minute = int(sched_time_parts[1])
            grace_dt = datetime.datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0) + timedelta(minutes=sched["grace_period_minutes"])
            
            db.execute("""
                INSERT INTO dose_logs (id, schedule_id, medication_id, senior_id, dose_date, scheduled_time, grace_until, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING')
            """, (str(uuid.uuid4()), sched["schedule_id"], sched["medication_id"], target_senior_id, today_str, sched["scheduled_time"], grace_dt.strftime("%Y-%m-%dT%H:%M:%S")))
            
    db.commit()
    
    # Return today's enriched dose logs
    rows = db.execute("""
        SELECT d.id as dose_log_id, d.status, d.scheduled_time, d.grace_until, d.recorded_at, d.skip_reason,
               s.time_slot, m.id as medication_id, m.name as med_name, m.dosage, m.form,
               m.instructions, m.instructions_hi, m.color_code, m.total_stock, m.low_stock_threshold
        FROM dose_logs d
        JOIN medication_schedules s ON d.schedule_id = s.id
        JOIN medications m ON d.medication_id = m.id
        WHERE d.senior_id = ? AND d.dose_date = ?
        ORDER BY d.scheduled_time ASC
    """, (target_senior_id, today_str)).fetchall()
    
    return rows_to_list(rows)

@router.post("/dose-action")
def take_or_skip_dose(
    payload: DoseActionRequest,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """
    Idempotent mark-taken or skip action.
    Triggers stock decrement, refills verification, WebSocket broadcast, and family notifications.
    """
    dose = db.execute("""
        SELECT d.*, m.name as med_name, m.dosage, m.total_stock, m.low_stock_threshold, u.full_name as senior_name
        FROM dose_logs d
        JOIN medications m ON d.medication_id = m.id
        JOIN users u ON d.senior_id = u.id
        WHERE d.id = ?
    """, (payload.dose_log_id,)).fetchone()
    
    if not dose:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dose record not found")
        
    senior_id = dose["senior_id"]
    if current_user["role"] != "SENIOR" and not verify_family_consent(db, senior_id, current_user["id"], "can_manage_meds"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Consent required to record medication adherence")
        
    now = datetime.datetime.now()
    now_iso = now.isoformat()
    now_display = now.strftime("%I:%M %p")
    
    if payload.action == "TAKEN":
        # Deduct 1 from stock if previously PENDING or SKIPPED
        if dose["status"] != "TAKEN":
            new_stock = max(0, dose["total_stock"] - 1)
            db.execute("UPDATE medications SET total_stock = ? WHERE id = ?", (new_stock, dose["medication_id"]))
            
            # Check for low-stock threshold warning
            if new_stock <= dose["low_stock_threshold"]:
                refill_msg = f"{dose['med_name']} has only {new_stock} doses remaining. Please order a refill soon."
                # Notify senior and family
                notif_id = str(uuid.uuid4())
                db.execute("""
                    INSERT INTO notifications (id, user_id, senior_id, title, message, type, channel)
                    VALUES (?, ?, ?, 'Low Medication Stock Warning', ?, 'REFILL_ALERT', 'IN_APP')
                """, (notif_id, senior_id, senior_id, refill_msg))
                
                # Also alert family
                family_links = db.execute("SELECT relative_id FROM family_links WHERE senior_id = ? AND status = 'ACCEPTED'", (senior_id,)).fetchall()
                for fl in family_links:
                    rel = db.execute("SELECT email FROM users WHERE id = ?", (fl["relative_id"],)).fetchone()
                    if rel:
                        rel_notif_id = str(uuid.uuid4())
                        db.execute("""
                            INSERT INTO notifications (id, user_id, senior_id, title, message, type, channel, email_recipient)
                            VALUES (?, ?, ?, 'Refill Alert: Low Stock', ?, 'REFILL_ALERT', 'EMAIL', ?)
                        """, (rel_notif_id, fl["relative_id"], senior_id, refill_msg, rel["email"]))
                        send_healthcare_email(db, rel["email"], f"CareNexa Alert: Low Stock for {dose['med_name']}", refill_msg, rel_notif_id)

        db.execute("""
            UPDATE dose_logs
            SET status = 'TAKEN', recorded_at = ?, confirmed_by_id = ?, skip_reason = NULL, notes = ?
            WHERE id = ?
        """, (now_iso, current_user["id"], payload.notes or "Taken on schedule", payload.dose_log_id))
        
        event_title = f"{dose['senior_name']} took {dose['med_name']} ({dose['dosage']})"
        event_desc = f"Recorded at {now_display} by {current_user['full_name']}."
        
    else: # SKIPPED
        db.execute("""
            UPDATE dose_logs
            SET status = 'SKIPPED', recorded_at = ?, confirmed_by_id = ?, skip_reason = ?, notes = ?
            WHERE id = ?
        """, (now_iso, current_user["id"], payload.skip_reason or "Patient chose to skip dose", payload.notes, payload.dose_log_id))
        
        event_title = f"Dose Skipped: {dose['med_name']} for {dose['senior_name']}"
        event_desc = f"Reason: {payload.skip_reason or 'No reason specified'}."
        
    # Create notification for family activity stream
    family_members = db.execute("SELECT relative_id FROM family_links WHERE senior_id = ? AND status = 'ACCEPTED'", (senior_id,)).fetchall()
    for fam in family_members:
        db.execute("""
            INSERT INTO notifications (id, user_id, senior_id, title, message, type, channel)
            VALUES (?, ?, ?, ?, ?, 'DOSE_REMINDER', 'IN_APP')
        """, (str(uuid.uuid4()), fam["relative_id"], senior_id, event_title, event_desc))
        
    db.commit()
    record_audit_event(db, current_user["id"], f"DOSE_{payload.action}", "DOSE_LOG", payload.dose_log_id, details=event_title)
    
    # Real-time WebSocket broadcast to all connected clients!
    ws_hub.broadcast_sync("DOSE_UPDATE", {
        "dose_log_id": payload.dose_log_id,
        "senior_id": senior_id,
        "senior_name": dose["senior_name"],
        "med_name": dose["med_name"],
        "dosage": dose["dosage"],
        "status": payload.action,
        "recorded_at": now_display,
        "title": event_title,
        "message": event_desc
    })
    
    return {"message": f"Dose marked as {payload.action}", "status": payload.action, "recorded_at": now_display}

@router.post("/refill")
def refill_stock(payload: StockRefillRequest, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    med = db.execute("SELECT * FROM medications WHERE id = ?", (payload.medication_id,)).fetchone()
    if not med:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found")
        
    if current_user["role"] != "SENIOR" and not verify_family_consent(db, med["senior_id"], current_user["id"], "can_manage_meds"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Consent required to modify stock")
        
    new_stock = med["total_stock"] + payload.added_quantity
    db.execute("UPDATE medications SET total_stock = ? WHERE id = ?", (new_stock, payload.medication_id))
    db.commit()
    
    record_audit_event(db, current_user["id"], "REFILL_STOCK", "MEDICATION", payload.medication_id, details=f"Added {payload.added_quantity} units. Total: {new_stock}")
    return {"message": "Stock refilled successfully", "total_stock": new_stock}

@router.get("/adherence")
def get_adherence(
    senior_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = _resolve_senior_id(current_user, senior_id, db)
    return calculate_adherence_metrics(db, target_senior_id)
