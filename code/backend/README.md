# TravelSphere backend

TravelSphere is a FastAPI/PostgreSQL travel social platform: profiles, destination
posts, follows/feed, likes, saved posts, comments, and polling notifications.
All **37 API endpoints** in the post-MVP workflow are implemented. Routers handle
HTTP validation, services enforce business rules, and SQLAlchemy persists data.

- [Final API reference](API_DOCUMENTATION.md)
- [OpenAPI schema](openapi.json)
- [Deployment guide](DEPLOYMENT.md)
- [Workflow](../../CODEX_WORKFLOW.md) and [backend contract reconciliation](CODEX_WORKFLOW_RECONCILIATION.md)

## Set up and run

Requires Python 3.12+, uv, and PostgreSQL. Run from `code/backend/`:

```bash
uv sync --group dev
cp .env.example .env
docker compose up -d postgres
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Compose provides local Postgres 16 at localhost:5432 with database/user/password
`travelsphere`. If you already run PostgreSQL, skip Compose and use its
credentials in `.env`; do not start a second service on the same port. Existing
Alembic migrations are immutable. New schema changes require a new migration.
Interactive API docs are at `http://localhost:8000/docs`, health at `/api/health`.

## Configuration

Settings load `.env` from the backend working directory; environment values take
precedence. Percent-encode special characters in database URL passwords.

| Variable | Default / purpose |
| --- | --- |
| `DATABASE_URL` | Required SQLAlchemy URL: `postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE` |
| `TEST_DATABASE_URL` | Optional disposable test database; defaults to the dev server/credentials with database `travelsphere_test` |
| `JWT_SECRET` | `change-me` for debug development only; empty/default rejected when DEBUG=false |
| `JWT_EXPIRE_MINUTES` | 10080 (seven days) |
| `DEBUG` | false; `.env.example` enables local debug; production must set false |
| `APP_NAME` | `TravelSphere` |
| `FRONTEND_ORIGIN` | `http://localhost:5173`; comma-separated explicit origins accepted |
| `UPLOAD_DIR` | Backend `uploads/`; relative overrides resolve against backend directory |
| `MAP_API_ENABLED` | true; tests force false and mock external HTTP |
| `MAP_API_URL` | `https://nominatim.openstreetmap.org/search` |
| `MAP_API_USER_AGENT` | `TravelSphere/0.1 (travel destination enrichment)` |
| `PORT` | Docker/Procfile port, default 8000; local uvicorn CLI defaults to 8000 |

Use a generated random JWT secret for production and keep `.env` out of source
control. Settings errors hide input values. CORS origins include scheme/port,
without URL paths. Uploaded images are stored in `UPLOAD_DIR/images` and served
at `/uploads/images/<uuid>.<extension>`; the frontend prefixes the backend
origin. JPEG/PNG/WebP/GIF uploads are MIME-checked and limited to 5 MiB; image
bytes are not decoded. Persistent storage is required across hosted restarts.

## Auth and contracts

Register, log in, and send `Authorization: Bearer <access_token>`. Passwords use
bcrypt; registration accepts at least eight characters and at most 72 UTF-8
bytes. JWTs use HS256 with username subject/expiry. Logout is stateless: the
client discards its token. Protected mutations and notification/saved routes
require auth. Ownership is checked server-side for profile edits, post/comment
deletion, and notification read actions.

User search/profile/posts/follow lists, post list/detail, destination posts and
travelers support optional auth: no header is anonymous; a valid token enables
viewer flags; any present invalid header returns 401. Public comment/destination
reads do not inspect tokens. Existing list arrays remain arrays; feed/profile/
saved/comment/notification lists use their documented envelopes. New fields are
additive. Post content is capped at 2000 characters, comments are trimmed to
1–500, and timestamps are UTC ISO 8601.

## Tests and local smoke

```bash
PYTHONPATH=. DEBUG=false uv run pytest tests/ -q
```

Conftest selects the disposable test database **before importing the app**,
creates it from `template0` if missing, applies migrations, and generates a
throwaway test JWT secret. Test database names must end in `_test` and differ
from the dev name; cleanup checks `current_database()` before truncating only
that database. PostgreSQL needs CREATEDB only for first creation; otherwise
provision the test DB once using your local administrator. Data in the selected
test database is removed before/after each test; do not share it with real data
or concurrent suites. Tests use temporary uploads, force geocoding off by
default, and block real external HTTP transports. Provider/backfill tests mock
HTTP and clocks. Query regressions cover every nested list family.

Against an already running local/staging server:

```bash
PYTHONPATH=. uv run python scripts/smoke_test.py --base-url http://127.0.0.1:8000
```

The script exercises the full API journey with three unique test accounts,
including uploads and deletion propagation, then cleans up its own posts/follows.
Accounts and the image remain on persistent servers because those deletion
endpoints are out of scope. Workflow verification uses a fresh disposable
PostgreSQL database and temporary uploads instead; development data is preserved.
Set MAP_API_ENABLED=false on the verification server to avoid live geocoding.
If uv's default cache is read-only, set UV_CACHE_DIR to a writable directory.

## Regenerate frontend/deployment artifacts

```bash
PYTHONPATH=. uv run python scripts/export_api_docs.py
uv export --frozen --no-dev --no-emit-project --no-hashes \
  --format requirements-txt --output-file requirements.txt
```

The first command calls `app.openapi()` and regenerates both the human reference
and `openapi.json`, including optional auth, service errors, limits and examples.
It does not query the DB or geocoder. The second exports locked runtime packages
for pip/Docker; uv.lock remains authoritative. Docker uses Python 3.12, runs as
a non-root user, and excludes local secrets/uploads. See DEPLOYMENT.md for
managed Postgres, migration/start commands, CORS, volume permissions, and checks.
No deployment is performed by the workflow.

## Destination enrichment and manual backfill

Only new destination names receive one best-effort lookup when enabled. Stored
country/coordinates are reused as the online cache. Timeout/error/no result or
a busy rate limiter leaves nullable fields and does not reject a valid post.
The client uses a three-second HTTP timeout, no retries, and skips busy requests
without queueing. Existing destinations are never re-geocoded during ordinary
posting/reads. MAP_API_ENABLED=false disables external enrichment.

The [Nominatim policy](https://operations.osmfoundation.org/policies/nominatim/)
requires limited requests, identifying User-Agent and attribution. This limiter
is process-local: use one server worker/instance with the public service and
stop it before backfill; configure an appropriate alternate endpoint for other
arrangements. Display [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
where the geocoded data is shown. The implementation follows the
[official search API](https://nominatim.org/release-docs/latest/api/Search/).

For a small one-off batch, stop the server and run manually:

```bash
PYTHONPATH=. uv run python scripts/backfill_destinations.py --limit 100
```

Default batch 100, CLI range 1–1000. Selects rows with missing country/coordinates,
fills only null fields, preserves existing values, commits each update, waits
at least one second after each attempt, and reports attempted/updated counts.
Run on one machine; do not schedule repeated public-service bulk requests. No
live backfill was run as part of this workflow.

## Layout

```text
app/main.py          App, CORS, routes, static uploads
app/config.py        Environment settings and production-secret validation
app/openapi.py       Optional-auth and service-error schema metadata
app/database.py      SQLAlchemy engine/session/base
app/models/          Database mappings
app/schemas/         Input/response validation
app/dependencies/    Bearer auth and database sessions
app/services/        Business rules, aggregate/batched queries
app/routers/         HTTP endpoints
app/utils/           Upload storage and best-effort geocoding
alembic/versions/    Immutable migration history
scripts/             Smoke test, artifact export, manual backfill
tests/               Isolated PostgreSQL API/security/query regressions
```

All seven chunks are complete. Backend-only scope was preserved; corrections to
the root workflow's sections 4/5 are recorded in the backend reconciliation.
