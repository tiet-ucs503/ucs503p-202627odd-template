## Chunk 6 Report — Destination Enrichment & Discovery

Summary: New destinations now receive best-effort country/coordinate enrichment
when enabled; posting still succeeds when lookup fails or is skipped. Added
popular destinations, live post/traveler counts on destination detail, and
stable pagination for destination posts while preserving the bare array.
Added a documented manual backfill script and network-isolated regression tests.

Files added/changed (relative to `code/backend/`, this chunk only):

- Added `app/utils/map_api.py`, `scripts/backfill_destinations.py`.
- Added `tests/test_destination_enrichment.py`, `CHUNK_6_REPORT.md`.
- Changed `app/config.py`, `.env.example`, `pyproject.toml`, `uv.lock`.
- Changed `app/services/post_service.py`, `app/services/destination_service.py`,
  `app/routers/destinations.py`, `app/schemas/destination.py`.
- Changed `tests/conftest.py` to disable enrichment by default and block real
  external HTTP transports during tests.
- Changed `README.md`, `API_DOCUMENTATION.md`, `CODEX_WORKFLOW_RECONCILIATION.md`.

Migrations: none required; location columns already existed. Dev/test both
remain at `e32c91690dac`, with repeated `alembic upgrade head` clean. Optional
`posts(destination_id, created_at)` composite index is left for the Chunk 7
index audit; existing destination-ID index remains unchanged. No previous
migration edited.

Endpoints added:

- `GET /api/destinations/popular?limit=10` — public; 200 bare array of
  `{id, name, country, post_count}`, post count descending then ID ascending.
  Maximum limit 50; invalid limit 422. Route declared before the dynamic
  destination path. Includes zero-post destinations after active ones.

Endpoints changed:

- `GET /api/destinations/{destination_id}` — public; adds live `post_count`
  and distinct-author `traveler_count`. Country/latitude/longitude remain
  nullable, and unknown destination remains 404.
- `GET /api/destinations/{destination_id}/posts?skip=0&limit=100` — optional
  auth; preserves bare `PostPublic[]`, adds skip/limit (maximum 100), stable
  `created_at DESC, id DESC` ordering. Unknown destination 404, invalid present
  token 401, invalid pagination 422; beyond-end offset returns `[]`.
- `POST /api/posts` — existing response/status/auth preserved; only a new
  destination triggers best-effort geocoding. Existing destinations, including
  rows with null locations, are reused without a new request.
- `PostPublic.destination.country` already existed; enriched values now flow
  through every existing post response without a schema rename or removal.

Decisions made:

- Nominatim search uses `format=jsonv2`, `addressdetails=1`, `limit=1`, English
  preferred results, a descriptive identifying User-Agent, a three-second
  httpx timeout, and no retries. Reject malformed/non-finite/out-of-range
  coordinates and invalid country values; errors/no result are logged safely.
- Online lookup is synchronous and best-effort as the workflow specifies;
  network work uses the configured HTTP timeout. A nonblocking lock and a
  one-second cooldown after each completed attempt skip busy/rate-limited
  lookups instead of queueing post requests. Skips leave nullable fields.
- The rate limiter is process-local. README documents one server worker/instance
  when using the public service and stopping it before a small manual backfill.
  Service URL/User-Agent can be configured for other deployments. Stored
  destination data acts as the online cache; ordinary reads/posts never retry
  an existing destination.
- Public-service requirements and attribution are documented with primary
  sources: [Nominatim policy](https://operations.osmfoundation.org/policies/nominatim/)
  and [search API](https://nominatim.org/release-docs/latest/api/Search/).
- Config: `MAP_API_ENABLED=true` by default; forced false in tests.
  `MAP_API_URL` and `MAP_API_USER_AGENT` support provider switching and
  deployment identification. Added httpx 0.28.1 as an explicit runtime dependency
  using `uv add`; other locked dependency versions were preserved.
- Backfill is manual, selects rows with any missing location field, preserves
  all existing values, commits each updated row, waits at least one second
  after each attempt (including failure), and reports attempted/updated counts.
  Default limit 100, CLI range 1–1000 for a small one-off batch. No schedule or
  startup execution; no live backfill was run.
- Popularity ties use ascending destination ID; zero-post destinations can
  fill the list. Detail counts use aggregates rather than loading posts/users.
- Continue backend-local section 4/5 reconciliation under the explicit edit
  boundary. No frontend edits, commits, pushes, or branch changes.

Tests:

- `UV_CACHE_DIR=/tmp/travelsphere-uv-cache PYTHONPATH=. DEBUG=false uv run
  --offline pytest tests/ -q --tb=short` — **206 passed, 0 failed**, one existing
  Starlette/httpx deprecation warning (final run after cooldown adjustment).
- Geocoder request parameters, identifying header, timeout, success parsing,
  null country, provider switching, empty result, malformed JSON/payload,
  invalid coordinates, HTTP error, and timeout tested with mocked HTTP only.
- Rate-limit/busy paths tested without sleeping or external calls; disabled
  and blank queries issue no request. Application tests default to disabled
  enrichment; real external HTTP transports are blocked throughout the suite.
- API enrichment persists country/coordinates; case-insensitive existing
  destination is never re-geocoded, including after a failed lookup. Disabled,
  no-result, timeout, and unexpected provider failure still allow post creation.
- Popular route ordering/limits/empty list/ties, detail post/distinct-traveler
  counts, live count updates after deletion, and missing destinations verified.
- Destination-post pagination stays an array, is stable with equal timestamps,
  preserves viewer like/save flags and comment counts, validates limits/auth,
  and handles empty/beyond-end pages.
- Backfill tested only with mocked providers and clock: missing fields only,
  preserved values, request spacing, limit, disabled flag, no result, and
  continued processing after a failure. CLI `--help` verified; no live backfill.
- Destination-post SQL count is constant for one versus twenty items (at most
  six authenticated statements). Popular query at most one, detail at most two.
- Dev/test `alembic upgrade head` clean at unchanged head `e32c91690dac`.
- OpenAPI generates all 37 API operations, destination counts, and pagination.
  Export remains scheduled for Chunk 7.
- `git diff --check` — passed.

Definition of Done:

- [x] New destinations are enriched; failures never break posting.
- [x] Popular endpoint and detail counts work.
- [x] Backfill script exists and is documented.
- [x] Tests pass with network mocked; sections 4/5 reconciled in backend docs
  while preserving the backend-only edit boundary.

Frontend notes: detail adds post/traveler counts; country/coordinates can still
be null on disabled/failed/busy lookups, so handle absent map pins. Destination
posts remain arrays with optional pagination. Popular destinations return a
bare array. Geocoded data requires OpenStreetMap attribution as documented in
README; frontend files were not changed. No live geocoding/backfill was run
for validation.

Chunk 6 complete. Reply "continue" to start Chunk 7.
