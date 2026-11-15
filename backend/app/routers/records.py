from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
import sqlite3
import uuid
import datetime
from pathlib import Path
from typing import Optional

from backend.app.database import get_db, row_to_dict, rows_to_list
from backend.app.models.schemas import VitalsCreate
from backend.app.security.permissions import get_current_user, verify_family_consent
from backend.app.services.websocket_hub import ws_hub
from backend.app.security.audit import record_audit_event
from backend.app.config import UPLOAD_DIR

router = APIRouter(prefix="/api/v1/records", tags=["Care360 - Healthcare Records"])

def _resolve_senior_id(current_user: dict, requested_senior_id: Optional[str], db: sqlite3.Connection, required_perm: str = "can_view_vitals") -> str:
    if current_user["role"] == "SENIOR":
        return current_user["id"]
    if not requested_senior_id:
        row = db.execute("SELECT senior_id FROM family_links WHERE relative_id = ? AND status = 'ACCEPTED' LIMIT 1", (current_user["id"],)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No accepted elderly profile linked to your account")
        return row["senior_id"]
    if not verify_family_consent(db, requested_senior_id, current_user["id"], required_perm):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Consent required to access healthcare records")
    return requested_senior_id

@router.get("/vitals")
def get_vitals(
    senior_id: Optional[str] = Query(None),
    limit: int = Query(30, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = _resolve_senior_id(current_user, senior_id, db, "can_view_vitals")
    rows = db.execute("""
        SELECT v.*, u.full_name as recorded_by_name
        FROM vitals_records v
        LEFT JOIN users u ON v.recorded_by_id = u.id
        WHERE v.senior_id = ?
        ORDER BY v.recorded_at DESC LIMIT ?
    """, (target_senior_id, limit)).fetchall()
    return rows_to_list(rows)

@router.post("/vitals", status_code=status.HTTP_201_CREATED)
def log_vitals(
    payload: VitalsCreate,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = _resolve_senior_id(current_user, payload.senior_id, db, "can_view_vitals")
    
    # Clinical Safety Evaluation: Automated Threshold Checking
    is_abnormal = 0
    abnormal_reasons = []
    
    if payload.systolic is not None and payload.diastolic is not None:
        if payload.systolic >= 140 or payload.diastolic >= 90:
            is_abnormal = 1
            abnormal_reasons.append(f"High Blood Pressure ({int(payload.systolic)}/{int(payload.diastolic)} mmHg)")
        elif payload.systolic < 90 or payload.diastolic < 60:
            is_abnormal = 1
            abnormal_reasons.append(f"Low Blood Pressure ({int(payload.systolic)}/{int(payload.diastolic)} mmHg)")

    if payload.blood_sugar is not None:
        if payload.blood_sugar > 180:
            is_abnormal = 1
            abnormal_reasons.append(f"Elevated Blood Sugar ({int(payload.blood_sugar)} mg/dL)")
        elif payload.blood_sugar < 70:
            is_abnormal = 1
            abnormal_reasons.append(f"Low Blood Sugar - Hypoglycemia warning ({int(payload.blood_sugar)} mg/dL)")

    if payload.spo2 is not None and payload.spo2 < 95.0:
        is_abnormal = 1
        abnormal_reasons.append(f"Low Oxygen Saturation ({payload.spo2}%)")
        
    reason_str = ", ".join(abnormal_reasons) if abnormal_reasons else None
    vitals_id = str(uuid.uuid4())
    now_iso = datetime.datetime.now().isoformat()
    now_display = datetime.datetime.now().strftime("%I:%M %p")
    
    db.execute("""
        INSERT INTO vitals_records (id, senior_id, systolic, diastolic, blood_sugar, sugar_context, heart_rate, spo2, temperature, weight, is_abnormal, abnormal_reason, recorded_by_id, recorded_at, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        vitals_id, target_senior_id, payload.systolic, payload.diastolic,
        payload.blood_sugar, payload.sugar_context, payload.heart_rate,
        payload.spo2, payload.temperature, payload.weight,
        is_abnormal, reason_str, current_user["id"], now_iso, payload.notes
    ))
    
    senior = db.execute("SELECT full_name FROM users WHERE id = ?", (target_senior_id,)).fetchone()
    senior_name = senior["full_name"] if senior else "Senior"
    
    # If abnormal reading detected, trigger family notification!
    if is_abnormal:
        fam_links = db.execute("SELECT relative_id FROM family_links WHERE senior_id = ? AND status = 'ACCEPTED' AND can_view_vitals = 1", (target_senior_id,)).fetchall()
        for fl in fam_links:
            db.execute("""
                INSERT INTO notifications (id, user_id, senior_id, title, message, type, channel)
                VALUES (?, ?, ?, 'Vitals Warning: Abnormal Reading', ?, 'VITALS_WARNING', 'IN_APP')
            """, (str(uuid.uuid4()), fl["relative_id"], target_senior_id, f"Alert for {senior_name}: {reason_str}"))

    db.commit()
    record_audit_event(db, current_user["id"], "LOG_VITALS", "VITALS_RECORD", vitals_id, details=f"Vitals recorded (Abnormal: {bool(is_abnormal)})")

    # Real-time WebSocket broadcast
    ws_hub.broadcast_sync("VITALS_UPDATE", {
        "senior_id": target_senior_id,
        "senior_name": senior_name,
        "systolic": payload.systolic,
        "diastolic": payload.diastolic,
        "blood_sugar": payload.blood_sugar,
        "heart_rate": payload.heart_rate,
        "spo2": payload.spo2,
        "is_abnormal": bool(is_abnormal),
        "abnormal_reason": reason_str,
        "recorded_at": now_display
    })

    return {
        "message": "Vitals recorded successfully",
        "is_abnormal": bool(is_abnormal),
        "abnormal_reason": reason_str,
        "vitals_id": vitals_id
    }

@router.get("/profile-medical")
def get_medical_profile(
    senior_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = _resolve_senior_id(current_user, senior_id, db, "can_view_vitals")
    
    user_row = db.execute("""
        SELECT id, full_name, date_of_birth, blood_group, emergency_contact_name, emergency_contact_phone
        FROM users WHERE id = ?
    """, (target_senior_id,)).fetchone()
    
    conditions = rows_to_list(db.execute("SELECT * FROM medical_conditions WHERE senior_id = ?", (target_senior_id,)).fetchall())
    allergies = rows_to_list(db.execute("SELECT * FROM allergies WHERE senior_id = ?", (target_senior_id,)).fetchall())
    
    return {
        "patient": row_to_dict(user_row),
        "conditions": conditions,
        "allergies": allergies
    }

@router.get("/documents")
def get_documents(
    senior_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = _resolve_senior_id(current_user, senior_id, db, "can_view_vitals")
    rows = db.execute("""
        SELECT d.*, u.full_name as uploaded_by_name
        FROM healthcare_documents d
        LEFT JOIN users u ON d.uploaded_by_id = u.id
        WHERE d.senior_id = ?
        ORDER BY d.created_at DESC
    """, (target_senior_id,)).fetchall()
    return rows_to_list(rows)

@router.post("/documents")
async def upload_document(
    title: str = Form(...),
    doc_type: str = Form("PRESCRIPTION"),
    senior_id: Optional[str] = Form(None),
    doctor_name: Optional[str] = Form(None),
    extracted_text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    target_senior_id = _resolve_senior_id(current_user, senior_id, db, "can_view_vitals")
    doc_id = str(uuid.uuid4())
    
    file_path = "uploads/sample_doc.pdf"
    file_size = 102400
    mime_type = "application/pdf"
    
    if file:
        safe_name = f"{doc_id[:8]}_{file.filename}"
        dest = UPLOAD_DIR / safe_name
        content = await file.read()
        with open(dest, "wb") as f:
            f.write(content)
        file_path = f"uploads/{safe_name}"
        file_size = len(content)
        mime_type = file.content_type or "application/octet-stream"

    db.execute("""
        INSERT INTO healthcare_documents (id, senior_id, title, doc_type, file_path, file_size, mime_type, ocr_extracted_text, doctor_name, uploaded_by_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (doc_id, target_senior_id, title, doc_type, file_path, file_size, mime_type, extracted_text, doctor_name, current_user["id"]))
    db.commit()
    
    record_audit_event(db, current_user["id"], "UPLOAD_DOCUMENT", "HEALTHCARE_DOCUMENT", doc_id, details=f"Uploaded {title}")
    return {"message": "Document archived securely in Care360 Health Vault", "id": doc_id}
