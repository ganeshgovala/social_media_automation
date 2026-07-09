# AWS Deployment Guide

This guide deploys the Social Media Automation app to AWS on a single EC2 instance:

- **Nginx** serves the built React SPA and reverse-proxies `/api`, `/health`, and `/creatives` to FastAPI
- **Uvicorn** runs the FastAPI backend as a systemd service
- **Background worker** (`src.worker`) runs as a second systemd service
- **MongoDB Atlas** hosts the database (recommended over self-hosting)

The frontend calls the API with a relative base URL (`frontend/src/lib/api.ts` uses `baseURL: "/"`), so serving the SPA and API from the same origin requires no frontend configuration changes.

```
Internet ──▶ Route 53 ──▶ EC2 (Nginx :443)
                            ├── /            → React static build (frontend/dist)
                            ├── /api, /health, /creatives → Uvicorn :8001
                            └── systemd: social-api.service, social-worker.service
                                              │
                                              ▼
                                        MongoDB Atlas
```

---

## Pre-deployment checklist

Codebase-side items are already done; what remains is manual account/server work:

- [ ] **Rotate all API keys currently in your local `.env`** (OpenRouter, LinkedIn client secret, Pexels). They have lived in a plaintext file on a development machine; treat them as exposed. `.env` is gitignored, so it was never committed. Rotation happens in each provider's dashboard and cannot be automated.
- [x] **Legacy SQLite files untracked from git.** `social_automation.db` and `src/social_automation.db` are removed from the index (`git rm --cached`, staged); `.gitignore`'s `*.db` rule keeps them out going forward. If the repo is ever shared publicly, also purge them from history with `git filter-repo`.
- [ ] **Set `ENVIRONMENT=production` on the server** (see the env var reference in section 3). Without it, the API defaults to development mode with permissive CORS. `.env.example` now documents this.
- [ ] **Set `FRONTEND_ORIGINS`, `FRONTEND_URL`, and `LINKEDIN_REDIRECT_URI` explicitly on the server.** All three default to localhost values and will silently break OAuth and CORS in production if unset.
- [x] **Legacy Flask app (`api.py`) debug mode fixed** — debug is now off by default and only enabled with `FLASK_DEBUG=1`. If you deploy it for the Privacy Policy / Terms pages, still run it behind gunicorn rather than the dev server.
- [x] **Silent exception handlers now log** (`api/routers/generate.py`, `src/services/publishing_service.py`, `src/trends/fetcher.py`), so degraded behavior is visible in `journalctl`.
- [ ] Optional but recommended: add a smoke-test suite and CI before iterating on production.

---

## 1. MongoDB Atlas

1. Create a free/shared cluster at [cloud.mongodb.com](https://cloud.mongodb.com) (M0 works to start; M10+ for production workloads).
2. Create a database user with read/write access to the `social_media` database.
3. Under **Network Access**, allow the EC2 instance's Elastic IP (avoid `0.0.0.0/0`).
4. Copy the connection string — it becomes `MONGODB_URL`:
   ```
   mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
   ```

> **Why not Amazon DocumentDB?** The app relies on TTL indexes (`expireAfterSeconds` on `oauth_states` and `sync_logs` in `src/database/db.py`) and standard MongoDB semantics. DocumentDB supports most of this but is not 100% MongoDB-compatible; Atlas is the lower-risk choice. If you must stay inside AWS, test `init_indexes()` against DocumentDB before committing.

Indexes are created automatically on API startup (`init_indexes()` in the FastAPI lifespan), so no manual index setup is needed.

### Migrating existing data

If you have data in the local SQLite database, run the migration once from your dev machine with `MONGODB_URL` pointed at Atlas:

```bash
python migrate_sqlite_to_mongo.py
```

## 2. EC2 instance

| Setting | Recommendation |
|---------|----------------|
| Instance type | `t3.small` (2 GB RAM) — the AI calls are remote (OpenRouter), so CPU/RAM needs are modest. `t3.micro` works for testing. |
| AMI | Ubuntu Server 24.04 LTS |
| Storage | 20 GB gp3 |
| Elastic IP | Yes — allocate and associate one, so the DNS record and Atlas allowlist stay stable |

**Security group (inbound):**

| Port | Source | Purpose |
|------|--------|---------|
| 22 | Your IP only | SSH |
| 80 | 0.0.0.0/0 | HTTP (redirects to HTTPS) |
| 443 | 0.0.0.0/0 | HTTPS |

Do **not** open port 8001 — Uvicorn is reached only through Nginx on localhost.

### Base setup

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-venv python3-pip nginx git

# Node is only needed if you build the frontend on the server.
# Alternatively, build locally and rsync frontend/dist up.
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
```

### Deploy the code

```bash
sudo mkdir -p /opt/social && sudo chown ubuntu:ubuntu /opt/social
cd /opt/social
git clone <your-repo-url> app
cd app

python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/pip install gunicorn  # production process manager for uvicorn workers

mkdir -p generated_creatives
```

## 3. Environment variables

Create `/opt/social/app/.env` (never commit this file):

```env
# --- Runtime mode (required: enables strict CORS) ---
ENVIRONMENT=production

# --- Database (required) ---
MONGODB_URL=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGODB_DB=social_media

# --- AI generation (required) ---
OPENROUTER_API_KEY=<rotated key>

# --- LinkedIn OAuth (required) ---
LINKEDIN_CLIENT_ID=<client id>
LINKEDIN_CLIENT_SECRET=<rotated secret>
LINKEDIN_REDIRECT_URI=https://yourdomain.com/api/accounts/linkedin/callback

# --- Frontend / CORS (required in production) ---
FRONTEND_ORIGINS=https://yourdomain.com
FRONTEND_URL=https://yourdomain.com

# --- Optional ---
PEXELS_API_KEY=<rotated key>          # stock images for creatives
CREATIVES_DIR=generated_creatives     # relative to the app working directory
BP_REFRESH_DAYS=3
BP_MAX_AGE_DAYS=14
```

Lock it down: `chmod 600 .env`.

> For a more robust setup, store secrets in **AWS Systems Manager Parameter Store** (SecureString) or **Secrets Manager** and render the `.env` at deploy time, e.g. `aws ssm get-parameter --with-decryption`. The systemd units below read the file via `EnvironmentFile=`, so only the render step changes.

**Update the LinkedIn Developer app**: add `https://yourdomain.com/api/accounts/linkedin/callback` as an authorized redirect URL at [linkedin.com/developers/apps](https://www.linkedin.com/developers/apps). The redirect URI in `.env` must match it exactly.

## 4. Build the frontend

```bash
cd /opt/social/app/frontend
npm ci
npm run build   # outputs frontend/dist
```

No frontend env vars are needed — API calls are same-origin relative paths, and the Vite dev proxy in `vite.config.ts` is dev-only.

## 5. systemd services

### API — `/etc/systemd/system/social-api.service`

```ini
[Unit]
Description=Social Media Automation API (FastAPI)
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/opt/social/app
EnvironmentFile=/opt/social/app/.env
ExecStart=/opt/social/app/venv/bin/gunicorn api.main:app \
    --workers 2 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8001 \
    --timeout 120
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### Worker — `/etc/systemd/system/social-worker.service`

```ini
[Unit]
Description=Social Media Automation Background Worker (APScheduler)
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/opt/social/app
EnvironmentFile=/opt/social/app/.env
ExecStart=/opt/social/app/venv/bin/python -m src.worker
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

> Run exactly **one** worker instance. APScheduler has no distributed locking — a second instance would double-publish posts.

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now social-api social-worker
sudo systemctl status social-api social-worker
```

## 6. Nginx

`/etc/nginx/sites-available/social`:

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    # SPA static files
    root /opt/social/app/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # API + health check + generated creative images → FastAPI
    location ~ ^/(api|health|creatives) {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;   # AI generation calls can be slow
    }

    # Cache hashed static assets aggressively
    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/social /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

## 7. DNS + HTTPS

1. In **Route 53** (or your DNS provider), create an `A` record: `yourdomain.com → <Elastic IP>`.
2. Get a TLS certificate with Let's Encrypt:

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

Certbot rewrites the Nginx config for 443 and sets up auto-renewal. LinkedIn OAuth **requires** HTTPS redirect URIs, so this step is mandatory before connecting accounts.

## 8. Verify the deployment

```bash
# Health check (validates MongoDB connectivity too)
curl https://yourdomain.com/health
# → {"status":"ok","timestamp":"..."}

# API docs
open https://yourdomain.com/docs   # FastAPI interactive docs

# Logs
sudo journalctl -u social-api -f
sudo journalctl -u social-worker -f
```

Then walk the happy path in the UI: **Accounts → Connect LinkedIn** (verifies OAuth redirect config) → **Generate** a draft (verifies OpenRouter key) → approve and schedule (verifies the worker).

## 9. Operations

**Deploying updates:**

```bash
cd /opt/social/app
git pull
./venv/bin/pip install -r requirements.txt
cd frontend && npm ci && npm run build && cd ..
sudo systemctl restart social-api social-worker
```

**Backups:** Atlas M10+ includes continuous backups; on the free tier, schedule `mongodump` from the EC2 box to S3 via cron. Also back up `generated_creatives/` (or move it to S3/EFS — see scaling notes).

**Monitoring:**
- CloudWatch agent for EC2 CPU/memory/disk alarms.
- Route 53 health check or CloudWatch Synthetics against `https://yourdomain.com/health` — it returns 503 when MongoDB is unreachable, so it doubles as a database probe.
- `journalctl` is the log source; ship to CloudWatch Logs with the agent if you want retention/search.

## 10. Scaling beyond one instance (later)

The current design assumes a single box. Before scaling out:

- **Creatives storage**: `generated_creatives/` is local disk. Move to S3 (serve via CloudFront) or EFS before running multiple API instances.
- **Worker singleton**: keep the worker on exactly one instance, or move jobs to ECS Scheduled Tasks / EventBridge + Lambda.
- **Frontend**: `frontend/dist` can move to S3 + CloudFront, with CloudFront routing `/api/*`, `/health`, `/creatives/*` to the backend origin. Remember `FRONTEND_ORIGINS` must then include the CloudFront domain.
- **Sync driver note**: the backend uses synchronous `pymongo` inside async FastAPI handlers. Fine at low traffic with 2 gunicorn workers; under real concurrency, either add workers or migrate to `motor`.
