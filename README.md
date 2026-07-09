# Social Media Automation

An AI-powered automation tool that fetches trending topics, generates engaging LinkedIn posts, and manages the full pipeline from drafts to publication — with a React dashboard and FastAPI backend.

## Features

- **Trend Fetching**: Fetches trending topics from TechCrunch RSS and Google Trends
- **AI Content Generation**: Generates LinkedIn posts via OpenRouter (Nvidia Nemotron-Super-120B)
- **Relevance Evaluation**: Scores how well each trend connects to your core business
- **LinkedIn Integration**: OAuth2-based publishing to LinkedIn
- **Draft Management**: Review, edit, approve, and schedule drafts from the React dashboard
- **Content Intelligence**: Hook analysis, CTA performance, engagement insights
- **Creatives**: AI-generated visual variants (headline, caption, CTA, image) per post
- **Analytics**: Engagement trends, top posts, weekly reports, strategy playbook
- **Background Worker**: Scheduled jobs to continuously generate fresh content

## Project Structure

```
social_media_automation/
├── api/                            # FastAPI backend
│   ├── main.py                     # App factory, CORS, routers
│   ├── deps.py                     # DB session dependency
│   ├── schemas.py                  # Pydantic request/response models
│   └── routers/
│       ├── dashboard.py            # KPIs and status summary
│       ├── posts.py                # CRUD, schedule, publish
│       ├── generate.py             # Content generation
│       ├── analytics.py            # Engagement analytics
│       ├── accounts.py             # LinkedIn OAuth and account management
│       ├── creatives.py            # Visual creative variants
│       ├── intelligence.py         # Content intelligence insights
│       ├── reports.py              # Weekly reports
│       ├── strategy.py             # Strategy playbook
│       └── profile.py              # Model selection and settings
├── frontend/                       # React SPA (Vite + TypeScript)
│   ├── src/
│   │   ├── App.tsx                 # Routes
│   │   ├── pages/                  # 12 route pages
│   │   ├── components/             # Layout, shared UI
│   │   └── lib/                    # Axios client, React Query setup
│   ├── vite.config.ts              # Proxies /api, /creatives, /health → :8001
│   └── package.json
├── src/                            # Shared Python services
│   ├── worker.py                   # APScheduler background jobs
│   ├── ai/                         # AI generation, critic, context builder
│   ├── database/                   # SQLAlchemy models and session
│   ├── publisher/                  # LinkedIn API client
│   └── trends/                     # Trend fetching
├── api.py                          # Flask app — Privacy Policy / Terms / Data Deletion pages
├── requirements.txt                # Python dependencies
└── .env                            # Environment variables (create this)
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- LinkedIn Developer Account
- OpenRouter API Key

## Installation

### 1. Python backend

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. React frontend

```bash
cd frontend
npm install
```

### 3. Environment variables

Create a `.env` file in the project root:

```env
# OpenRouter (https://openrouter.ai)
OPENROUTER_API_KEY=your_openrouter_api_key

# LinkedIn OAuth
LINKEDIN_CLIENT_ID=your_linkedin_client_id
LINKEDIN_CLIENT_SECRET=your_linkedin_client_secret
LINKEDIN_REDIRECT_URI=http://localhost:8001/api/accounts/linkedin/callback
FRONTEND_URL=http://localhost:5173

# Database (defaults to SQLite)
DATABASE_URL=sqlite:///./social_automation.db
```

## Running the Application

Open three terminals from the project root:

```bash
# Terminal 1 — FastAPI backend (http://localhost:8001, docs at /docs)
uvicorn api.main:app --reload --port 8001

# Terminal 2 — React frontend (http://localhost:5173)
cd frontend && npm run dev

# Terminal 3 — Background worker (auto-generates content on schedule)
python -m src.worker
```

The Vite dev server proxies all `/api`, `/creatives`, and `/health` requests to the FastAPI backend on port 8001.

To also serve the legal pages (Privacy Policy, Terms, Data Deletion):

```bash
python api.py
```

## LinkedIn Developer Setup

1. Go to [LinkedIn Developers](https://www.linkedin.com/developers/apps) and create an app
2. Request **Sign In with LinkedIn** and **Share on LinkedIn** product access
3. Add `http://localhost:8001/api/accounts/linkedin/callback` as an authorized redirect URL
4. Copy your Client ID and Client Secret into `.env`

The OAuth flow: React Accounts page → "Connect LinkedIn" → LinkedIn consent → `/api/accounts/linkedin/callback` (exchanges code, saves tokens) → redirects to `/accounts?connected=1`.

## Workflow

### Manual (via React dashboard)

1. Open `http://localhost:5173`
2. Go to **Generate** — enter a topic (or fetch trends) and generate a draft
3. Review the draft in **Drafts**, edit if needed, then approve
4. The post moves to the schedule queue and publishes at the configured time

### Automated (background worker)

1. Start `python -m src.worker`
2. The worker fetches trending topics, evaluates their relevance, and creates drafts automatically
3. Review drafts in the React dashboard and approve for publishing

## API Reference

Interactive docs are available at `http://localhost:8001/docs` when the backend is running.

Key endpoint groups:

| Prefix | Purpose |
|--------|---------|
| `GET /api/dashboard` | KPIs, recent drafts, publishing activity |
| `GET/POST /api/posts` | List, edit, schedule, publish posts |
| `POST /api/generate` | Generate a new draft |
| `GET /api/analytics/*` | Engagement trends and top posts |
| `GET/POST /api/accounts/*` | LinkedIn OAuth and account CRUD |
| `GET/POST /api/creatives/*` | Visual creative variants |
| `GET /api/intelligence` | Hook and CTA performance insights |
| `GET/POST /api/reports` | Weekly reports |
| `GET/POST /api/strategy` | Strategy playbook |
| `GET/PUT /api/profile` | Model and settings management |

## Running Tests

```bash
python -m pytest tests/ -v
```

## Database Models

The SQLite database is created automatically on first run.

**Post** — `id`, `topic`, `platform`, `content`, `status` (DRAFT / APPROVED / PUBLISHED / REJECTED / FAILED), `created_at`, `scheduled_time`, `published_time`, `external_url`, `error_message`, `creative_path`

**Account** — LinkedIn account credentials and OAuth tokens

## Technologies

| Layer | Stack |
|-------|-------|
| Frontend | React 19, TypeScript, Vite, TailwindCSS, React Query, Recharts |
| Backend | FastAPI, SQLAlchemy, Pydantic |
| AI | OpenRouter → Nvidia Nemotron-Super-120B |
| Publishing | LinkedIn Graph API (OAuth2) |
| Trends | PyTrends, TechCrunch RSS |
| Scheduling | APScheduler |
| Database | SQLite (configurable via DATABASE_URL) |

## Troubleshooting

**Drafts not generating** — Check `OPENROUTER_API_KEY` in `.env` and verify internet access.

**LinkedIn publishing fails** — Ensure OAuth tokens are fresh and your LinkedIn app has Share on LinkedIn permission.

**Database errors** — Delete `social_automation.db` to reset; it is recreated on next startup.

**CORS errors in browser** — Confirm the FastAPI server is running on port 8001 and `FRONTEND_URL` matches your dev server URL.

## License

[Add your license here]
