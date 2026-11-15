# CareNexa

Smarter Care. Stronger Connections.

CareNexa is a care coordination platform for seniors, families, caretakers, and doctors.
It has sign-in with role-based access, medicine and task tracking, clinical notes, a senior SOS
button with family acknowledgement, and English, Hindi, and Spanish interfaces with voice input and read-aloud.

> CareNexa stores health information. Before real patients use it, complete the compliance steps in
> "Before go-live" below (HIPAA, GDPR, or your local equivalent).

## Project layout

```
app/            FastAPI backend (auth, permissions, care records, audit log)
static/         Web interface (HTML, CSS, JavaScript)
tests/          Automated tests
deploy/         HTTPS reverse proxy configuration (Caddy)
scripts/        Seed, backup and operations helpers
Dockerfile      Production container image
docker-compose.yml  App + HTTPS proxy stack
```

## Run locally (development)

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export CARENEXA_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export CARENEXA_DEMO=1               # optional: one-click demo accounts (never in production)
python -m app.seed                   # creates the database and prints the account passwords once
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Run the tests with `python -m pytest`.

## Deploy to a server (Docker + automatic HTTPS)

Requirements: a Linux server with Docker and Docker Compose, a domain name whose DNS record points to the
server's IP address, and ports 80 and 443 open in the firewall.

1. **Get the code on the server**
   ```bash
   git clone <your-repo-url> carenexa && cd carenexa
   ```
2. **Create the configuration**
   ```bash
   cp .env.example .env
   nano .env   # set CARENEXA_DOMAIN, CARENEXA_SECRET, CARENEXA_EMERGENCY_NUMBER
   ```
   `CARENEXA_SECRET` must be at least 32 random characters. The app refuses to start without it.
3. **Start the stack**
   ```bash
   docker compose up -d --build
   docker compose ps          # both services should be "running" / "healthy"
   ```
   Caddy requests the HTTPS certificate on first start. Check `docker compose logs proxy` if the
   certificate does not appear within a minute.
4. **Create the first accounts** (once)
   ```bash
   ./scripts/seed.sh
   ```
   Save the four printed passwords in a password manager. Change them after first sign-in.
5. **Open** `https://<your-domain>`.

Demo sign-in is off in the Compose stack by default (`CARENEXA_ENV=production`). The app will not start
with `CARENEXA_DEMO=1` in production.

### Updating

```bash
git pull
docker compose up -d --build
```
Data lives in the `carenexa-data` Docker volume, so updates keep the database.

### Backups

Run daily from cron, and copy the backups off the server:
```bash
0 2 * * * cd /opt/carenexa && ./scripts/backup.sh
```
Test a restore before relying on backups. Keep backups encrypted at rest.

### Operations

- Logs: `docker compose logs -f app`
- Restart: `docker compose restart app`
- Audit trail: the `audit` table in the database records sign-ins, failed attempts, lockouts, care changes and SOS events.
- Account lockout: an account locks for 15 minutes after 5 failed sign-ins.
- Sessions: 30 minutes after sign-in. Users must sign in again.

## Configuration

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `CARENEXA_SECRET` | yes | none | Signs session tokens. At least 32 random characters. |
| `CARENEXA_DOMAIN` | Docker only | none | Public domain for HTTPS. |
| `CARENEXA_EMERGENCY_NUMBER` | no | `112` | Number the senior can call from the SOS screen. |
| `CARENEXA_ENV` | no | `development` | Set to `production` on servers. |
| `CARENEXA_DEMO` | no | off | `1` enables one-click demo accounts. Refused in production. |
| `CARENEXA_DB` | no | `carenexa.db` | Database file path. Docker uses `/data/carenexa.db`. |

## Before go-live

Work through this list before real patients or family members use the system.

- [ ] Replace the demo data with real patients and assign users to them through an admin process.
- [ ] Add password reset and account management. Only the seed script creates accounts today.
- [ ] Add two-factor sign-in for doctors and care coordinators.
- [ ] Have a native speaker and a clinician review the Hindi and Spanish text, especially emergency wording.
- [ ] Sign a business associate agreement with your hosting provider (HIPAA) or complete a data processing review (GDPR).
- [ ] Set up monitoring, uptime alerts, and off-site encrypted backups, and test a restore.
- [ ] Write a written incident response plan, including what happens when an SOS alert is not acknowledged.
- [ ] Test the SOS flow on the phones your seniors actually use, including the emergency call button.
- [ ] Confirm the emergency number for your country in `CARENEXA_EMERGENCY_NUMBER`.

## Known limits

- SQLite suits one server and a small number of users. Move to PostgreSQL before scaling out.
- The app runs two worker processes sharing one SQLite file. Under heavy write load, reduce to one worker.
- Free text is not automatically translated between languages. The interface is translated and voice works in the selected language.
- Voice input and read-aloud depend on the browser. Firefox does not support voice input.
