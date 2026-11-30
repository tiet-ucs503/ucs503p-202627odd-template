## Chunk 2 Report — Profiles, Follows & Feed Completeness

Summary: Profiles now return aggregate follower/following counts and viewer
flags; profile posts have a new paginated endpoint. Feed ordering is stable,
follow changes are reflected immediately, and own posts can be included
explicitly. Existing user lists retain bare arrays while adding pagination
and viewer flags; authenticated suggestions use SQL mutual-connection and
posting-activity ranking.

Files added/changed (relative to `code/backend/`, this chunk only):

- Added `tests/test_profiles_feed_completeness.py`, `CHUNK_2_REPORT.md`.
- Changed `app/dependencies/auth.py`, `app/schemas/user.py`.
- Changed `app/services/user_service.py`, `app/services/follow_service.py`,
  `app/services/feed_service.py`, `app/services/destination_service.py`.
- Changed `app/routers/users.py`, `app/routers/feed.py`,
  `app/routers/destinations.py`.
- Changed `tests/test_chunk2_users.py` to assert the additive profile fields.
- Changed `API_DOCUMENTATION.md`, `CODEX_WORKFLOW_RECONCILIATION.md`, `README.md`.

Migrations: none required. The optional indexes already exist in the original
migrations: `ix_follows_followed_id` and `ix_posts_user_id_created_at`. Existing
head remains `8b9f0e123456` on dev/test; test setup applies `upgrade head` before
the suite. No development schema changes were needed or made in this chunk.

Endpoints added/changed:

- New `GET /api/users/suggestions?limit=10` — auth; 200 bare array of
  `UserListItem` plus `mutual_count`; max 50, 401 invalid/missing auth,
  422 invalid limit. Self and already-followed users excluded.
- New `GET /api/users/{user_id}/posts?skip=0&limit=20` — optional auth; 200
  `{"items": [PostPublic], "total": N}`, max 50; newest first by timestamp then
  ID, both descending. Unknown user 404; existing empty user has empty envelope.
- Changed `GET /api/users/{user_id}` — optional auth; public profile gains
  `followers_count`, `following_count`, `is_following`, `is_me`.
- Changed `PATCH /api/users/me` — existing auth/status/input preserved; its
  shared profile response gains the same fields, using self as viewer.
- Changed `GET /api/feed?skip=0&limit=20&include_own=false` — existing auth and
  envelope preserved; timestamp/ID descending; optional own posts. Existing
  maximum limit 100 preserved.
- Changed `GET /api/users?search=&skip=0&limit=100` — optional auth, bare
  `UserListItem[]`, stable user ID ordering, max limit 100.
- Changed `GET /api/users/{user_id}/followers?skip=0&limit=100` — same optional
  auth/list contract; unknown user 404.
- Changed `GET /api/users/{user_id}/following?skip=0&limit=100` — same optional
  auth/list contract; unknown user 404.
- Changed `GET /api/destinations/{destination_id}/travelers?skip=0&limit=100` —
  same optional auth/list contract, deduplicated; unknown destination 404.
- All optional-auth endpoints: absent Authorization header works anonymously;
  valid Bearer token supplies viewer; present invalid/expired/empty/non-Bearer
  header returns 401. Anonymous viewer flags default to false.
- Existing follow/unfollow edge cases and other public routes remain unchanged.

Decisions made:

- Preserved feed maximum 100 for compatibility rather than adopting the
  generic new-endpoint maximum 50. The new profile-post endpoint uses 50.
- Suggestions interpret the workflow's ranking and recent-poster fallback as
  two tiers: positive-mutual candidates ordered by mutual count descending,
  post count descending, ID ascending; remaining slots from zero-mutual
  candidates ordered by latest post descending (non-posters last), post count
  descending, ID ascending. An eligible non-poster may fill the final slots.
- Existing nested `UserMinimal.full_name` already satisfied the post contract;
  no duplicate schema change was needed. Existing nested destination country
  remains present. Likes/saves/comments are not introduced in this chunk.
- Reused the existing post envelope schema for profile posts. Batched list
  flags live in a shared user-service helper; profile counts use COUNT queries,
  never loading all follow rows. Feed membership uses a SQL subquery.
- Kept root `CODEX_WORKFLOW.md` unchanged to obey the explicit backend-only
  edit rule; current section 4/5 corrections live in the backend reconciliation
  and API documentation, continuing the Chunk 1 approach.
- No commits, pushes, branch changes, frontend edits, or new dependencies.

Tests:

- `UV_CACHE_DIR=/tmp/travelsphere-uv-cache PYTHONPATH=. DEBUG=false uv run
  --offline pytest tests/ -q --tb=short` — **117 passed, 0 failed**, one existing
  Starlette/httpx deprecation warning.
- Tested follow → new posts → feed/profile → unfollow, own-post inclusion with
  and without follows, unrelated-author exclusion, empty/missing profiles.
- Equal-timestamp pagination checked across four feed/profile pages with no
  duplicate or omitted IDs. Nested post authors retain full names.
- Profile counts and viewer flags verified anonymously, as self, as follower,
  and as unrelated user; counts update after unfollow.
- All four user-list families checked for flags, bare arrays, pagination,
  anonymous defaults; destination travelers remain distinct.
- Invalid optional auth tested on every optional endpoint for malformed,
  expired, unknown-user, missing-subject, Basic, and empty headers.
- Suggestions checked for mutual-count, post-count, ID tie-break ranking,
  recent-poster fallback, exclusions, limits, auth, empty candidates, and route
  ordering before `/{user_id}`.
- Query-count tests confirm one versus twenty items use the same number of
  statements for authenticated search/following/destination travelers/profile
  posts (at most four). Profile at most seven queries, suggestions at most
  three; existing Chunk 1 feed/list regressions also pass.
- OpenAPI generation succeeds with exactly 24 API operations, including both
  new paths. No OpenAPI artifact exported (scheduled for Chunk 7).
- `git diff --check` — passed.

Definition of Done:

- [x] Follow/unfollow immediately changes the feed.
- [x] Posts visible on feed and on profile (`/users/{id}/posts`).
- [x] Counts and `is_following` correct and computed without N+1.
- [x] Suggestions endpoint works.
- [x] Tests pass; sections 4 and 5 reconciled in backend docs (root left intact
  under the backend-only scope rule).

Frontend notes: use the two new endpoints for profile posts and traveler
suggestions. Existing user lists remain bare arrays and now include viewer
flags; send Bearer auth for personalized flags, or omit Authorization entirely
for anonymous reads. Profile posts return an envelope with total. Feed supports
`include_own=true`; default excludes own posts. Invalid headers now return 401
on the optional-auth endpoints. See `API_DOCUMENTATION.md` for exact shapes,
limits, and errors.

Chunk 2 complete. Reply "continue" to start Chunk 3.
