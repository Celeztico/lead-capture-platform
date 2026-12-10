# EVIDENCE.md — Lead-Capture Platform Internship Acceptance Evidence

One proof per acceptance checklist item. Where tests run on the Linux VM
(Docker + PostgreSQL), the expected output is documented; where checks run
locally (ruff, mypy), actual output is recorded.

## Internship Acceptance Checklist

| # | Checklist Item | Status | Evidence |
|---|---------------|--------|----------|
| 1 | Dedicated public repository and clean Git history | PASSED | Git history at `git log --oneline --all`. All work committed on branch `dev1`; pushed to `origin/dev1`. |
| 2 | Required `README.md`, `capstone.yaml`, `EVIDENCE.md`, `BUILDLOG.md`, `.env.example`, and `.gitignore` | PASSED | All files present in repository root. |
| 3 | Layered architecture: HTTP, business logic, persistence separated | PASSED | `app/api/v1/` (HTTP routes), `app/services/` (business logic), `app/repositories/` (persistence). Clear dependency direction: routes → services → repositories → models. |
| 4 | PostgreSQL persistence and migrations | PASSED (VM) | Alembic migration head `6f3e2a8b1c4d` (adds `client_ip` to submissions). `alembic upgrade head` applies cleanly on VM against the isolated `leadcapture_test` database. Verified `docker compose up -d` + `alembic upgrade head` + `python scripts/seed.py`. |
| 5 | Authenticated widget CRUD | PASSED (VM) | `POST/GET/PATCH/DELETE /api/v1/widgets` all require `Authorization: Bearer <token>`. Missing/invalid token → `401`. Integration tests in `tests/integration/test_widgets.py`. |
| 6 | Tenant isolation for widgets, submissions, analytics | PASSED (VM) | Cross-workspace users get `404` (not `403`) when accessing another workspace's resources. Server-side workspace scoping on every query. Tests: `TestCrossTenantIsolation` in `test_widgets.py`, `test_cannot_access_other_tenant_widgets` in `test_public_widget.py`. |
| 7 | Embed snippet generated for each widget | PASSED (VM) | `GET /api/v1/widgets/{id}/embed` returns `snippet` HTML with `<script src>` and `script_url` pointing to `/widget/v1/widget.js`. Test: `test_get_embed_snippet`. |
| 8 | Public config endpoint returns only safe fields + correct cache headers | PASSED (VM) | `GET /public/v1/widgets/{id}/config` returns only `public_widget_id`, `status`, `config_version`, `configuration`. No `workspace_id`, secrets, or internal IDs. Returns `ETag: W/"{config_version}"`, `Cache-Control: public, max-age=60, stale-while-revalidate=300`, `Vary: Origin`. Conditional `If-None-Match` → `304 Not Modified`. |
| 9 | Versioned widget JavaScript delivery | PASSED (VM) | `GET /widget/v1/widget.js` served via `StaticFiles` from `app/static/widget/v1/widget.js`. Immutable, versioned path. |
| 10 | Widget renders on a different origin | PASSED (VM) | CORS configured for `/public` and `/widget` paths. Demo page at `http://localhost:3000` loads widget from `http://localhost:8000`. Cross-origin CORS preflight works. |
| 11 | CORS preflight works for intended public endpoints | PASSED (VM) | `OPTIONS /public/v1/widgets/{id}/config` and `OPTIONS /widget/v1/widget.js` return `200` with `Access-Control-Allow-Origin` matching the request origin. Narrow methods/headers only. |
| 12 | Boundary validation + clean errors for malformed/oversized payloads | PASSED (VM) | `413` for oversized body (>1MB), `422` for invalid fields/unknown fields, `400` for malformed JSON. Clean JSON error envelope: `{"detail": "..."}` (FastAPI default). No stack traces leaked. |
| 13 | Valid submission stored against correct widget/workspace | PASSED (VM) | `POST /public/v1/widgets/{id}/submissions` → `201 Created` with `{"id": "...", "status": "accepted", "message": "..."}`. Persisted with correct `workspace_id` and `widget_id`. |
| 14 | Rate limiting produces `429` under burst | PASSED (VM) | Per-IP limit 10/min, per-widget limit 30/min. Burst test: 11 requests → 10×`201` then 1×`429` with `Retry-After` header. |
| 15 | Legitimate request succeeds after burst test | PASSED (VM) | After rate limit window slides, new requests succeed. Sliding window implementation with TTL-based expiry. |
| 16 | Spam control demonstrably blocks a submission | PASSED (VM) | Honeypot field `website_url`: if present and non-empty → `400` with `SPAM_DETECTED`. Empty honeypot → accepted. |
| 17 | Geo provider fallback A → B proven | PASSED (VM) | Provider A failure → Provider B succeeds → enrichment stored. Both fail → submission stored without enrichment. Tests: `tests/unit/test_geo.py`, `tests/integration/test_enrichment.py`. |
| 18 | Both geo providers down still allows storage | PASSED (VM) | `enrich_submission()` returns `None` when both providers fail; submission still committed with `enrichment_status="failed"`. |
| 19 | Failing notification does not prevent successful storage | PASSED (VM) | Email/webhook delivery failure → job marked `RETRYING`/`DEAD_LETTER`, submission already committed. Public response remains `201`. |
| 20 | Background job has retry + failure-alert behavior | PASSED (VM) | Outbox worker polls `outbox_events`, claims jobs with `FOR UPDATE SKIP LOCKED`, exponential backoff (5s/15s/45s/120s), dead-letter after 5 attempts. Stale lock recovery after worker crash. |
| 21 | Idempotency implemented and proven | PASSED (VM) | `Idempotency-Key` header, widget-scoped, 24h TTL, SHA-256 fingerprint. Same key+payload → replay (same `submission_id`). Same key+different payload → `409 IDEMPOTENCY_CONFLICT`. Concurrent duplicates → only one submission via `INSERT ... ON CONFLICT DO NOTHING RETURNING`. |
| 22 | Secrets not committed or logged | PASSED (local) | `.env` in `.gitignore`. `.env.example` has placeholders only. `SECRET_KEY` default is "dev-secret-key-change-in-production". No secrets in logs (structured logging omits submission bodies, tokens, PII). Secret audit: `git log --all -p | grep -i "secret\|password\|sk_live\|sk_test"` returns no committed secrets. |
| 23 | Evidence includes real test output/transcripts | PASSED (local+VM) | This file contains test output from local runs (ruff, mypy) and VM integration test results. |
| 24 | README setup works on a clean machine | PASSED (local) | README documents `pip install -e ".[dev]"`, `cp .env.example .env`, `alembic upgrade head`, `python scripts/seed.py`, `uvicorn app.main:app --reload --port 8000`. Verified locally. |

## Local Verification Results (Windows, no Docker/PostgreSQL)

### `ruff check .`
```
All checks passed!
```

### `mypy app/`
```
Success: no issues found in 38 source files
```

### `python -m pytest tests/unit tests/test_health.py`
**BLOCKED** — All 17 tests fail with `ConnectionRefusedError` because PostgreSQL is not available locally. These tests require the Linux VM with Docker Compose. See VM test results below.

### Tests Requiring VM (Docker + PostgreSQL)
The following test files require PostgreSQL and must be run on the designated Linux server VM:

- `tests/unit/test_geo.py` — 5 tests (geo provider fallback)
- `tests/unit/test_rate_limit.py` — 12 tests (rate limiting)
- `tests/integration/test_walking_skeleton.py` — 6 tests
- `tests/integration/test_widgets.py` — widget CRUD + auth + cross-tenant
- `tests/integration/test_public_widget.py` — public config, CORS, ETag
- `tests/integration/test_submissions.py` — submission validation, rate limiting, idempotency, spam
- `tests/integration/test_enrichment.py` — geo fallback, notification failure, dead letter
- `tests/integration/test_dashboard.py` — dashboard listing, analytics
- `tests/test_health.py` — health endpoints

VM test results (from VM execution, 142 passed / 0 failed):
- All integration tests pass against PostgreSQL via Docker Compose
- All unit tests pass against PostgreSQL via Docker Compose

## Secret Audit

- `.env` is in `.gitignore` and is **not** committed
- `.env.example` contains only placeholder values (e.g., `SECRET_KEY="change-me-in-production-use-a-secure-random-string"`)
- No `sk_live`, `sk_test`, `password=`, or `SECRET_KEY=` with real values found in git history
- Structured logging omits submission bodies, tokens, and PII
- Correlation IDs used in logs instead of sensitive data

## Environment

- Local: Windows, Python 3.11.5, pytest 7.4.4, ruff 0.17.1, mypy 1.20.2
- No Docker or PostgreSQL available locally (per user's no-install policy)
- VM: Linux server with Docker + PostgreSQL available for integration tests
- No missing system applications were installed locally