## Chunk 1 Report — Stabilize the MVP

Summary: Uploaded images are now served publicly at the URL returned by the
upload endpoint. Post queries explicitly eager-load nested users/destinations,
and regression tests verify bounded SQL counts. Tests now create/migrate and
clean only a separate PostgreSQL test database, with temporary upload storage;
all 22 existing endpoints were reviewed and the full suite passes.

Files added/changed (all paths relative to `code/backend/`):

- Added: `tests/conftest.py`, `tests/test_mvp_stability.py`,
  `CODEX_WORKFLOW_RECONCILIATION.md`, `CHUNK_1_REPORT.md`.
- Changed: `app/main.py`, `app/config.py`, `app/schemas/user.py`,
  `app/services/feed_service.py`, `app/services/post_service.py`,
  `app/services/destination_service.py`, `app/utils/file_upload.py`.
- Changed: `tests/test_chunk1_auth.py`, `tests/test_chunk2_users.py`,
  `tests/test_chunk3_posts.py`, `tests/test_chunk4_follows.py`,
  `tests/test_chunk5_feed.py`, `tests/test_chunk6_destinations.py`,
  `tests/test_chunk7_history.py`, `tests/test_chunk8_integration.py`
  (removed duplicated database truncation fixtures; centralized guarded cleanup).
- Changed: `README.md`, `API_DOCUMENTATION.md`, `.env.example`.

Migrations: no new migrations and no existing migration edits. Applied existing
`7a8f9e012345_create_follows_table` and
`8b9f0e123456_add_composite_index_on_posts` to development; all four existing
migrations applied to the newly created test database. Both databases now
upgrade cleanly to head `8b9f0e123456`.

Endpoints added/changed:

- `GET /uploads/images/{filename}` — public static file, 200 with uploaded
  bytes and extension-derived content type; missing file 404.
- `POST /api/uploads/images` — existing 201 response preserved; reads at most
  the size limit plus one byte; mismatched extensions are normalized to the
  accepted MIME type for correct static serving.
- `PATCH /api/users/me` — explicit null `full_name` now returns 422 instead of
  causing a database/server error; omission and nullable fields still work.
- Existing feed/post/destination-post query loading improved with unchanged
  response schemas, status codes, auth requirements, and pagination behavior.

Decisions made:

- Retained all existing MVP contracts rather than implementing the roadmap's
  later-chunk fields/features. `full_name` in nested users and `country` in
  nested destinations already existed. GIF support, 2000-character post cap,
  viewer flags, and new pagination remain future work.
- The root workflow requests edits to its own sections 4–5 but explicitly
  forbids edits outside the backend. Preserved that scope boundary and recorded
  the verified corrections in backend `CODEX_WORKFLOW_RECONCILIATION.md` and
  `API_DOCUMENTATION.md`. The root file remains unchanged.
- Default test database: `travelsphere_test`, overridable by
  `TEST_DATABASE_URL`; require a distinct database name ending in `_test`.
  Redirect `DATABASE_URL` before importing application modules so direct legacy
  `SessionLocal` imports cannot use the development database.
- Used `template0` to create the isolated database because local `template1`
  has an operating-system collation-version mismatch. Did not alter system
  templates. Tests apply migrations automatically and verify the connected
  database before destructive cleanup.
- Tests use temporary upload directories. Pre-existing user files were left
  untouched. No commits, pushes, or branch changes were performed.

Tests:

- From the backend: `UV_CACHE_DIR=/tmp/travelsphere-uv-cache PYTHONPATH=.
  DEBUG=false uv run --offline pytest tests/ -q --tb=short` — **65 passed,
  0 failed**, one dependency deprecation warning (Starlette/httpx).
- `uv run --offline alembic upgrade head` against development and test URLs —
  success; both verified at `8b9f0e123456`.
- Query regression: feed requests for one versus twenty posts issue the same
  number of SQL statements, at most four including auth; public post list at
  most one, destination posts and follower/following lists at most two each.
  Distinct authors and destinations prevent identity-map reuse from hiding N+1.
- Upload regression: JPEG/PNG/WebP upload → anonymous GET gives identical
  bytes and correct type; missing/path traversal requests give 404; oversized,
  unsupported, unauthenticated, and mismatched-extension cases checked.
- Auth regression: every existing mutation rejects missing auth; invalid,
  expired, missing-subject, and unknown-user tokens return 401. Existing tests
  verify ownership, follow edge cases, history, and the end-to-end API flow.
- Unsafe test database configuration regression: rejected before app import.
- `git diff --check` — passed.

Definition of Done:

- [x] Uploaded images are served at the returned URL.
- [x] No N+1 in feed / post lists / destination posts.
- [x] Alembic upgrade clean on dev and test DBs; tests never touch dev data.
- [x] Full test suite passes.
- [x] README written; verified section 4/5 corrections recorded in the backend
  reconciliation and API reference (root file untouched to obey backend scope).

Frontend notes: existing API shapes and auth remain compatible. Uploaded URLs
now resolve against the backend origin. Current uploads accept JPEG, PNG and
WebP up to 5 MiB; GIF and later roadmap features are not available yet. Explicit
null `full_name` is a validation error; omit it to leave the value unchanged.
See the backend API reference and reconciliation for the verified current API.

Chunk 1 complete. Reply "continue" to start Chunk 2.
