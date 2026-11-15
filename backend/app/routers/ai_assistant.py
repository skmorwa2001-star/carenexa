from fastapi import APIRouter, Depends, Query, UploadFile, File
import sqlite3
from typing import Optional

from backend.app.database import get_db
from backend.app.models.schemas import AIChatRequest, PrescriptionOCRRequest
from backend.app.security.permissions import get_current_user
from backend.app.services.ai_service import generate_ai_response
from backend.app.services.ocr_service import parse_prescription_text
from backend.app.security.audit import record_audit_event

router = APIRouter(prefix="/api/v1/ai", tags=["AI Healthcare Assistant & Prescription OCR"])

@router.post("/chat")
def chat_with_assistant(
    payload: AIChatRequest,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """
    Conversational AI Assistant with clinical safety guardrails.
    Responds in English or Hindi, uses authorized patient context,
    and explicitly refuses to alter doses or diagnose medical conditions.
    """
    senior_id = payload.senior_id or current_user["id"]
    if current_user["role"] != "SENIOR" and not payload.senior_id:
        row = db.execute("SELECT senior_id FROM family_links WHERE relative_id = ? AND status = 'ACCEPTED' LIMIT 1", (current_user["id"],)).fetchone()
        if row:
            senior_id = row["senior_id"]

    response = generate_ai_response(
        conn=db,
        senior_id=senior_id,
        user_message=payload.message,
        language=payload.language or current_user.get("preferred_language", "en")
    )
    
    record_audit_event(db, current_user["id"], "AI_CHAT_QUERY", "AI_ASSISTANT", None, details=f"Lang: {payload.language}, SafetyAlert: {response.get('safety_alert')}")
    return response

@router.post("/ocr-prescription")
def ocr_prescription(
    payload: PrescriptionOCRRequest,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """Parses doctor prescription text into structured medications and schedules."""
    parsed = parse_prescription_text(payload.extracted_text)
    record_audit_event(db, current_user["id"], "PRESCRIPTION_OCR", "OCR_SERVICE", None, details=f"Detected {len(parsed['medications_detected'])} medications")
    return parsed
