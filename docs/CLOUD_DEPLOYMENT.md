# Cloud deployment

CareNexa runs as one container. It reads the port from the platform (`PORT`), keeps its
configuration in environment variables, writes logs to stdout, and shuts down cleanly on SIGTERM.

## Choose a platform

| Platform | Persistent data | HTTPS | Best for | Config file |
|---|---|---|---|---|
| **Fly.io** | Yes (volume) | Yes | Production-leaning pilot, Singapore region | `fly.toml` |
| **Render** | Yes (disk, paid plan) | Yes | Simple setup, hackathon or pilot | `render.yaml` (demo), `deploy/render-production.yaml` |
| **A VM with Docker** | Yes (disk) | Yes (Caddy) | Full control | `docker-compose.yml` |
| **Google Cloud Run** | **No** (stateless) | Yes | Demos only, until Postgres is added | `gcloud` command below |
| **Azure Container Apps** | Only with Azure Files | Yes | Azure customers, with a file share | Docs only |
| **AWS App Runner / DigitalOcean** | **No** (no volumes) | Yes | Only after moving to PostgreSQL | Docs only |

**Why persistence matters:** CareNexa stores data in SQLite, a single file. Platforms that restart
or replace containers without a volume lose all data. Use a platform with a volume or disk, or
move to PostgreSQL first (see "Scaling beyond one server").

## Before any deployment

1. Create a strong secret. It must be at least 32 characters:
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
   Store it in the platform's secret manager. Never put it in Git.
2. Set `CARENEXA_ENV=production`. Demo data and demo sign-in are disabled in this mode.
3. Decide the emergency number for your country: `CARENEXA_EMERGENCY_NUMBER`.

## Fly.io (recommended for a pilot)

```bash
# one-time setup
fly auth login
fly launch --no-deploy --copy-config --name <your-app-name>   # uses fly.toml
fly volumes create carenexa_data --region sin --size 1
fly secrets set CARENEXA_SECRET="<your generated secret>"
fly scale count 1                                             # SQLite: one machine only

# deploy
fly deploy
fly status
fly open /api/v1/health
```

Fly provides HTTPS on `<your-app-name>.fly.dev` and renews certificates automatically.
Add a custom domain with `fly certs add care.yourdomain.org`.

Create and verify production accounts through an approved provisioning process before onboarding patients. No production account-seeding command is provided.

## Render (paid plan with a disk)

1. Copy `deploy/render-production.yaml` over `render.yaml` at the repository root.
2. In Render: **New → Blueprint**, select the repository, and **Apply**.
3. Set `CARENEXA_EMERGENCY_NUMBER` in the dashboard if it differs from `112`.
The disk requires a paid plan. The demo blueprint (`render.yaml`) uses the free plan with
`CARENEXA_DEMO=1` and does not persist data. Don't use it for real information.

## A VM with Docker (any cloud: AWS EC2, Azure VM, Google Compute Engine, Hetzner, DigitalOcean Droplet)

Follow the steps in `README.md` under "Deploy with Docker and HTTPS". The VM keeps data on its
disk, and Caddy handles HTTPS.

## Google Cloud Run (demo only)

```bash
gcloud run deploy carenexa \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --max-instances 1 \
  --port 8000 \
  --set-env-vars CARENEXA_ENV=production,WEB_CONCURRENCY=1 \
  --set-secrets CARENEXA_SECRET=carenexa-secret:latest
```

Create the secret first with `gcloud secrets create carenexa-secret --data-file=-`.

**Limit:** Cloud Run instances can restart or be replaced at any time, and the database is
lost when that happens. Use this only for a demo.

For real use on Cloud Run, move the database to PostgreSQL (Cloud SQL). This is a code change
described under "Scaling beyond one server".

## Azure Container Apps and AWS App Runner

- **Azure Container Apps:** create an Azure Files share, mount it at `/data`, and set
  `CARENEXA_DB=/data/carenexa.db`. Run one replica (`--min-replicas 1 --max-replicas 1`).
- **AWS App Runner:** App Runner has no persistent volumes. Use PostgreSQL (Amazon RDS) before
  using it for real data.

## Environment variables

| Variable | Required | Default | Notes |
|---|---|---|---|
| `CARENEXA_SECRET` | yes | none | 32+ characters. Store in the platform's secret manager. |
| `CARENEXA_ENV` | yes | `production` in the image | Set `production` for real use. |
| `CARENEXA_DB` | no | `/data/carenexa.db` | Must point to a persistent volume. |
| `CARENEXA_EMERGENCY_NUMBER` | no | `112` | Set for your country. |
| `CARENEXA_DEMO` | no | off | `1` only for demos. Refused in production. |
| `WEB_CONCURRENCY` | no | `1` | Use `1` with SQLite. |
| `PORT` | set by platform | `8000` | Cloud Run sets 8080; Render sets 10000. |

## Verify a deployment

```bash
curl -s https://<your-url>/api/v1/health       # {"status":"healthy", ...}
curl -sI https://<your-url> | grep -i strict   # HSTS header present
```

Then sign in as each role and test the SOS flow once.

## Scaling beyond one server

SQLite allows one writer at a time and one machine per volume. To run several instances:

1. Move the schema to PostgreSQL and use a connection pool.
2. Replace `sqlite3` calls in `backend/app/database.py` and the route handlers with a PostgreSQL
   driver such as `psycopg`. The SQL is standard apart from placeholders and `lastrowid`.
3. Remove the volume requirement and set `WEB_CONCURRENCY` as needed.

This change is not in the current code. Plan it before a multi-instance launch.

## Operations checklist

- [ ] Secret stored in the platform secret manager, not in files or Git
- [ ] `CARENEXA_ENV=production`, demo sign-in off
- [ ] Persistent volume attached and tested with a restart
- [ ] Automated daily backups, copied off the platform, and a tested restore
- [ ] Uptime monitor on `/api/v1/health`
- [ ] Log retention set on the platform
- [ ] Custom domain and HTTPS certificate verified
- [ ] Completed the go-live checklist in `README.md`
