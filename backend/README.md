# CareNexa Backend

The backend is a FastAPI service that provides the CareNexa API, WebSocket events, SQLite persistence, and serves the frontend. API routes use the `/api/v1` prefix.

## Requirements

- Python 3.12 or newer
- Dependencies from [`requirements.txt`](requirements.txt)

Create and activate a virtual environment from the repository root, then install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

For macOS/Linux, activate with `source .venv/bin/activate` instead.

## Run locally

Start the app from the repository root so Python can import the `backend` package:

```powershell
$env:CARENEXA_SECRET = (python -c "import secrets; print(secrets.token_urlsafe(48))")
$env:CARENEXA_ENV = "development"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

PowerShell environment variables are scoped to that terminal. Use a new terminal to run the server with a newly generated secret if needed.

- Web app: http://127.0.0.1:8000
- API health: http://127.0.0.1:8000/api/v1/health
- Interactive API docs: http://127.0.0.1:8000/docs
- WebSocket: `/ws/events`

On first startup, migrations are applied. Non-production environments initialize fictional sample data for local/demo use. Production startup requires a 32-character-or-longer `CARENEXA_SECRET`, rejects demo mode, and does not create sample accounts.

## Configuration

| Variable | Description |
| --- | --- |
| `CARENEXA_SECRET` | Signs access tokens. Required in production and must contain at least 32 characters. |
| `CARENEXA_ENV` | Environment name. Use `production` for a deployment; other values enable development/demo seeding. |
| `CARENEXA_DB` | SQLite database path. Defaults to `backend/data/carenexa.db`. |
| `CARENEXA_UPLOAD_DIR` | Uploaded-file directory. Defaults to a `uploads` folder beside the database. |
| `CARENEXA_ALLOWED_ORIGINS` | Optional comma-separated browser origins for cross-origin API access. Same-origin access needs no entry. |
| `CARENEXA_EMERGENCY_NUMBER` | Emergency number displayed to users; defaults to `112`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime in minutes; defaults to `1440` (24 hours). |
| `PORT` | Listening port; defaults to `8000`. |
| `WEB_CONCURRENCY` | Uvicorn worker count. Keep at `1` while using SQLite. |

Do not commit secrets, local databases, uploads, or real patient information.

## Tests and verification

From the repository root:

```powershell
$env:CARENEXA_SECRET = "test-secret-at-least-32-characters-long"
python -m pytest -q
```

The pytest fixture **deletes and recreates** `backend/data/carenexa.db`. Back up local data before running the suite.

The broader workflow verification script also changes database records and writes simulated email files. Point it at a disposable database:

```powershell
$env:CARENEXA_SECRET = "test-secret-at-least-32-characters-long"
$env:CARENEXA_DB = "$PWD\backend\data\verify-test.db"
python backend\tests\verify_all.py
```

## Package layout

- `app/main.py` — application setup, routers, health route, static serving, and WebSocket endpoint
- `app/routers/` — authentication, dashboard, medications, records, family, appointments, emergencies, notifications, AI, and admin APIs
- `app/security/` — password/token handling, role checks, and audit helpers
- `app/services/` — adherence, AI, email, OCR, and WebSocket services
- `migrations/` — SQLite schema migrations
- `data/seed_data.py` — fictional non-production sample data
- `tests/` — API tests and end-to-end workflow verification

For frontend-specific setup and behavior, see [`../frontend/README.md`](../frontend/README.md). For deployment instructions, see [`../docs/CLOUD_DEPLOYMENT.md`](../docs/CLOUD_DEPLOYMENT.md).

## Production notes

Production does not seed demo accounts. Set a persistent database path and keep SQLite to a single worker/instance. Establish and verify an approved account-provisioning process, review authentication controls (including token lifetime and login rate limits), and complete the root README's go-live checklist before storing real health information.
