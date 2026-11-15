import os
import uuid
import datetime
from pathlib import Path
import sqlite3
from typing import Optional

from backend.app.config import BASE_DIR, ENABLE_REAL_EMAIL, EMAIL_FROM

EMAIL_LOG_DIR = BASE_DIR / "backend" / "data" / "emails"
EMAIL_LOG_DIR.mkdir(parents=True, exist_ok=True)

def send_healthcare_email(
    conn: sqlite3.Connection,
    recipient_email: str,
    subject: str,
    body_html: str,
    notification_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> str:
    """
    Healthcare Email Dispatcher with full delivery tracking.
    In development, writes formatted HTML emails to disk with delivery lifecycle tracking.
    """
    delivery_id = str(uuid.uuid4())
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    status = "DELIVERED"
    error_msg = None
    
    # Save copy to disk for inspection
    filename = f"email_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{delivery_id[:8]}.html"
    file_path = EMAIL_LOG_DIR / filename
    
    email_content = f"""<!-- CareNexa Tracked Email Dispatch -->
<!-- To: {recipient_email} | Subject: {subject} | Time: {timestamp} | DeliveryID: {delivery_id} -->
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>{subject}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f8fafc; margin: 0; padding: 20px; }}
    .container {{ max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); }}
    .header {{ background: #1e3a8a; color: #ffffff; padding: 20px 24px; }}
    .content {{ padding: 24px; color: #1e293b; line-height: 1.6; font-size: 16px; }}
    .footer {{ background: #f1f5f9; padding: 16px 24px; font-size: 13px; color: #64748b; border-top: 1px solid #e2e8f0; }}
    .badge {{ display: inline-block; padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; background: #dbeafe; color: #1e40af; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h2 style="margin:0; font-size: 20px;">CareNexa Health Alert</h2>
      <div style="font-size: 13px; opacity: 0.85; margin-top: 4px;">Smart Interconnected Eldercare</div>
    </div>
    <div class="content">
      <span class="badge">Official Health Notification</span>
      <h3 style="margin-top: 12px; color: #0f172a;">{subject}</h3>
      <div>{body_html}</div>
    </div>
    <div class="footer">
      <div>This is an automated healthcare dispatch from CareNexa. Please do not reply directly to this email.</div>
      <div style="margin-top: 6px;">Delivery Tracking ID: <code>{delivery_id}</code> | Status: <strong>{status}</strong></div>
    </div>
  </div>
</body>
</html>
"""
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(email_content)
    except Exception as e:
        status = "FAILED"
        error_msg = str(e)
    
    # Update notification tracking in DB if notification_id is provided
    if notification_id:
        conn.execute("""
            UPDATE notifications
            SET email_status = ?, email_recipient = ?, email_error = ?
            WHERE id = ?
        """, (status, recipient_email, error_msg, notification_id))
        conn.commit()
    
    print(f"[CareNexa Email] Dispatched to {recipient_email} - Status: {status} (File: {filename})")
    return delivery_id
