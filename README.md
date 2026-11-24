# CareNexa

**Smarter Care. Stronger Connections.**

CareNexa is a care coordination platform for seniors, families, caretakers, and doctors. It provides role-based care dashboards, medicine and task tracking, clinical notes, an SOS button with family acknowledgement, English and Hindi interfaces, and browser speech features.

> CareNexa stores health information. Complete the go-live checklist in [Before go-live](#before-go-live) before real patients use it.

Component guides: [Backend](backend/README.md) · [Frontend](frontend/README.md)

## Repository structure

```
carenexa/
├── backend/                  FastAPI server
│   ├── app/
│   │   ├── main.py           API setup, routes, WebSocket, static serving
│   │   ├── database.py       SQLite connection and schema initialization
│   │   ├── routers/          API routes
│   │   ├── security/         Passwords, tokens, role permissions
│   │   └── services/         Care, email, OCR, and WebSocket services
│   ├── tests/
│   │   ├── test_api.py       API tests
│   │   └── verify_all.py     Backend workflow verification
│   └── requirements.txt
├── frontend/                 Web interface, served by the backend
│   ├── index.html
│   ├── js/                   Application modules
│   └── css/                  Responsive styles and design tokens
├── deploy/
│   ├── Caddyfile             HTTPS reverse proxy (VM deployment)
│   ├── entrypoint.sh         Container start-up (fixes volume permissions)
│   └── render-production.yaml Render blueprint with persistent disk
├── scripts/
│   └── backup.sh             Consistent database backup (Docker)
├── docs/
│   ├── CLOUD_DEPLOYMENT.md   Platform guides and checklists
│   └── HACKATHON.md          Hosted demo guide
├── .github/workflows/ci.yml  Tests and image build on every push
├── Dockerfile                Production image (backend + frontend)
├── docker-compose.yml        App + HTTPS proxy (VM)
├── fly.toml                  Fly.io configuration
├── render.yaml               Render Blueprint (demo)
├── .env.example              Configuration template
└── README.md
```

The backend serves the frontend folder, so there's a single service to run and a single origin for the browser.

## Run locally

Python 3.12 or newer is recommended.

```bash
python -m venv .venv
```

Activate the environment and install dependencies:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

```bash
pip install -r backend/requirements.txt
```

Set a local signing secret. Development mode initializes fictional demo accounts automatically:

```powershell
# Windows PowerShell
$env:CARENEXA_SECRET = (python -c "import secrets; print(secrets.token_urlsafe(48))")
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

```bash
# macOS / Linux
export CARENEXA_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

The database and fictional local demo accounts are initialized automatically on first startup. Open http://127.0.0.1:8000.

Run the API tests from the repository root:

```bash
python -m pytest -q
```

> **Test data warning:** the current pytest fixture deletes and recreates `backend/data/carenexa.db`. Back up or move any local data you need to keep before running tests.

## Deploy to the cloud

See [docs/CLOUD_DEPLOYMENT.md](docs/CLOUD_DEPLOYMENT.md) for Fly.io, Render, Google Cloud Run, Azure, AWS, and VM options. The `Dockerfile` runs on all of them.

## Deploy with Docker and HTTPS on a VM

Requirements: a Linux server with Docker and Docker Compose, a domain name pointing to the server, and ports 80 and 443 open.

```bash
cp .env.example .env
# Set CARENEXA_DOMAIN and a strong CARENEXA_SECRET in .env before starting.
docker compose up -d --build
```

Caddy obtains and renews the HTTPS certificate automatically. For a full walkthrough, see the deployment steps you were given earlier, or the notes in [docs/HACKATHON.md](docs/HACKATHON.md) for a hosted demo.

To update: `git pull && docker compose up -d --build`. Data is kept in the `carenexa-data` volume.

## Configuration

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `CARENEXA_SECRET` | yes | none | Signs session tokens. At least 32 random characters. |
| `CARENEXA_DOMAIN` | Docker only | none | Public domain for HTTPS. |
| `CARENEXA_EMERGENCY_NUMBER` | no | `112` | Number the senior can call from the SOS screen. |
| `CARENEXA_ENV` | no | `development` | `production` disables demo sign-in. |
| `CARENEXA_DEMO` | no | off | Setting `1` in production makes the server refuse to start. Demo data is initialized automatically only outside production. |
| `CARENEXA_DB` | no | `backend/data/carenexa.db` | Database file path. Docker uses `/data/carenexa.db`. |
| `WEB_CONCURRENCY` | no | `1` | Number of server processes. SQLite deployments should use one worker. |
| `PORT` | no | `8000` | Set automatically by most cloud platforms. |

## Operations

- **Logs:** `docker compose logs -f app`
- **Backups:** `./scripts/backup.sh` writes a consistent copy to `backups/`. Schedule it daily and copy the files off the server. Test a restore.
- **Audit log:** the `audit` table records sign-ins, failed attempts, lockouts, care changes, and SOS events.
- **Security:** passwords are hashed with bcrypt. Access tokens default to 24 hours; configure a shorter lifetime for deployment. Login rate limiting and account lockout are not implemented yet.

## Before go-live

- [ ] Replace the sample data with real patients, and assign users through an admin process.
- [ ] Establish an authorized account provisioning and password-reset process before real patients use the system.
- [ ] Add two-factor sign-in for doctors and care coordinators.
- [ ] Have a native Hindi speaker and a clinician review translations, especially emergency wording.
- [ ] Sign a business associate agreement with your hosting provider (HIPAA), or complete a data processing review (GDPR).
- [ ] Set up monitoring, uptime alerts, and off-site encrypted backups. Test a restore.
- [ ] Write an incident response plan, including what happens when an SOS alert isn't acknowledged.
- [ ] Test the SOS flow on the phones seniors actually use, including the emergency call button.
- [ ] Confirm the emergency number for your country.

## Known limits

- SQLite suits one server and a modest number of users. Move to PostgreSQL before scaling out.
- Free text is not automatically translated between languages. The interface is translated, and voice works in the selected language where the browser supports it.
- Voice input and read-aloud depend on the browser. Firefox doesn't support voice input.
- Hindi translations have not been reviewed by a native speaker.
