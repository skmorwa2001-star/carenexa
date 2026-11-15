from fastapi import Depends, HTTPException, status, Header
from typing import Optional, List, Dict, Any
import sqlite3

from backend.app.database import get_db, row_to_dict
from backend.app.security.auth_handler import decode_access_token

def get_current_user(
    authorization: Optional[str] = Header(None),
    db: sqlite3.Connection = Depends(get_db)
) -> Dict[str, Any]:
    """Authenticates the incoming request using the Bearer JWT token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = authorization.split(" ")[1]
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired or token is invalid",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = payload["sub"]
    row = db.execute("SELECT * FROM users WHERE id = ? AND is_active = 1", (user_id,)).fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or disabled"
        )
    
    user = row_to_dict(row)
    del user["password_hash"] # Never expose password hash
    return user

def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: sqlite3.Connection = Depends(get_db)
) -> Optional[Dict[str, Any]]:
    """Optional authentication for endpoints with public or demo fallbacks."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    try:
        return get_current_user(authorization=authorization, db=db)
    except Exception:
        return None

def require_roles(allowed_roles: List[str]):
    """Role-Based Access Control (RBAC) dependency factory."""
    def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        if current_user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Requires one of roles: {', '.join(allowed_roles)}"
            )
        return current_user
    return role_checker

def verify_family_consent(
    conn: sqlite3.Connection,
    senior_id: str,
    relative_id: str,
    permission_field: Optional[str] = None
) -> bool:
    """
    Verifies that a two-way family link is ACCEPTED and that specific consent
    (e.g., can_view_vitals, can_manage_meds) has been granted by the senior.
    """
    # If the user is accessing their own records, access is always granted
    if senior_id == relative_id:
        return True
    
    row = conn.execute("""
        SELECT status, can_view_vitals, can_manage_meds, can_receive_emergency_alerts, location_sharing_consent
        FROM family_links
        WHERE senior_id = ? AND relative_id = ?
    """, (senior_id, relative_id)).fetchone()
    
    if not row or row["status"] != "ACCEPTED":
        return False
        
    if permission_field:
        return bool(row[permission_field])
        
    return True
