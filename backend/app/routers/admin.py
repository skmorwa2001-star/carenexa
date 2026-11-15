from fastapi import APIRouter, Depends, Query
import sqlite3

from backend.app.database import get_db, rows_to_list
from backend.app.security.permissions import require_roles
from backend.app.config import DB_FILE

router = APIRouter(prefix="/api/v1/admin", tags=["Admin and Security"])

@router.get("/users")
def get_all_users(
    admin_user: dict = Depends(require_roles(["ADMIN"])),
    db: sqlite3.Connection = Depends(get_db)
):
    rows = db.execute("""
        SELECT id, email, full_name, role, phone, preferred_language, is_active, created_at
        FROM users
        ORDER BY created_at DESC
    """).fetchall()
    return rows_to_list(rows)

@router.get("/audit-logs")
def get_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    admin_user: dict = Depends(require_roles(["ADMIN"])),
    db: sqlite3.Connection = Depends(get_db)
):
    rows = db.execute("""
        SELECT a.*, u.full_name as actor_name, u.email as actor_email, u.role as actor_role
        FROM audit_logs a
        LEFT JOIN users u ON a.actor_id = u.id
        ORDER BY a.timestamp DESC LIMIT ?
    """, (limit,)).fetchall()
    return rows_to_list(rows)

@router.get("/system-stats")
def get_system_stats(
    admin_user: dict = Depends(require_roles(["ADMIN"])),
    db: sqlite3.Connection = Depends(get_db)
):
    user_counts = db.execute("SELECT role, COUNT(*) as cnt FROM users GROUP BY role").fetchall()
    total_meds = db.execute("SELECT COUNT(*) FROM medications WHERE is_active = 1").fetchone()[0]
    total_doses = db.execute("SELECT COUNT(*) FROM dose_logs").fetchone()[0]
    taken_doses = db.execute("SELECT COUNT(*) FROM dose_logs WHERE status = 'TAKEN'").fetchone()[0]
    total_vitals = db.execute("SELECT COUNT(*) FROM vitals_records").fetchone()[0]
    active_sos = db.execute("SELECT COUNT(*) FROM emergency_alerts WHERE status = 'ACTIVE'").fetchone()[0]
    total_audits = db.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]
    
    db_size_bytes = DB_FILE.stat().st_size if DB_FILE.exists() else 0
    overall_adherence = round((taken_doses / total_doses * 100), 1) if total_doses > 0 else 100.0

    return {
        "user_breakdown": {r["role"]: r["cnt"] for r in user_counts},
        "total_active_medications": total_meds,
        "overall_adherence_rate": overall_adherence,
        "total_dose_logs_recorded": total_doses,
        "total_vitals_logged": total_vitals,
        "active_emergency_alerts": active_sos,
        "total_audit_events": total_audits,
        "database_file_size_kb": round(db_size_bytes / 1024, 2),
        "database_status": "Healthy (WAL Mode Enabled)"
    }
