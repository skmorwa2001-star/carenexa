import uuid
import sqlite3
import json
from typing import Optional, Any

def record_audit_event(
    conn: sqlite3.Connection,
    actor_id: Optional[str],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[Any] = None
):
    """Writes an immutable, append-only security audit log record."""
    try:
        details_str = json.dumps(details) if isinstance(details, (dict, list)) else str(details) if details else None
        conn.execute("""
            INSERT INTO audit_logs (id, actor_id, action, resource_type, resource_id, ip_address, user_agent, details)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (str(uuid.uuid4()), actor_id, action, resource_type, resource_id, ip_address, user_agent, details_str))
        conn.commit()
    except Exception as e:
        print(f"[CareNexa Audit Error] Failed to write audit event: {e}")
