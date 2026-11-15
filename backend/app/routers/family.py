from fastapi import APIRouter, Depends, HTTPException, status
import sqlite3
import uuid
import datetime

from backend.app.database import get_db, row_to_dict, rows_to_list
from backend.app.models.schemas import FamilyInviteCreate, FamilyAcceptInvite, FamilyConsentUpdate
from backend.app.security.permissions import get_current_user
from backend.app.security.audit import record_audit_event
from backend.app.services.email_service import send_healthcare_email

router = APIRouter(prefix="/api/v1/family", tags=["FamilyLink - Consent & Relationships"])

@router.get("/links")
def list_family_links(current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """Returns all family links for the current user (either as senior or relative)."""
    user_id = current_user["id"]
    if current_user["role"] == "SENIOR":
        rows = db.execute("""
            SELECT fl.*, u.full_name as relative_name, u.email as relative_email, u.phone as relative_phone, u.role as relative_role
            FROM family_links fl
            JOIN users u ON fl.relative_id = u.id
            WHERE fl.senior_id = ?
            ORDER BY fl.accepted_at DESC
        """, (user_id,)).fetchall()
    else:
        rows = db.execute("""
            SELECT fl.*, u.full_name as senior_name, u.email as senior_email, u.phone as senior_phone, u.blood_group, u.emergency_contact_name
            FROM family_links fl
            JOIN users u ON fl.senior_id = u.id
            WHERE fl.relative_id = ?
            ORDER BY fl.accepted_at DESC
        """, (user_id,)).fetchall()
        
    return rows_to_list(rows)

@router.post("/invite")
def invite_family_member(
    payload: FamilyInviteCreate,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    if current_user["role"] != "SENIOR":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only seniors can send family care invitations")
        
    senior_id = current_user["id"]
    relative = db.execute("SELECT id, email, full_name FROM users WHERE email = ?", (payload.relative_email,)).fetchone()
    if not relative:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with email {payload.relative_email} is not registered on CareNexa. They must register first."
        )
        
    if relative["id"] == senior_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot invite yourself")

    link_id = str(uuid.uuid4())
    invite_code = f"CARE-{uuid.uuid4().hex[:6].upper()}"
    now_iso = datetime.datetime.now().isoformat()
    
    # Check if link exists
    existing = db.execute("SELECT id, status FROM family_links WHERE senior_id = ? AND relative_id = ?", (senior_id, relative["id"])).fetchone()
    if existing:
        db.execute("""
            UPDATE family_links
            SET status = 'PENDING', invite_code = ?, invited_at = ?,
                can_view_vitals = ?, can_manage_meds = ?, can_receive_emergency_alerts = ?, location_sharing_consent = ?
            WHERE id = ?
        """, (invite_code, now_iso, int(payload.can_view_vitals), int(payload.can_manage_meds), int(payload.can_receive_emergency_alerts), int(payload.location_sharing_consent), existing["id"]))
        link_id = existing["id"]
    else:
        db.execute("""
            INSERT INTO family_links (id, senior_id, relative_id, relationship_type, status, can_view_vitals, can_manage_meds, can_receive_emergency_alerts, location_sharing_consent, invite_code, invited_at)
            VALUES (?, ?, ?, ?, 'PENDING', ?, ?, ?, ?, ?, ?)
        """, (link_id, senior_id, relative["id"], payload.relationship_type, int(payload.can_view_vitals), int(payload.can_manage_meds), int(payload.can_receive_emergency_alerts), int(payload.location_sharing_consent), invite_code, now_iso))
        
    # Send email notification with invite code
    invite_body = f"""
    <p>Dear {relative['full_name']},</p>
    <p><strong>{current_user['full_name']}</strong> has invited you to join their Care Circle on CareNexa as their <strong>{payload.relationship_type}</strong>.</p>
    <p>Your unique connection code is: <strong style="font-size: 18px; color: #1e40af;">{invite_code}</strong></p>
    <p>Log in to your CareNexa portal and enter this code in the <em>FamilyLink</em> section to activate real-time healthcare updates and emergency alerts.</p>
    """
    send_healthcare_email(db, relative["email"], f"CareNexa Invitation from {current_user['full_name']}", invite_body)
    
    # In-app notification
    db.execute("""
        INSERT INTO notifications (id, user_id, senior_id, title, message, type, channel)
        VALUES (?, ?, ?, 'Care Circle Invitation', ?, 'GENERAL', 'IN_APP')
    """, (str(uuid.uuid4()), relative["id"], senior_id, f"{current_user['full_name']} invited you to join their Care Circle. Code: {invite_code}"))
    
    db.commit()
    record_audit_event(db, senior_id, "INVITE_FAMILY", "FAMILY_LINK", link_id, details=f"Invited {relative['email']} as {payload.relationship_type}")
    
    return {"message": "Invitation sent successfully", "invite_code": invite_code, "link_id": link_id}

@router.post("/accept")
def accept_family_invite(payload: FamilyAcceptInvite, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """Accepts an invitation code, establishing a secure consent relationship."""
    row = db.execute("SELECT * FROM family_links WHERE invite_code = ?", (payload.invite_code.strip(),)).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid invitation code")
        
    if row["relative_id"] != current_user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This invitation code was issued for another account")
        
    now_iso = datetime.datetime.now().isoformat()
    db.execute("""
        UPDATE family_links
        SET status = 'ACCEPTED', accepted_at = ?
        WHERE id = ?
    """, (now_iso, row["id"]))
    
    senior = db.execute("SELECT full_name FROM users WHERE id = ?", (row["senior_id"],)).fetchone()
    senior_name = senior["full_name"] if senior else "Elderly User"
    
    # Notify senior
    db.execute("""
        INSERT INTO notifications (id, user_id, senior_id, title, message, type, channel)
        VALUES (?, ?, ?, 'Care Circle Invitation Accepted', ?, 'GENERAL', 'IN_APP')
    """, (str(uuid.uuid4()), row["senior_id"], row["senior_id"], f"{current_user['full_name']} has accepted your care connection request."))
    
    db.commit()
    record_audit_event(db, current_user["id"], "ACCEPT_INVITE", "FAMILY_LINK", row["id"], details=f"Accepted link to senior {senior_name}")
    
    return {"message": f"Successfully linked with {senior_name}", "senior_id": row["senior_id"]}

@router.put("/consent")
def update_consent_permissions(
    payload: FamilyConsentUpdate,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    link = db.execute("SELECT * FROM family_links WHERE id = ?", (payload.link_id,)).fetchone()
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Family link not found")
        
    # Only senior or admin can change consent permissions
    if current_user["role"] != "ADMIN" and current_user["id"] != link["senior_id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the elderly individual can modify data sharing consent")
        
    updates = []
    params = []
    
    if payload.can_view_vitals is not None:
        updates.append("can_view_vitals = ?")
        params.append(int(payload.can_view_vitals))
    if payload.can_manage_meds is not None:
        updates.append("can_manage_meds = ?")
        params.append(int(payload.can_manage_meds))
    if payload.can_receive_emergency_alerts is not None:
        updates.append("can_receive_emergency_alerts = ?")
        params.append(int(payload.can_receive_emergency_alerts))
    if payload.location_sharing_consent is not None:
        updates.append("location_sharing_consent = ?")
        params.append(int(payload.location_sharing_consent))
    if payload.status is not None:
        updates.append("status = ?")
        params.append(payload.status)
        
    if updates:
        params.append(payload.link_id)
        db.execute(f"UPDATE family_links SET {', '.join(updates)} WHERE id = ?", params)
        db.commit()
        
    record_audit_event(db, current_user["id"], "UPDATE_CONSENT", "FAMILY_LINK", payload.link_id, details="Modified permissions")
    return {"message": "Permissions updated successfully"}
