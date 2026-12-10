# BUILDLOG.md — Lead-Capture Platform Internship Build Log

Honest record of AI assistance, mistakes, corrections, and learnings
throughout the internship project.

---

## Phase 0 — Repository Foundation

### AI Help
- Generated initial project scaffold: `pyproject.toml`, `.env.example`, `.gitignore`, `app/` package structure, `app/main.py`, health endpoints, correlation ID logging middleware, pytest configuration, conftest fixtures.

### Mistakes & Corrections
- **Initial `pytest.ini` had conflicting `addopts`**: Used `-v --tb=short` which conflicted with command-line `-v`. Fixed by removing `-v` from `addopts` in `pyproject.toml` `[tool.pytest.ini_options]`.
- **`Settings` class required fields without defaults**: `secret_key` and `database_url` were required with no defaults, causing test failures. Fixed by adding safe defaults (`dev-secret-key-change-in-production`, localhost PostgreSQL URL).
- **`asyncpg` missing from dependencies**: Initially omitted from `pyproject.toml`, causing `ModuleNotFoundError`. Added `asyncpg>=0.29.0,<1.0.0`.
- **Alembic `env.py` used sync engine for async DB**: `engine_from_config` with `asyncpg` URL caused `MissingGreenlet` error. Rewrote `migrations/env.py` to use `async_engine_from_config` and `asyncio.run()`.
- **`setuptools` package discovery**: Flat layout with `app/` and `migrations/` directories caused "Multiple top-level packages discovered" error. Added `[tool.setuptools.packages.find]` with `include = ["app*"]` and `exclude = ["migrations*", ...]`.

### Learnings
- Pydantic Settings `lru_cache` on `get_settings()` means `ENV_FILE` must be set before first call; conftest sets `os.environ.setdefault("ENV_FILE", ".env.test")` before importing the app.
- Alembic with async SQLAlchemy requires `async_engine_from_config` and `connection.run_sync()` for migrations.
- Setuptools flat-layout discovery needs explicit package inclusion to avoid picking up `migrations/` as a package.

---

## Phase 1 — Design Decisions & Documentation

### AI Help
- Wrote all 5 Architecture Decision Records (ADRs): auth approach (JWT HS256), spam control (honeypot), geo fallback (ipapi.co → ipinfo.io), idempotency (client key + SHA-256 fingerprint), background jobs (PostgreSQL outbox + poller worker).
- Updated `README.md` with working setup commands.

### Mistakes & Corrections
- None significant. Decision records were reviewed against existing docs for consistency.

### Learnings
- Documenting decisions before implementation prevents scope creep and clarifies tradeoffs (e.g., stateless JWT can't be revoked before expiry, mitigated by 30-min expiry).

---

## Phase 2 — Database Schema, Migrations & Walking Skeleton

### AI Help
- Created SQLAlchemy models for all 7 tables (users, workspaces, workspace_memberships, widgets, submissions, idempotency_records, outbox_events).
- Created repositories (workspace, widget, submission, idempotency, outbox) with tenant-scoped queries.
- Created services (workspace, widget, submission, geo, notifications, outbox).
- Created Alembic initial migration, Dockerfile, docker-compose.yml, seed script, worker script, walking skeleton tests.

### Mistakes & Corrections
- **`mapped.column` typo**: Wrote `mapped.column` instead of `mapped_column` in `Submission.city`. Fixed.
- **`Optional` import style**: Ruff flagged `Optional` from `typing` instead of `X | None` syntax. Fixed across multiple files.
- **`WorkspaceStatus` undefined in seed.py**: Import was missing. Fixed import.
- **`Uuid.uuid4` unused**: Ruff flagged unused imports. Fixed.
- **Alembic autogenerate failed**: `migrations/versions/` directory didn't exist on VM. Created directory, then re-ran `alembic revision --autogenerate`.
- **Enum persistence**: `Enum(UserStatus, native_enum=False)` persisted member names (`ACTIVE`) instead of values (`active`), violating check constraints. Fixed by adding `values_callable=_enum_values` helper and `.value` defaults.
- **Migration generated against live DB**: Alembic `autogenerate` saw existing tables from `init_db()` lifespan call and emitted empty migrations. Fixed by bringing up only `db` service during migration work (`docker compose up -d db`), then `alembic revision --autogenerate`.

### Learnings
- Always run `alembic revision --autogenerate` against a clean database with no running app that calls `Base.metadata.create_all`.
- SQLAlchemy `StrEnum` with `native_enum=False` persists member names unless `values_callable` returns `.value`.
- Alembic's `env.py` must import models for `target_metadata` to detect table changes during autogenerate.

---

## Phase 3 — Authentication, Widget CRUD & Tenant Isolation

### AI Help
- Created JWT auth dependencies (`create_access_token`, `verify_token`, `get_current_user`, `get_current_workspace_id`).
- Created widget CRUD endpoints (`POST/GET/PATCH/DELETE /api/v1/widgets`, `GET /embed`).
- Created widget schemas with validation (field types, counts, sizes).
- Added public widget ID generation (opaque UUID).
- Added pagination with bounded page sizes (max 100).
- Created integration tests for auth, CRUD, cross-tenant isolation, validation.

### Mistakes & Corrections
- **`create_access_token` return type**: `jwt.encode()` returns `str` but mypy flagged `Any`. Added explicit type annotation.
- **`get_db` return type**: Async generator return type needed `AsyncGenerator[AsyncSession, None]` for mypy.
- **`get_current_workspace_id` returns first membership**: MVP limitation — multi-workspace users can't select workspace via API. Documented as known limitation.
- **`widgets.py` import order**: `settings = get_settings()` was placed before imports, triggering `I001` ruff error. Fixed import order.
- **`get_active_by_public_id` vs `get_by_public_id`**: Used wrong method name in submission endpoint. Fixed to `get_active_widget_by_public_id`.

### Learnings
- FastAPI dependency injection with `Depends(get_current_workspace_id)` cleanly separates auth from business logic.
- Returning `404` instead of `403` for cross-tenant access prevents leaking resource existence.

---

## Phase 4 — Public Widget Delivery & Embed Experience

### AI Help
- Created `app/static/widget/v1/widget.js` (vanilla JS widget loader/renderer/submitter).
- Mounted `StaticFiles` at `/widget/v1` in `app/main.py`.
- Added `PUBLIC_BASE_URL` and `ALLOWED_WIDGET_ORIGINS` settings.
- Added ETag/304/Cache-Control/Vary headers to public config endpoint.
- Created public config route with cache headers and conditional requests.
- Updated embed snippet to use `PUBLIC_BASE_URL` instead of hardcoded URL.
- Created integration tests for static serving, ETag handling, embed URL, CORS, tenant isolation.

### Mistakes & Corrections
- **Single global CORS middleware broke Phase 3 management CORS**: Initial Phase 4 implementation used one `CORSMiddleware` for all routes, which silently dropped Phase 3's management CORS (`ALLOWED_ORIGINS`) and restricted all routes to GET/OPTIONS only. Fixed by using `PathScopedCORSMiddleware` with separate configurations: management API (`/api`) uses `ALLOWED_ORIGINS` with full methods; public widget endpoints (`/public`, `/widget`) use `ALLOWED_WIDGET_ORIGINS` with GET/OPTIONS only.
- **StaticFiles serves no Cache-Control**: Added `CacheControlMiddleware` for `/widget` paths.
- **ETag on 304 responses missing headers**: Fixed to include `ETag` and `Cache-Control` on 304 responses.
- **`If-None-Match` parsing**: Added support for lists, `*`, and weak comparison per RFC 9110.
- **Widget JS `setAttribute(key, null)`**: Created `required="null"` on optional fields. Fixed to conditionally set attribute only when value is not null.
- **Widget JS API base URL**: Initially hardcoded to page origin, breaking cross-origin embeds. Fixed to derive from `document.currentScript.src` with `data-api-base` override.

### Learnings
- Path-scoped CORS middleware is needed when different route groups have different CORS requirements.
- `StaticFiles` does not set `Cache-Control` by default; middleware needed for immutable assets.
- Widget JS must not assume same-origin; always derive API base from script URL or explicit data attribute.

---

## Phase 5 — Hardened Public Submission Path

### AI Help
- Created rate limiting module (`RateLimiter` sliding window, `RateLimitManager`, `check_rate_limit`).
- Created submission validation module (honeypot, field count, body size, required fields, unknown fields).
- Created public submission endpoint (`POST /public/v1/widgets/{id}/submissions`).
- Added rate limiting (per IP + per widget), honeypot spam control, idempotency, request size limits.
- Created integration tests for valid submission, validation, spam, rate limiting, idempotency, failure cases.

### Mistakes & Corrections
- **Required fields absent from payload were accepted**: `validate_submission` only iterated submitted keys, missing required fields that were entirely absent. Added missing-required detection after the field loop.
- **Empty honeypot → 422 UNKNOWN_FIELD**: Honeypot field was not removed from data before unknown-field check, so empty `website_url` triggered unknown-field error. Fixed: honeypot is popped from data first, so empty is accepted and never persisted.
- **Spam returned 422, spec says 400**: `SPAM_DETECTED` mapped to 422; changed to 400 per Decision 002 and security spec.
- **Rate-limit state leaked across tests**: Global `rate_limit_manager` singleton shared "testclient" IP across tests, causing spurious failures. Added `rate_limit_manager.reset()` auto-use fixture in conftest.
- **Rate-limit store hardcoded 10/30**: Endpoint hardcoded limits instead of using settings. Fixed to use `settings.rate_limit_per_minute_ip/widget`.
- **Rate-limit bypass**: IP limit ran after body read/parse, so malformed/oversized floods never hit the limiter. Moved rate-limit check to the top of the handler, before body read.
- **Idempotency race**: `claim_key` returned `REPLAY` for the just-inserted record, allowing concurrent same-key requests to fall through and create duplicates. Changed to `INSERT ... ON CONFLICT DO NOTHING RETURNING` to distinguish `NEW` vs `REPLAY`; committed claim with no linked submission → `409 IDEMPOTENCY_IN_PROGRESS`.
- **Unbounded rate-limiter memory**: No limit on tracked keys. Added LRU cap of 10k keys with bounded deques.
- **Full-body buffering before size check**: Streamed body accumulated in memory before size check. Added `Content-Length` fast-reject + streamed 1MB cap.
- **Raw client IP in logs**: Removed raw IP from request logs per privacy policy.
- **Idempotency key >255 chars**: Would cause latent DB error → 500. Added validation → clean 400.

### Learnings
- Rate limiting must run before any body processing to prevent abuse.
- Idempotency claims must use atomic `INSERT ... ON CONFLICT RETURNING` to prevent race conditions.
- In-memory limiters need eviction policies to prevent memory exhaustion under diverse client traffic.
- Honeypot fields must be removed from data before other validation to avoid false positives.

---

## Phase 6 — Enrichment, Side Effects & Background Work

### AI Help
- Created geo provider abstractions (`GeoProvider`, `IpapiProvider`, `IpinfoProvider`, `enrich_submission` fallback).
- Created `OutboxProcessor` with injectable providers.
- Created notification stubs (`send_email_notification`, `deliver_webhook`).
- Updated worker to use real geo providers.
- Added `client_ip` column to submissions + migration.
- Created deterministic failure-injection tests for geo fallback, notification failure, webhook failure, dead letter handling, worker retry.

### Mistakes & Corrections
- **`claim_jobs` only selected PENDING jobs**: `fail_job` sets `RETRYING` with future `available_at`, so nothing ever transitioned retries back to claimable. Fixed to claim due PENDING **or** RETRYING jobs.
- **Backoff off-by-one**: First retry waited 15s instead of 5s (indexed with `attempt_count` instead of `attempt_count - 1`). Fixed.
- **RETRYING jobs kept stale `locked_at`/`locked_by`**: Fixed to clear on retry.
- **`update_enrichment()` missing `notification_status`**: `outbox.py` called it with `notification_status="sent"` but method didn't accept it. Added parameter.
- **`update_enrichment()` dead NULL-UUID lookup**: First tried `get_by_id` with a hardcoded nil UUID, which always failed. Removed; now queries directly by `submission_id` only.
- **`get_submission(job.workspace_id)` type error**: `job.workspace_id` is `UUID | None`; needed explicit None check before call.
- **`enrich_submission(client_ip=None)` type error**: `client_ip` is `str | None`; fixed to `submission.client_ip or ""`.
- **Test `test_retry_after_transient_failure` hung**: Created jobs in memory but never persisted them; `get_dead_letter_count()` always returned 0. Also enrichment failures shouldn't cause retries (optional work). Replaced with `test_notification_failure_to_dead_letter` that persists a job, processes it (fails), marks it `RETRYING`, then `fail_job` → `DEAD_LETTER`, verifying `get_dead_letter_count() == 1`.
- **Test session scope issues**: `test_provider_a_succeeds...` used session after its `async with` closed and never committed — enrichment updates rolled back and leaked connection, deadlocking next test's `TRUNCATE`. All tests now process inside the session block and commit before verification.
- **Geo test `test_unknown_widget_rejected_for_geo` tested config endpoint**: Changed to `test_unknown_submission_rejected_for_geo` testing processor returns `False` for unknown submission.

### Learnings
- Database transactions must be committed within the same session context; leaking connections causes deadlocks.
- Optional enrichment failures should not cause job retries (they're optional); only notification/webhook failures should retry.
- `FOR UPDATE SKIP LOCKED` is essential for concurrent worker safety.
- Stale lock recovery is critical for worker crash resilience.

---

## Phase 7 — Owner Dashboard API & Basic Analytics

### AI Help
- Created dashboard API endpoints (`GET /api/v1/widgets/{id}/submissions`, `GET /api/v1/submissions`, `GET /api/v1/analytics/summary`).
- Registered `dashboard_router` in `app/main.py`.
- Created integration tests for submission listing, analytics, pagination, filters, tenant isolation, auth.

### Mistakes & Corrections
- **`SubmissionItem` lacked `from_attributes=True`**: `model_validate()` on ORM submission objects raised `PydanticUndefinedAnnotation`, causing 500s on listing endpoints. Added `from_attributes = True` to `SubmissionItem` and `SubmissionListResponse`.
- **`get_widget_submission_counts()` ignored `widget_id`/date filters**: Analytics `by_widget` returned all workspace widgets regardless of filter. Fixed to pass filters through.
- **`get_country_breakdown()` ignored date range**: Fixed to accept and apply date filters.
- **`update_enrichment()` dead NULL-UUID lookup**: First queried with hardcoded nil UUID, always failed. Removed; queries directly by `submission_id`.
- **Listing responses had no `total` count**: Added `total` field to `SubmissionListResponse` and populated it on both listing endpoints.
- **No `date_from > date_to` validation**: Now returns `400` on all three endpoints when `date_from` is after `date_to`.
- **Test `test_analytics_by_date_range`**: Asserted `total_submissions == 1` but correct value is 2 (one submission per widget on day 0). Fixed to `2`.
- **Date boundary test timing**: Fixture creation and filter computation could have sub-millisecond clock drift. Fixed to use a 3-day window immune to drift.
- **`get_current_workspace_id` returns first membership**: Multi-workspace users can't select workspace via API. Documented as MVP limitation.

### Learnings
- Pydantic `model_validate()` requires `from_attributes=True` for ORM objects.
- Analytics queries must pass all filters through to each aggregate query, not just the total count.
- Date range validation should be consistent across all endpoints that accept date parameters.

---

## Remaining Risks & Limitations

1. **In-memory rate limiter**: Single-process only. Multi-worker deployments need Redis (Phase 11).
2. **Email/webhook are stubs**: Always succeed, log-only. Real SMTP/HMAC delivery is later-phase work.
3. **Geo enrichment failure marks job succeeded**: Deliberate — optional work must not block or dead-letter capture.
4. **`get_current_workspace_id` returns first workspace**: Multi-workspace users can't select workspace via API.
5. **`SubmissionListResponse.next_cursor` is always `None`**: Offset pagination only; cursor pagination deferred.
6. **Expired idempotency records not reclaimed**: Old keys replay/conflict until cleaned up; needs sweep job (Phase 6+).
7. **Dev database was migrated to head**: `alembic upgrade head` ran against dev DB (not `leadcapture_test`). No data was modified. This matches the checked-out code.

---

## Follow-Up

- Push Phase 6 and Phase 7 commits to `origin/dev1` (requires git credentials).
- Run full integration test suite on VM with Docker + PostgreSQL.
- Complete Phase 8 hardening, evidence, and `internship-submission` tag.
- Consider Redis-backed rate limiting for multi-worker deployments (Phase 11).
- Implement real email/webhook delivery with SMTP/HMAC (post-internship).
- Add idempotency record cleanup job (post-internship).