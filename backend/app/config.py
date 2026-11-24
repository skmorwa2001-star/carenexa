import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"
DATA_DIR = BACKEND_DIR / "data"

# App Configuration
APP_NAME = os.getenv("APP_NAME", "CareNexa")
ENVIRONMENT = os.getenv("CARENEXA_ENV", os.getenv("ENVIRONMENT", "development")).lower()
PORT = int(os.getenv("PORT", "8000"))
HOST = os.getenv("HOST", "0.0.0.0")
DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1")

# Security
SECRET_KEY = os.getenv("CARENEXA_SECRET", os.getenv("SECRET_KEY", ""))
if ENVIRONMENT == "production" and len(SECRET_KEY) < 32:
    raise RuntimeError("CARENEXA_SECRET must contain at least 32 characters in production.")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

# Database
DB_FILE = Path(os.getenv("CARENEXA_DB", str(DATA_DIR / "carenexa.db")))
DB_FILE.parent.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR = Path(os.getenv("CARENEXA_UPLOAD_DIR", str(DB_FILE.parent / "uploads")))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_FILE}")

# Safety & Healthcare Rules
MEDICATION_GRACE_PERIOD_MINUTES = int(os.getenv("MEDICATION_GRACE_PERIOD_MINUTES", "45"))
EMERGENCY_COUNTDOWN_SECONDS = int(os.getenv("EMERGENCY_COUNTDOWN_SECONDS", "3"))

# Email Simulation
ENABLE_REAL_EMAIL = os.getenv("ENABLE_REAL_EMAIL", "False").lower() in ("true", "1")
SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
SMTP_USER = os.getenv("SMTP_USER", "alerts@carenexa.health")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "CareNexa Health Alerts <alerts@carenexa.health>")
