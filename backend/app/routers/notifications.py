from fastapi import APIRouter, Depends, HTTPException, status
import sqlite3

from backend.app.database import get_db, rows_to_list
from backend.app.security.permissions import get_current_user

router = APIRouter(prefix="/api/v1/notifications", tags=["Notification Center"])

@router.get("")
def list_notifications(current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("""
        SELECT n.*, u.full_name as senior_name
        FROM notifications n
        LEFT JOIN users u ON n.senior_id = u.id
        WHERE n.user_id = ?
        ORDER BY n.created_at DESC LIMIT 50
    """, (current_user["id"],)).fetchall()
    return rows_to_list(rows)

@router.post("/{notification_id}/read")
def mark_read(notification_id: str, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    db.execute("UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?", (notification_id, current_user["id"]))
    db.commit()
    return {"message": "Notification marked as read"}

@router.post("/clear-all")
def mark_all_read(current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (current_user["id"],))
    db.commit()
    return {"message": "All notifications marked as read"}
