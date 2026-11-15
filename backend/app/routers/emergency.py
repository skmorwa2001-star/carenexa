from fastapi import APIRouter, Depends, HTTPException, status
import sqlite3
import uuid
import datetime

from backend.app.database import get_db, row_to_dict, rows_to_list
from backend.app.models.schemas import EmergencyTriggerRequest, EmergencyResolveRequest
from backend.app.security.permissions import get_current_user
from backend.app.services.websocket_hub import ws_hub
from backend.app.security.audit import record_audit_event
from backend.app.services.email_service import send_healthcare_email

router = APIRouter(prefix="/api/v1/emergency", tags=["Emergency SOS"])

@router.post("/trigger", status_code=status.HTTP_201_CREATED)
def trigger_emergency_sos(
    payload: EmergencyTriggerRequest,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    """
    Triggers an immediate Emergency SOS Alarm.
    Broadcasts high-priority alerts via WebSockets to all connected kin and caregivers.
    Location is shared ONLY if explicit consent was granted.
    """
    senior_id = payload.senior_id or current_user["id"]
    alert_id = str(uuid.uuid4())
    now_iso = datetime.datetime.now().isoformat()
    now_display = datetime.datetime.now().strftime("%I:%M:%S %p")
    
    # Verify location sharing consent
    lat = payload.latitude if payload.share_location else None
    lon = payload.longitude if payload.share_location else None
    
    db.execute("""
        INSERT INTO emergency_alerts (id, senior_id, status, latitude, longitude, triggered_at)
        VALUES (?, ?, 'ACTIVE', ?, ?, ?)
    """, (alert_id, senior_id, lat, lon, now_iso))
    
    # Fetch senior clinical profile for quick emergency summary
    senior = db.execute("""
        SELECT full_name, phone, blood_group, emergency_contact_name, emergency_contact_phone
        FROM users WHERE id = ?
    """, (senior_id,)).fetchone()
    
    allergies = db.execute("SELECT allergen FROM allergies WHERE senior_id = ?", (senior_id,)).fetchall()
    allergy_names = ", ".join([a["allergen"] for a in allergies]) if allergies else "None reported"
    
    senior_name = senior["full_name"] if senior else "Elderly User"
    
    # Notify authorized family members
    fam_links = db.execute("""
        SELECT fl.relative_id, u.email, u.full_name
        FROM family_links fl
        JOIN users u ON fl.relative_id = u.id
        WHERE fl.senior_id = ? AND fl.status = 'ACCEPTED' AND fl.can_receive_emergency_alerts = 1
    """, (senior_id,)).fetchall()
    
    for fam in fam_links:
        notif_id = str(uuid.uuid4())
        db.execute("""
            INSERT INTO notifications (id, user_id, senior_id, title, message, type, channel, email_recipient)
            VALUES (?, ?, ?, 'EMERGENCY SOS ALERT', ?, 'EMERGENCY_SOS', 'IN_APP', ?)
        """, (notif_id, fam["relative_id"], senior_id, f"URGENT: {senior_name} pressed the Emergency SOS button at {now_display}!", fam["email"]))
        
        # Urgent email dispatch
        email_body = f"""
        <div style="background: #fee2e2; border-left: 4px solid #dc2626; padding: 16px; margin-bottom: 16px;">
            <h2 style="color: #991b1b; margin: 0;">CRITICAL EMERGENCY SOS TRIGGERED</h2>
            <p style="font-size: 16px; color: #7f1d1d; margin: 8px 0 0 0;">
                <strong>{senior_name}</strong> pressed the Emergency SOS button at {now_display}.
            </p>
        </div>
        <p><strong>Primary Emergency Contact:</strong> {senior['emergency_contact_name']} ({senior['emergency_contact_phone']})</p>
        <p><strong>Blood Group:</strong> {senior['blood_group'] or 'O+'}</p>
        <p><strong>Known Allergies:</strong> {allergy_names}</p>
        {f'<p><strong>Reported Coordinates:</strong> Latitude {lat}, Longitude {lon}</p>' if lat else '<p><em>Location coordinates were withheld per privacy settings.</em></p>'}
        <p>Please check in immediately or call 911 / emergency services.</p>
        """
        send_healthcare_email(db, fam["email"], f"🚨 URGENT: Emergency SOS from {senior_name}", email_body, notif_id)
        
    db.commit()
    record_audit_event(db, current_user["id"], "TRIGGER_EMERGENCY_SOS", "EMERGENCY_ALERT", alert_id, details=f"SOS activated for {senior_name}")
    
    # Real-time WebSocket broadcast to ALL connected family/caregiver screens!
    ws_hub.broadcast_sync("EMERGENCY_SOS_BROADCAST", {
        "alert_id": alert_id,
        "senior_id": senior_id,
        "senior_name": senior_name,
        "phone": senior["phone"],
        "blood_group": senior["blood_group"],
        "allergies": allergy_names,
        "emergency_contact": f"{senior['emergency_contact_name']} ({senior['emergency_contact_phone']})",
        "latitude": lat,
        "longitude": lon,
        "triggered_at": now_display
    })
    
    return {
        "message": "Emergency SOS broadcasted successfully to all care circle members and contacts",
        "alert_id": alert_id,
        "senior_name": senior_name,
        "triggered_at": now_display
    }

@router.get("/active")
def get_active_emergency(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("""
        SELECT e.*, u.full_name as senior_name, u.phone as senior_phone, u.blood_group,
               u.emergency_contact_name, u.emergency_contact_phone
        FROM emergency_alerts e
        JOIN users u ON e.senior_id = u.id
        WHERE e.status = 'ACTIVE'
        ORDER BY e.triggered_at DESC
    """, ()).fetchall()
    return rows_to_list(rows)

@router.post("/resolve")
def resolve_emergency(
    payload: EmergencyResolveRequest,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    now_iso = datetime.datetime.now().isoformat()
    now_display = datetime.datetime.now().strftime("%I:%M %p")
    
    db.execute("""
        UPDATE emergency_alerts
        SET status = 'RESOLVED', resolved_at = ?, resolved_by_id = ?, resolution_notes = ?
        WHERE id = ?
    """, (now_iso, current_user["id"], payload.resolution_notes, payload.alert_id))
    db.commit()
    
    record_audit_event(db, current_user["id"], "RESOLVE_EMERGENCY_SOS", "EMERGENCY_ALERT", payload.alert_id, details=payload.resolution_notes)
    
    ws_hub.broadcast_sync("EMERGENCY_RESOLVED", {
        "alert_id": payload.alert_id,
        "resolved_by": current_user["full_name"],
        "resolution_notes": payload.resolution_notes,
        "resolved_at": now_display
    })
    
    return {"message": "Emergency alert marked as resolved", "resolved_at": now_display}
