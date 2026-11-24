import os
import sqlite3
from typing import Generator, List, Dict, Any, Optional
from contextlib import contextmanager
from pathlib import Path

from backend.app.config import DB_FILE, BASE_DIR
from backend.data.seed_data import seed_database

MIGRATIONS_DIR = BASE_DIR / "backend" / "migrations"

def get_connection() -> sqlite3.Connection:
    """Creates a new SQLite connection with dict-like Row factory and WAL mode."""
    conn = sqlite3.connect(str(DB_FILE), check_same_thread=False, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

@contextmanager
def get_db_context() -> Generator[sqlite3.Connection, None, None]:
    """Context manager for database transactions."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_db() -> Generator[sqlite3.Connection, None, None]:
    """FastAPI Dependency for database access in route handlers."""
    with get_db_context() as conn:
        yield conn

def row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    """Converts a sqlite3.Row to a standard python dictionary."""
    if row is None:
        return None
    return dict(row)

def rows_to_list(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    """Converts a list of sqlite3.Row to a list of standard dictionaries."""
    return [dict(r) for r in rows]

def init_database():
    """Initializes schema and seeds demo data on application startup."""
    print(f"[CareNexa] Initializing database at: {DB_FILE}")
    with get_db_context() as conn:
        schema_file = MIGRATIONS_DIR / "001_initial_schema.sql"
        if schema_file.exists():
            with open(schema_file, "r", encoding="utf-8") as f:
                schema_sql = f.read()
            conn.executescript(schema_sql)
            conn.commit()
            print("[CareNexa] Schema migration 001_initial_schema executed.")
        
        if os.getenv("CARENEXA_ENV", "development").lower() != "production":
            seed_database(conn)
