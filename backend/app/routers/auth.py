from fastapi import APIRouter, Depends, HTTPException, status
import os
import sqlite3
import uuid

from backend.app.database import get_db, row_to_dict, rows_to_list
from backend.app.models.schemas import UserLogin, UserRegister, DemoSwitchRequest, UserProfileUpdate
from backend.app.security.auth_handler import verify_password, hash_password, create_access_token
from backend.app.security.permissions import get_current_user
from backend.app.security.audit import record_audit_event

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & User Management"])

@router.post("/login")
def login(payload: UserLogin, db: sqlite3.Connection = Depends(get_db)):
    row = db.execute("SELECT * FROM users WHERE email = ? AND is_active = 1", (payload.email,)).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    user = row_to_dict(row)
    token = create_access_token({"sub": user["id"], "role": user["role"], "email": user["email"]})
    del user["password_hash"]
    
    record_audit_event(db, user["id"], "LOGIN", "USER", user["id"], details="User logged in via email")
    return {"access_token": token, "token_type": "bearer", "user": user}

@router.post("/register")
def register(payload: UserRegister, db: sqlite3.Connection = Depends(get_db)):
    existing = db.execute("SELECT id FROM users WHERE email = ?", (payload.email,)).fetchone()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already registered")
    
    user_id = str(uuid.uuid4())
    pw_hash = hash_password(payload.password)
    
    db.execute("""
        INSERT INTO users (id, email, password_hash, full_name, role, phone, preferred_language, emergency_contact_name, emergency_contact_phone)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, payload.email, pw_hash, payload.full_name, payload.role, payload.phone, payload.preferred_language, payload.emergency_contact_name, payload.emergency_contact_phone))
    db.commit()
    
    token = create_access_token({"sub": user_id, "role": payload.role, "email": payload.email})
    record_audit_event(db, user_id, "REGISTER", "USER", user_id, details=f"Registered with role {payload.role}")
    
    row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    user = row_to_dict(row)
    del user["password_hash"]
    return {"access_token": token, "token_type": "bearer", "user": user}

@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

@router.get("/demo-users")
def get_demo_users(db: sqlite3.Connection = Depends(get_db)):
    """Returns the pre-configured demo profiles for 1-click role testing."""
    if os.getenv("CARENEXA_ENV", "development").lower() == "production":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo accounts are unavailable.")
    rows = db.execute("""
        SELECT id, email, full_name, role, avatar_url, preferred_language, emergency_contact_name, blood_group
        FROM users
        ORDER BY CASE role
            WHEN 'SENIOR' THEN 1
            WHEN 'FAMILY' THEN 2
            WHEN 'CAREGIVER' THEN 3
            WHEN 'DOCTOR' THEN 4
            WHEN 'ADMIN' THEN 5
        END
    """).fetchall()
    return rows_to_list(rows)

@router.post("/demo-switch")
def demo_switch(payload: DemoSwitchRequest, db: sqlite3.Connection = Depends(get_db)):
    """Generates an instant token for switching between Senior, Family, Caregiver, Doctor, Admin."""
    if os.getenv("CARENEXA_ENV", "development").lower() == "production":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo accounts are unavailable.")
    row = db.execute("SELECT * FROM users WHERE id = ? AND is_active = 1", (payload.user_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo user not found")
    
    user = row_to_dict(row)
    token = create_access_token({"sub": user["id"], "role": user["role"], "email": user["email"]})
    del user["password_hash"]
    
    record_audit_event(db, user["id"], "DEMO_SWITCH", "USER", user["id"], details=f"Switched role to {user['role']}")
    return {"access_token": token, "token_type": "bearer", "user": user}

@router.put("/profile")
def update_profile(payload: UserProfileUpdate, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    updates = []
    params = []
    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            updates.append(f"{field} = ?")
            params.append(val)
    if updates:
        params.append(current_user["id"])
        db.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", params)
        db.commit()
    
    row = db.execute("SELECT * FROM users WHERE id = ?", (current_user["id"],)).fetchone()
    user = row_to_dict(row)
    del user["password_hash"]
    return user
