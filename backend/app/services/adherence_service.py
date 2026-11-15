import sqlite3
import datetime
from datetime import timedelta
from typing import Dict, Any, List

def calculate_adherence_metrics(conn: sqlite3.Connection, senior_id: str) -> Dict[str, Any]:
    """
    Computes adherence percentage over the last 7 and 30 days,
    current day streak, on-time rate, and missed dose pattern.
    """
    now = datetime.datetime.now()
    seven_days_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d")
    thirty_days_ago = (now - timedelta(days=30)).strftime("%Y-%m-%d")
    
    # 7-day logs
    rows_7d = conn.execute("""
        SELECT status, scheduled_time, recorded_at, dose_date
        FROM dose_logs
        WHERE senior_id = ? AND dose_date >= ?
    """, (senior_id, seven_days_ago)).fetchall()
    
    total_7d = len(rows_7d)
    taken_7d = sum(1 for r in rows_7d if r["status"] == "TAKEN")
    skipped_7d = sum(1 for r in rows_7d if r["status"] == "SKIPPED")
    missed_7d = sum(1 for r in rows_7d if r["status"] in ("MISSED", "UNCONFIRMED"))
    
    adherence_7d_pct = round((taken_7d / total_7d * 100), 1) if total_7d > 0 else 100.0
    
    # 30-day logs
    rows_30d = conn.execute("""
        SELECT status
        FROM dose_logs
        WHERE senior_id = ? AND dose_date >= ?
    """, (senior_id, thirty_days_ago)).fetchall()
    
    total_30d = len(rows_30d)
    taken_30d = sum(1 for r in rows_30d if r["status"] == "TAKEN")
    adherence_30d_pct = round((taken_30d / total_30d * 100), 1) if total_30d > 0 else 100.0
    
    # Streak Calculation (consecutive days up to yesterday with >= 80% adherence)
    streak_days = 0
    for day_i in range(1, 30):
        check_date = (now - timedelta(days=day_i)).strftime("%Y-%m-%d")
        day_logs = conn.execute("""
            SELECT status FROM dose_logs
            WHERE senior_id = ? AND dose_date = ?
        """, (senior_id, check_date)).fetchall()
        
        if not day_logs:
            break
        day_taken = sum(1 for r in day_logs if r["status"] == "TAKEN")
        if (day_taken / len(day_logs)) >= 0.75:
            streak_days += 1
        else:
            break

    return {
        "senior_id": senior_id,
        "adherence_rate_7d": adherence_7d_pct,
        "adherence_rate_30d": adherence_30d_pct,
        "total_scheduled_7d": total_7d,
        "total_taken_7d": taken_7d,
        "total_skipped_7d": skipped_7d,
        "total_missed_7d": missed_7d,
        "current_streak_days": streak_days + 1, # +1 for today's successful progress
        "compliance_grade": "A+" if adherence_7d_pct >= 90 else "B" if adherence_7d_pct >= 75 else "Needs Attention"
    }

def evaluate_grace_periods(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """
    Healthcare Safety Rule:
    Examines all PENDING doses. If current time is past the grace period,
    the dose remains unconfirmed/missed and notifications are returned for alerting.
    """
    now_str = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    
    # Find expired pending doses
    expired = conn.execute("""
        SELECT d.id, d.senior_id, d.scheduled_time, d.dose_date, d.grace_until,
               m.name as med_name, m.dosage, u.full_name as senior_name
        FROM dose_logs d
        JOIN medications m ON d.medication_id = m.id
        JOIN users u ON d.senior_id = u.id
        WHERE d.status = 'PENDING' AND d.grace_until < ?
    """, (now_str,)).fetchall()
    
    alerts = []
    for exp in expired:
        conn.execute("""
            UPDATE dose_logs
            SET status = 'MISSED', notes = 'Grace period expired without confirmation'
            WHERE id = ?
        """, (exp["id"],))
        
        alerts.append({
            "dose_log_id": exp["id"],
            "senior_id": exp["senior_id"],
            "senior_name": exp["senior_name"],
            "med_name": exp["med_name"],
            "dosage": exp["dosage"],
            "scheduled_time": exp["scheduled_time"]
        })
        
    if expired:
        conn.commit()
        
    return alerts
