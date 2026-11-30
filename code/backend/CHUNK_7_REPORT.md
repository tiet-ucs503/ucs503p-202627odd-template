## Chunk 7 Report — Hardening, Docs & Deployment Readiness

Summary: Completed the missing index, input bounds, production-secret guard,
comma-separated CORS, configurable upload storage, and final security/query
audit. Added a complete live-server smoke script and generated the final API
reference/OpenAPI artifacts for all 37 operations. Deployment packaging now
uses Python 3.12 with locked runtime dependencies, a non-root user, persistent
upload configuration, and documented managed-Postgres setup; nothing was deployed.

Files added/changed (relative to `code/backend/`, this chunk only):

- Added `alembic/versions/6cdd6af9d3af_complete_post_query_indexes.py`.
- Added `app/openapi.py`, `scripts/smoke_test.py`, `scripts/export_api_docs.py`.
- Added `tests/test_hardening.py`, `openapi.json`, `DEPLOYMENT.md`.
- Added `.dockerignore`, `.gitignore`, `CHUNK_7_REPORT.md`.
- Changed `app/config.py`, `app/main.py`, `app/models/post.py`.
- Changed `app/schemas/auth.py`, `app/schemas/post.py`, `app/schemas/follow.py`,
  `app/schemas/user.py`, `app/utils/file_upload.py`.
- Changed `app/services/auth_service.py`, `app/services/follow_service.py`.
- Changed `tests/conftest.py`, `tests/test_mvp_stability.py`.
- Changed `Dockerfile`, `docker-compose.yml`, `Procfile`, `.env.example`,
  `requirements.txt`.
- Changed `README.md`, `API_DOCUMENTATION.md`, `CODEX_WORKFLOW_RECONCILIATION.md`.

Migrations: generated `6cdd6af9d3af_complete_post_query_indexes` using
`uv run alembic revision --autogenerate -m "complete post query indexes"`,
reviewed and applied to dev **yes** / test **yes**. It adds only
`posts(destination_id, created_at)`, the sole missing required index. The
existing user/time index is now also declared in model metadata so future
migration generation does not propose dropping it. All six required indexes
verified on both persistent dev and test databases, both at `6cdd6af9d3af`.
Fresh databases migrate through the entire history; `alembic check` detects no
new upgrade operations. No existing migration edited.

Endpoints added/changed:

- No new paths or methods. All 37 existing API operations and the static upload
  mount remain in place with compatible response shapes/auth requirements.
- `POST /api/posts`: content 1–2000 characters; trimmed destination name 1–255;
  optional nullable image URL up to 500. Invalid bounds return 422.
- `POST /api/uploads/images`: JPEG/PNG/WebP/GIF accepted, maximum 5 MiB; invalid
  type/size returns 400. UUID URLs and public retrieval remain unchanged.
- `POST /api/auth/register`: username/email validation retained; full name
  capped at 255 and password capped at 72 UTF-8 bytes to fit bcrypt. Duplicate
  username/email races return the existing 400 contract.
- `POST /api/auth/login`: malformed bcrypt inputs cannot cause ValueError-based
  server failures; invalid credentials remain 401.
- `PATCH /api/users/me`: full name capped at the database's 255 characters;
  existing nullable/ownership rules preserved.
- `POST /api/follows`: concurrent duplicates return 400 and roll back their
  pending notification; opposite-direction follows can both complete. No
  recipient-row locking is required; database uniqueness arbitrates duplicates.
- Post/follow response timestamps are normalized to UTC, matching the existing
  contract and the comment/notification responses.
- OpenAPI now explicitly documents optional-auth anonymous access and actual
  service error responses; these metadata changes do not alter route behavior.

Decisions made:

- Production import/startup (`DEBUG=false`) refuses empty/whitespace/default
  `JWT_SECRET=change-me`; debug development may use the placeholder. Tests
  generate a throwaway JWT secret before importing the app and never depend on
  or expose the development secret. Settings validation hides input values.
- `FRONTEND_ORIGIN` is split on commas, trimmed, and deduplicated. Explicit
  origins are used with credentials, documented alongside the official
  [FastAPI CORS guidance](https://fastapi.tiangolo.com/tutorial/cors/).
- `UPLOAD_DIR` defaults to backend `uploads/`; relative overrides resolve
  against the backend folder. Files remain under `images/` and URLs still use
  `/uploads/images/`. Docker defaults to `/app/uploads`, writable by UID 10001.
- Retained MIME-based upload checks and bounded reads; image bytes are not
  decoded, matching existing behavior. GIF adds a normalized `.gif` extension.
- Enforced database field bounds to return validation errors instead of storage
  failures. Registration's bcrypt byte limit is explicit; login keeps its
  existing minimum-input/credential status behavior.
- `scripts/export_api_docs.py` calls `app.openapi()` and writes both human and
  machine contracts, including request/response JSON, all statuses, auth,
  pagination and examples. Static uploads are documented separately because
  StaticFiles is not an OpenAPI operation.
- Exported `requirements.txt` from uv.lock without dev dependencies; dependency
  versions were not independently upgraded. Docker now uses Python 3.12 and
  explicit runtime COPY paths, excluding private env files, development
  environments, uploads, tests and unrelated legacy files.
- PostgreSQL Compose remains local-only, now bound to localhost with a health
  check. Procfile/Docker migrate before serving and support PORT default 8000.
- Local verification uses randomly named disposable PostgreSQL databases,
  throwaway secrets and isolated upload storage. No development database data
  or pre-existing user uploads were truncated/deleted. Smoke verification
  containers, named volumes, env files and disposable databases were removed.
- The smoke script creates three unique accounts and one image on a persistent
  target, cleaning up its own posts/follows. Account/image deletion endpoints
  remain out of scope; this behavior is documented. No live geocoding or
  backfill was run; no hosted resources were provisioned.
- Backend-only edit scope preserved. Final workflow section 4/5 corrections
  remain in backend reconciliation; root workflow and frontend are untouched.
  No commits, pushes, or branch changes.

Tests:

- Full final suite from a newly created, empty PostgreSQL database:
  `python -m pytest tests/ -q --tb=short` under the uv environment, with
  `TEST_DATABASE_URL`, `DEBUG=false`, and geocoding disabled — **243 passed,
  0 failed, 0 skipped**, one existing Starlette/httpx deprecation warning.
- All non-register/login mutating API operations tested without auth and
  confirmed 401. Startup subprocesses reject missing, empty, whitespace and
  default production secrets; debug exception and valid configuration verified.
- Post/database field boundaries, registration/email/password validation,
  exact 2000-character content acceptance, GIF upload/download, oversized and
  unsupported upload rejection verified. Oversized login input does not crash.
- Profile editing stays scoped to current user, even with a forged ID field;
  existing post/comment/notification permission tests remain green.
- Concurrent registration/follow duplicates preserve existing 400 responses;
  concurrent reciprocal follows both return 201, with correct notifications.
- All required indexes verified. Query regressions cover feed, profile posts,
  destination posts, saved, comments, notifications, follower/following lists,
  including authenticated followers with constant SQL for one versus twenty.
- `alembic check` on the freshly migrated database — no upgrade operations.
  Repeated `upgrade head` clean on persistent dev/test; index-only migration
  head verified on both.
- `scripts/smoke_test.py` passed against a real localhost uvicorn server with
  production secret checks, a fresh database and temporary uploads.
- Final image `travelsphere-backend:chunk7-final` builds successfully. Smoke
  passed again against the final non-root container using a fresh database;
  access-log coverage verified **all 37 API operations plus static upload GET**.
- Final container `/openapi.json` equals exported `openapi.json` exactly.
  Multiple configured CORS origins allowed; an unlisted origin rejected.
  Non-root UID 10001 and env/venv exclusions verified; `pip check` passes.
  Uploaded image survived container restart with the named volume attached.
- `docker compose config -q` — passed. No containers or databases deployed to
  hosting; verification ran only on localhost and was cleaned up.
- Tracked backend text audit found no embedded database credentials/private
  key blocks outside documented example configuration; secret values were not
  printed. Private `.env` excluded from image and unchanged.
- `git diff --check` — passed.

Definition of Done:

- [x] Index migration applied; no N+1 in the audited list endpoints.
- [x] Limits and security checks verified by tests.
- [x] Smoke script passes.
- [x] `API_DOCUMENTATION.md` and `openapi.json` match the final API.
- [x] `DEPLOYMENT.md` written; `.env.example` complete.

Frontend notes: use the final API reference and OpenAPI export. Content is
limited to 2000 characters, GIF uploads are supported, and registration limits
passwords to 72 UTF-8 bytes; field names, existing list shapes, and auth
semantics remain compatible. Configure deployed frontend origins and persistent
UPLOAD_DIR before hosting, and supply a non-default JWT secret with debug off.
The deployment guide includes migration/start commands and post-deploy checks.
No deployment was performed; changes remain in the working tree for review.

All chunks complete.
