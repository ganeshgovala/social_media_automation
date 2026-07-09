# API Documentation

The backend is a **FastAPI** application (`api/main.py`) running on `http://localhost:8001`.

Interactive docs (Swagger UI) are available at `http://localhost:8001/docs` when the server is running.

All API routes are prefixed with `/api`. Timestamps are ISO 8601. Images are served from the `/creatives/` static mount.

---

## Health

### `GET /health`


Returns server status.

```json
{ "status": "ok", "timestamp": "2026-07-02T10:00:00Z" }
```

---

## Dashboard

### `GET /api/dashboard`

Single call for all dashboard data — KPIs, publishing activity, upcoming schedule, and recent drafts.

**Response**

| Field | Type | Description |
|-------|------|-------------|
| `summary` | object | draft_count, approved_count, published_count, failed_count, account_count |
| `posted_so_far` | int | Total published posts |
| `published_today` | int | Posts published today |
| `scheduled_upcoming` | int | Posts in the approved queue |
| `totals` | object | Aggregate impressions, engagements, avg_engagement_rate, analysed_posts |
| `status_breakdown` | array | `[{ label, count }]` for each status |
| `activity` | array | `[{ date, published }]` — last 14 days |
| `upcoming` | array | Next 5 scheduled posts (`PostOut`) |
| `recent_drafts` | array | 5 most recent drafts (`PostOut`) |

---

## Posts

### `GET /api/posts`

List posts, optionally filtered by status.

**Query params:** `status` — one of `draft`, `approved`, `published`, `failed` (omit for all)

**Returns:** `PostOut[]` newest first

---

### `GET /api/posts/{post_id}`

Get a single post.

**Returns:** `PostOut`

---

### `PATCH /api/posts/{post_id}`

Edit a post's topic or content.

**Body**
```json
{ "topic": "optional new topic", "content": "optional new content" }
```

**Returns:** Updated `PostOut`

---

### `POST /api/posts/{post_id}/schedule`

Schedule a post for future publishing. Sets status to `approved`.

**Body**
```json
{ "scheduled_time": "2026-07-05T09:00:00Z" }
```

**Returns:** Updated `PostOut`

---

### `POST /api/posts/{post_id}/unschedule`

Clear the schedule and return the post to `draft` status.

**Returns:** Updated `PostOut`

---

### `POST /api/posts/bulk-schedule`

Batch-create and schedule posts. AI generates content for each item.

**Body**
```json
{
  "items": [
    { "date": "2026-07-05", "topic": "AI in healthcare" },
    { "date": "2026-07-06T09:00:00Z", "topic": "Remote work trends" }
  ]
}
```

Max 60 items. Items with invalid dates or empty topics count as `failed`. Items where AI generation fails are saved as plain `draft`.

**Returns**
```json
{ "scheduled": 2, "drafts": 0, "failed": 0, "total": 2 }
```

---

### `POST /api/posts/{post_id}/publish`

Publish a post immediately to LinkedIn.

**Returns**
```json
{
  "published": true,
  "post": { ...PostOut },
  "error": null
}
```

**Errors:** `400` if no active LinkedIn account is connected.

---

### `DELETE /api/posts/{post_id}`

Delete a post.

**Returns:** `{ "deleted": post_id }`

---

## Content Generation

### `GET /api/trends`

Fetch trending topics from combined sources (TechCrunch RSS, Google Trends).

**Returns**
```json
{ "trends": ["AI agents reshape enterprise software", "..."] }
```

---

### `POST /api/generate`

Generate a new draft from a topic using AI.

**Body**
```json
{ "topic": "AI in healthcare", "use_critic": true }
```

`use_critic: true` runs the Writer → Critic → Rewriter loop and scores the improvement.

**Returns** (status `201`)
```json
{
  "post": { ...PostOut },
  "score": { "original_score": 6.2, "final_score": 8.1, "improved": true }
}
```

**Errors:** `400` empty topic · `409` topic already exists · `502` AI generation failed

---

## Analytics

### `GET /api/analytics/summary`

Aggregate engagement metrics across all published posts.

**Returns:** totals — impressions, engagements, average engagement rate, count of analysed posts, last sync timestamp.

---

### `GET /api/analytics/trends`

Engagement time series for charting.

**Query params:** `days` (int, default `30`)

**Returns:** Per-day series — impressions, likes, comments, engagement.

---

### `GET /api/analytics/top-posts`

Top-performing posts ranked by a metric.

**Query params:** `metric` (`impressions` | `engagement` | `engagement_rate` | `comments`, default `impressions`) · `limit` (int, default `10`)

**Returns:** `PostOut[]` with attached metrics, sorted descending.

---

### `GET /api/analytics/monitoring`

Sync health report — last successful sync, failed syncs in the last 24 h, posts missing platform IDs, posts never synced, stale posts.

---

### `POST /api/analytics/sync-now`

Trigger an immediate analytics snapshot sync.

**Returns:** `{ "ok": true, "result": { ... } }`

---

## Content Intelligence

### `GET /api/intelligence`

Insights learned from the account's own post performance.

**Returns**
```json
{
  "best_hooks": [...],
  "best_ctas": [...],
  "best_lengths": [...],
  "top_posts": [...],
  "comments": { "questions": [...], "topics": [...] },
  "recommendations": [...]
}
```

---

### `POST /api/intelligence/recompute`

Force a full recomputation of the intelligence cycle.

**Returns:** `{ "ok": true, "result": { ... } }`

---

## Creatives

### `GET /api/posts/{post_id}/creatives`

List all generated creative variants for a post.

**Returns:** `CreativeOut[]`

---

### `POST /api/posts/{post_id}/creatives/generate`

Generate creative variants for a post.

**Query params:** `mode` (default `"all"`)

**Returns:** `CreativeOut[]` (status `201`)

---

### `POST /api/posts/{post_id}/creatives/{creative_id}/select`

Select a creative variant to attach to the post at publish time.

**Returns:** Selected `CreativeOut`

**Errors:** `404` if creative not found.

---

### `POST /api/creatives/{creative_id}/layout`

Change the layout of a creative.

**Body**
```json
{ "layout": "minimal" }
```

**Returns:** Updated `CreativeOut`

**Errors:** `400` invalid layout or creative not found.

---

## Reports

### `GET /api/reports`

List previously generated weekly reports.

**Query params:** `limit` (int, default `12`)

**Returns:** Array of weekly reports (newest first).

---

### `POST /api/reports/generate`

Generate a new weekly report covering the last 7 days.

**Returns** (status `201`): `{ "ok": true, "report_id": 42 }`

---

## Strategy

### `GET /api/strategy/playbook`

Get the current LinkedIn best-practices playbook (fetched from the web and cached).

**Returns**
```json
{
  "playbook": "...",
  "active": true,
  "last_refreshed": "2026-07-01T06:00:00Z",
  "age_days": 1,
  "source_count": 5,
  "sources": [...]
}
```

---

### `POST /api/strategy/refresh`

Force a fresh fetch of the playbook from the web.

**Returns:** `{ "ok": true, "result": { ... } }`

---

## Accounts

### `GET /api/accounts`

List all connected social accounts.

**Returns:** `AccountOut[]`

---

### `POST /api/accounts`

Add a LinkedIn account manually (for testing without OAuth).

**Body**
```json
{
  "account_name": "Jane Doe",
  "platform_user_id": "abc123",
  "access_token": "AQ..."
}
```

**Returns:** `AccountOut` (status `201`)

---

### `DELETE /api/accounts/{account_id}`

Remove an account.

**Returns:** `{ "deleted": account_id }`

---

### `GET /api/accounts/linkedin/authorize`

Get the LinkedIn OAuth authorization URL.

**Returns**
```json
{ "auth_url": "https://www.linkedin.com/oauth/v2/authorization?...", "configured": true }
```

---

### `GET /api/accounts/linkedin/callback`

OAuth redirect handler — exchanges the auth code for a token, saves the account, and redirects to the frontend.

**Query params:** `code`, `state`

**Redirects to:** `/profile?connected=1` on success · `/profile?error={name}` on failure

---

## Profile & Model Settings

### `GET /api/profile/models`

Proxy the OpenRouter model catalogue to the frontend.

**Returns:** OpenRouter model list JSON.

**Errors:** `502` if OpenRouter is unreachable.

---

### `GET /api/profile/settings`

Get the currently selected AI model.

**Returns:** `{ "model": "nvidia/llama-3.1-nemotron-ultra-253b-v1" }`

---

### `PUT /api/profile/settings`

Update the AI model used for content generation.

**Body**
```json
{ "model": "nvidia/llama-3.1-nemotron-ultra-253b-v1" }
```

**Returns:** `{ "model": "..." }`

**Errors:** `422` if model is empty.

---

## Data Models

### `PostOut`

| Field | Type |
|-------|------|
| `id` | int |
| `topic` | string |
| `platform` | string |
| `content` | string |
| `status` | `draft` \| `approved` \| `published` \| `rejected` \| `failed` |
| `created_at` | datetime |
| `scheduled_time` | datetime \| null |
| `published_time` | datetime \| null |
| `external_url` | string \| null |
| `error_message` | string \| null |
| `selected_creative_path` | string \| null |

### `AccountOut`

| Field | Type |
|-------|------|
| `id` | int |
| `platform` | string |
| `account_name` | string |
| `platform_user_id` | string |
| `profile_picture` | string \| null |
| `is_active` | bool |

### `CreativeOut`

| Field | Type |
|-------|------|
| `id` | int |
| `post_id` | int |
| `variant_id` | int |
| `layout` | string |
| `headline` | string |
| `caption` | string |
| `cta` | string |
| `image_query` | string |
| `image_url` | string \| null |
| `selected` | bool |
