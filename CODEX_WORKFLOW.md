# TravelSphere Backend — Codex Workflow (Post-MVP)

This file has two audiences:

- **Codex (backend agent):** your instructions. Follow them chunk by chunk.
- **Frontend team:** your contract. Section 5 lists every endpoint (request, response, status codes, auth) and is the only thing you need to build against. Everything here is a promise: fields are only ever **added**, never renamed or removed.

---

## 0. Operating Rules for Codex (read first, obey always)

**Scope**
- Work **only** in `code/backend/`. Do **not** edit or delete anything in `code/frontend/`, `project-report-*`, or any other folder (you may read them for context).
- Backend only: models, schemas, services, routers, Alembic migrations, tests, backend docs.
- Implement **only the endpoints listed in section 5**. Each chunk says which ones it delivers.

**Autonomy**
- You have full permission to create/edit files in `code/backend/`, add backend dependencies with `uv add`, create and apply Alembic migrations, run the local database, and run tests.
- **Do not ask for permission or confirmation during a chunk.** No "should I proceed?", no "which option do you prefer?". When something is ambiguous, follow this document; if the document is silent, pick the simplest option consistent with existing code and record it under **Decisions made** in the chunk report.
- Do not run `git commit`, `git push`, or change branches. Leave changes in the working tree; the user handles Git.

**Stop protocol (strict)**
- Implement **exactly one chunk**, then **stop**. Never start the next chunk on your own.
- When a chunk is finished, output the **Chunk Report** (format in section 7) and end with exactly this line, then stop and wait:
  `Chunk N complete. Reply "continue" to start Chunk N+1.`
- The only time you may stop mid-chunk is a hard blocker you cannot resolve yourself (e.g. database unreachable after trying `docker compose up -d`). Say what blocked you and what you tried.

**Compatibility rules (the frontend already exists and is built against the current API)**
1. **Additive only.** Never rename or remove an existing field, endpoint, or query parameter. Never change an existing endpoint's status codes or auth requirement.
2. New fields on existing responses are fine; document them.
3. Existing list endpoints that return a bare JSON array **keep returning a bare array**. They may gain optional `skip`/`limit` query params (defaults: `skip=0`, `limit=100`, max `limit=100`).
4. **New** list endpoints return the envelope `{"items": [...], "total": N}` with `?skip=0&limit=20` (max `limit=50`).
5. If a fix would require a breaking change, do not make it. Add a new field/endpoint and mention it in the report.
6. Never edit an Alembic migration that already exists. New schema change = new migration, created with `uv run alembic revision --autogenerate -m "..."` and reviewed by hand before applying.

**Commands (adapt only if the repo clearly uses something else)**
- Run server: `uv run uvicorn app.main:app --reload`
- Migrate: `uv run alembic upgrade head`
- Tests: `PYTHONPATH=. DEBUG=false uv run pytest tests/ -q`
- Tests must never wipe the development database. If `tests/conftest.py` currently runs against the dev DB and truncates/drops tables, switch it to a separate `travelsphere_test` database (env `TEST_DATABASE_URL`) in Chunk 1.

**First thing you do (before Chunk 1):** read `README.md`, `API_DOCUMENTATION.md`, `BACKEND_WORKFLOW.md`, and skim `app/` (models, schemas, services, routers, dependencies, utils) and `tests/` so you work from what actually exists, not from assumptions.

---

## 1. Project Context

**TravelSphere** is a travel-focused social platform ("simplified Instagram for travelers"). Travelers share posts tied to a destination, follow each other, and see a feed of the people they follow. A traveler's profile shows their posts and the destinations they have posted about.

**Stack:** Python, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Pydantic v2, JWT (Bearer) auth, pytest, `uv` for dependency management. React + Vite frontend (separate team, separate folder).

**Architecture:** modular monolith. Request flow:
`Router (app/routers) → Pydantic schema (app/schemas) → dependency/auth (app/dependencies) → service (app/services) → SQLAlchemy model (app/models) → PostgreSQL`.
Routers stay thin; business rules live in services.

**Conventions:** `snake_case` everywhere; REST, plural resources under `/api`; ids named `user_id`, `post_id`, `destination_id`, `follower_id`, `followed_id`; timestamps `created_at`/`updated_at` in UTC ISO 8601; errors use FastAPI's default `{"detail": "..."}`.

**Existing tables:** `users`, `destinations`, `posts`, `follows` (unique `(follower_id, followed_id)`, check `follower_id != followed_id`). Travel history is derived from posts (no separate table, and none will be added).

---

## 2. Current State

### Implemented (MVP, former Chunks 0–7) — 22 endpoints

| Method | Endpoint | Auth |
|---|---|---|
| GET | /api/health | no |
| POST | /api/auth/register | no |
| POST | /api/auth/login | no |
| POST | /api/auth/logout | yes |
| GET | /api/users/me | yes |
| GET | /api/users/{user_id} | no |
| PATCH | /api/users/me | yes |
| POST | /api/uploads/images | yes |
| POST | /api/posts | yes |
| GET | /api/posts | no |
| GET | /api/posts/{post_id} | no |
| DELETE | /api/posts/{post_id} | yes (owner) |
| GET | /api/users?search= | no |
| POST | /api/follows | yes |
| DELETE | /api/follows/{followed_id} | yes |
| GET | /api/users/{user_id}/followers | no |
| GET | /api/users/{user_id}/following | no |
| GET | /api/feed?skip=&limit= | yes |
| GET | /api/destinations?search= | no |
| GET | /api/destinations/{destination_id} | no |
| GET | /api/destinations/{destination_id}/posts | no |
| GET | /api/destinations/{destination_id}/travelers | no |

Plus: 4 Alembic migrations, tests for the original chunks, Dockerfile, docker-compose.yml, Procfile, `.env.example`.

### Known gaps (fixed in Chunk 1)
1. Uploaded images return 404: `main.py` does not mount `/uploads` with `StaticFiles` (files are saved to `uploads/images/` and URLs look like `/uploads/images/<uuid>.<ext>`).
2. N+1 queries in feed, post, and destination list services (no `joinedload`/`selectinload`).
3. DB-backed tests fail locally with `relation "follows" does not exist` (migrations not applied to the DB the tests use).
4. `code/backend/README.md` is empty.
5. `app/utils/map_api.py` does not exist; destinations are created with only a name (country/latitude/longitude stay null). Handled in Chunk 6.

---

## 3. Roadmap

| Chunk | Theme | Why it comes here |
|---|---|---|
| 1 | Stabilize the MVP | Everything after builds on a green, fast, correct base |
| 2 | Profiles, follows, feed completeness | Core loop: follow people → see their posts on feed and on their profile |
| 3 | Likes & saved posts | First interaction layer; changes the post shape, so it goes before anything that reuses posts |
| 4 | Comments | Builds on the post shape from Chunk 3 |
| 5 | Notifications | Needs follows (2), likes (3), comments (4) to exist as event sources |
| 6 | Destination enrichment & discovery | Independent of social features; safe to do after the post shape is final |
| 7 | Hardening, docs, deployment readiness | Last, so it covers everything |

---

## 4. Shared Response Shapes (frontend baseline)

These are the shapes used across endpoints. **In Chunk 1, verify this section and section 5 against the real code and correct the document (not the code) wherever the real code differs.** After each later chunk, keep both accurate.

**Auth:** send `Authorization: Bearer <access_token>` (token from `POST /api/auth/login`). Endpoints marked *optional auth* work anonymously, but return viewer-specific fields (`is_following`, `liked_by_me`, …) as `false` unless a valid token is sent. A token that is present but invalid/expired returns `401`.

```jsonc
// UserMinimal
{ "id": 4, "username": "amychen", "full_name": "Amy Chen", "profile_picture_url": "/uploads/images/a1.jpg" }

// UserListItem  (UserMinimal + viewer-specific flags)  — added in Chunk 2
{ "id": 4, "username": "amychen", "full_name": "Amy Chen", "profile_picture_url": null,
  "is_following": true, "is_me": false }

// UserPublic  (GET /api/users/{user_id})
{ "id": 4, "username": "amychen", "full_name": "Amy Chen", "bio": "…", "profile_picture_url": null,
  "post_count": 12,
  "destinations_visited": [ { "id": 5, "name": "Kyoto, Japan" } ],
  "followers_count": 8, "following_count": 5,        // added Chunk 2
  "is_following": false, "is_me": false }            // added Chunk 2

// PostPublic
{ "id": 10,
  "user": { "id": 1, "username": "amychen", "full_name": "Amy Chen", "profile_picture_url": null },
  "content": "…", "image_url": "/uploads/images/x.jpg",
  "destination": { "id": 5, "name": "Kyoto, Japan", "country": "Japan" },
  "created_at": "2026-09-02T08:15:00Z",
  "like_count": 3, "comment_count": 1, "liked_by_me": false, "saved_by_me": false }   // counts/flags added Chunk 3–4

// Paginated<T>  — used by all NEW list endpoints
{ "items": [ /* T */ ], "total": 34 }
```

`image_url` and `profile_picture_url` are paths served by the backend (`/uploads/images/<file>`). The frontend prefixes the API origin (or uses its dev proxy).

---

## 5. Complete API Reference (single source of truth)

**Codex: implement exactly these endpoints, with exactly these paths, methods, fields, and status codes. Do not add, remove, or rename any endpoint. If you think another endpoint is needed, list it under "Suggestions" in the chunk report and do not build it.**
**Frontend team: this is your contract. Build against this section.**

**37 endpoints** (22 already implemented, 15 new) plus one static file route. Tag shows when each is delivered: `existing`, or the chunk that adds/changes it (`C2` = Chunk 2, etc.). For `existing` endpoints, Codex verifies the real behavior in Chunk 1 and corrects this section wherever the real code differs.

**Global rules**
- Base path `/api`. JSON in, JSON out (uploads are `multipart/form-data`).
- Auth: `Authorization: Bearer <access_token>`. *Public* = no token needed. *Optional auth* = works anonymously, and returns viewer-specific fields (`is_following`, `is_me`, `liked_by_me`, `saved_by_me`) as `false` unless a valid token is sent; a present-but-invalid token returns `401`. *Auth* = token required, `401` without it.
- Errors: `{"detail": "message"}`. Validation errors are `422`.
- Pagination: new list endpoints take `?skip=0&limit=20` (max `limit=50`) and return `{"items": [...], "total": N}`. Older list endpoints stay bare arrays with optional `skip`/`limit` (default `limit=100`, max `100`).
- Shapes (`UserMinimal`, `UserListItem`, `UserPublic`, `PostPublic`, `CommentPublic`, `NotificationPublic`, `Paginated<T>`) are defined in section 4 and in this section.

### Endpoint index

| # | Method | Path | Auth | Tag |
|---|---|---|---|---|
| 1 | GET | /api/health | public | existing |
| 2 | POST | /api/auth/register | public | existing |
| 3 | POST | /api/auth/login | public | existing |
| 4 | POST | /api/auth/logout | auth | existing |
| 5 | GET | /api/users/me | auth | existing |
| 6 | PATCH | /api/users/me | auth | existing |
| 7 | GET | /api/users?search= | optional | existing, C2 |
| 8 | GET | /api/users/suggestions | auth | C2 |
| 9 | GET | /api/users/me/saved | auth | C3 |
| 10 | GET | /api/users/{user_id} | optional | existing, C2 |
| 11 | GET | /api/users/{user_id}/posts | optional | C2 |
| 12 | GET | /api/users/{user_id}/followers | optional | existing, C2 |
| 13 | GET | /api/users/{user_id}/following | optional | existing, C2 |
| 14 | POST | /api/uploads/images | auth | existing |
| 15 | POST | /api/posts | auth | existing, C3 |
| 16 | GET | /api/posts | optional | existing, C3 |
| 17 | GET | /api/posts/{post_id} | optional | existing, C3 |
| 18 | DELETE | /api/posts/{post_id} | auth (owner) | existing |
| 19 | POST | /api/posts/{post_id}/like | auth | C3 |
| 20 | DELETE | /api/posts/{post_id}/like | auth | C3 |
| 21 | POST | /api/posts/{post_id}/save | auth | C3 |
| 22 | DELETE | /api/posts/{post_id}/save | auth | C3 |
| 23 | POST | /api/posts/{post_id}/comments | auth | C4 |
| 24 | GET | /api/posts/{post_id}/comments | public | C4 |
| 25 | DELETE | /api/comments/{comment_id} | auth (author or post owner) | C4 |
| 26 | POST | /api/follows | auth | existing |
| 27 | DELETE | /api/follows/{followed_id} | auth | existing |
| 28 | GET | /api/feed | auth | existing, C2 |
| 29 | GET | /api/destinations?search= | public | existing |
| 30 | GET | /api/destinations/popular | public | C6 |
| 31 | GET | /api/destinations/{destination_id} | public | existing, C6 |
| 32 | GET | /api/destinations/{destination_id}/posts | optional | existing, C3, C6 |
| 33 | GET | /api/destinations/{destination_id}/travelers | optional | existing, C2 |
| 34 | GET | /api/notifications | auth | C5 |
| 35 | GET | /api/notifications/unread-count | auth | C5 |
| 36 | POST | /api/notifications/{notification_id}/read | auth | C5 |
| 37 | POST | /api/notifications/read-all | auth | C5 |
| – | GET | /uploads/images/{filename} (static file, not under /api) | public | C1 |

**Route order matters in FastAPI:** declare `/api/users/me`, `/api/users/suggestions`, `/api/users/me/saved`, and `/api/destinations/popular` **before** `/api/users/{user_id}` and `/api/destinations/{destination_id}`.

### System

**1. GET /api/health** — public → `200` `{"status": "ok"}`

### Auth

**2. POST /api/auth/register** — public
Request: `{"username": "amychen", "email": "amy@example.com", "password": "securepass123", "full_name": "Amy Chen"}`
Rules: username 3–30 chars, valid email, password ≥ 8 chars.
Response `201`: `{"id": 1, "username": "amychen", "email": "amy@example.com", "full_name": "Amy Chen"}`
Errors: `400` username/email taken, `422` validation.

**3. POST /api/auth/login** — public
Request: `{"username": "amychen", "password": "securepass123"}`
Response `200`: `{"access_token": "eyJ...", "token_type": "bearer"}`
Errors: `401` invalid credentials.

**4. POST /api/auth/logout** — auth → `200` `{"detail": "logged out"}` (stateless: the frontend discards the token).

### Users

**5. GET /api/users/me** — auth → `200` `{"id": 1, "username": "amychen", "email": "amy@example.com", "full_name": "Amy Chen"}` (may include extra profile fields such as `bio`, `profile_picture_url`). `401` if no/invalid token.

**6. PATCH /api/users/me** — auth
Request (all fields optional): `{"full_name": "Amy C.", "bio": "Now in Vietnam", "profile_picture_url": "/uploads/images/a1.jpg"}`
Response `200`: `UserPublic`. Errors: `401`, `422`.

**7. GET /api/users?search=amy&skip=0&limit=100** — optional auth → `200` `UserListItem[]` (bare array). Case-insensitive match on username or full_name.

**8. GET /api/users/suggestions?limit=10** — auth → `200` array of `UserListItem` plus `mutual_count`:
`[{"id": 7, "username": "priya", "full_name": "Priya Nair", "profile_picture_url": null, "is_following": false, "is_me": false, "mutual_count": 3}]`
Excludes me and everyone I already follow. Ranked by mutual connections, then post count. `limit` default 10, max 50.

**9. GET /api/users/me/saved?skip=0&limit=20** — auth → `200` `Paginated<PostPublic>`, most recently saved first.

**10. GET /api/users/{user_id}** — optional auth → `200` `UserPublic`:
```json
{"id": 4, "username": "amychen", "full_name": "Amy Chen", "bio": "…", "profile_picture_url": null,
 "post_count": 12,
 "destinations_visited": [{"id": 5, "name": "Kyoto, Japan"}],
 "followers_count": 8, "following_count": 5, "is_following": false, "is_me": false}
```
Errors: `404`.

**11. GET /api/users/{user_id}/posts?skip=0&limit=20** — optional auth → `200` `Paginated<PostPublic>`, newest first. `404` unknown user.

**12. GET /api/users/{user_id}/followers?skip=0&limit=100** — optional auth → `200` `UserListItem[]`. `404` unknown user.
**13. GET /api/users/{user_id}/following?skip=0&limit=100** — optional auth → `200` `UserListItem[]`. `404` unknown user.

### Uploads

**14. POST /api/uploads/images** — auth, `multipart/form-data`, field `file`
Response `201`: `{"url": "/uploads/images/9f2c….jpg"}`
Errors: `400` wrong file type (allowed: jpeg, png, webp, gif) or file too large (max 5 MB), `401`.
The returned `url` is later sent as `image_url` (posts) or `profile_picture_url` (profile).

**Static: GET /uploads/images/{filename}** — public → the image file; `404` if missing.

### Posts

**15. POST /api/posts** — auth
Request: `{"content": "Sunrise at Angkor Wat was unreal.", "destination_name": "Siem Reap, Cambodia", "image_url": "/uploads/images/x.jpg"}`
Rules: `content` required, max 2000 chars; `destination_name` required; `image_url` optional. The destination is created automatically if it does not exist (case-insensitive match).
Response `201`: `PostPublic` (counts `0`, flags `false`). Errors: `401`, `422`.

**16. GET /api/posts?skip=0&limit=100** — optional auth → `200` `PostPublic[]` (bare array, newest first).
**17. GET /api/posts/{post_id}** — optional auth → `200` `PostPublic`. `404`.
**18. DELETE /api/posts/{post_id}** — auth, owner only → `204`. `401`, `403` not the owner, `404`.

**19. POST /api/posts/{post_id}/like** — auth → `200` `{"post_id": 10, "like_count": 4, "liked_by_me": true}` (idempotent). `404`, `401`.
**20. DELETE /api/posts/{post_id}/like** — auth → `200` `{"post_id": 10, "like_count": 3, "liked_by_me": false}` (idempotent).
**21. POST /api/posts/{post_id}/save** — auth → `200` `{"post_id": 10, "saved_by_me": true}` (idempotent). `404`, `401`.
**22. DELETE /api/posts/{post_id}/save** — auth → `200` `{"post_id": 10, "saved_by_me": false}` (idempotent).

**PostPublic**
```json
{"id": 10,
 "user": {"id": 1, "username": "amychen", "full_name": "Amy Chen", "profile_picture_url": null},
 "content": "…", "image_url": "/uploads/images/x.jpg",
 "destination": {"id": 5, "name": "Kyoto, Japan", "country": "Japan"},
 "created_at": "2026-09-02T08:15:00Z",
 "like_count": 3, "comment_count": 1, "liked_by_me": false, "saved_by_me": false}
```
`destination.country` can be `null`. `image_url` can be `null`.

### Comments

**CommentPublic**
```json
{"id": 21, "post_id": 10,
 "user": {"id": 3, "username": "priya", "full_name": "Priya Nair", "profile_picture_url": null},
 "content": "Adding this to my list!", "created_at": "2026-09-02T09:00:00Z"}
```
**23. POST /api/posts/{post_id}/comments** — auth. Request `{"content": "…"}` (trimmed, 1–500 chars) → `201` `CommentPublic`. `404` unknown post, `422` invalid content, `401`.
**24. GET /api/posts/{post_id}/comments?skip=0&limit=20** — public → `200` `Paginated<CommentPublic>`, oldest first. `404` unknown post.
**25. DELETE /api/comments/{comment_id}** — auth → `204`. Allowed for the comment's author or the post's owner. `403` anyone else, `404` unknown comment, `401`.

### Follows

**26. POST /api/follows** — auth. Request `{"followed_id": 4}` → `201` `{"follower_id": 1, "followed_id": 4, "created_at": "2026-09-02T09:00:00Z"}`. `400` already following or self-follow, `404` unknown user, `401`.
**27. DELETE /api/follows/{followed_id}** — auth → `204`. `404` not currently following, `401`.

### Feed

**28. GET /api/feed?skip=0&limit=20&include_own=false** — auth → `200` `Paginated<PostPublic>`. Only posts from people the caller follows, newest first (`created_at DESC, id DESC`). Own posts are excluded unless `include_own=true`. Empty feed → `{"items": [], "total": 0}`. Reflects follow/unfollow immediately. `401`.

### Destinations

**29. GET /api/destinations?search=kyo** — public → `200` array of `{"id": 5, "name": "Kyoto, Japan", "country": "Japan"}`. Case-insensitive match on name or country.
**30. GET /api/destinations/popular?limit=10** — public → `200` array of `{"id": 5, "name": "Kyoto, Japan", "country": "Japan", "post_count": 14}`, ordered by `post_count` desc. `limit` default 10, max 50.
**31. GET /api/destinations/{destination_id}** — public → `200`
`{"id": 5, "name": "Kyoto, Japan", "country": "Japan", "latitude": 35.0116, "longitude": 135.7681, "post_count": 14, "traveler_count": 6}`
`country`, `latitude`, `longitude` can be `null` (geocoding failed or has not run). The frontend must handle that (no map pin). `404`.
**32. GET /api/destinations/{destination_id}/posts?skip=0&limit=100** — optional auth → `200` `PostPublic[]` (bare array, newest first). `404`.
**33. GET /api/destinations/{destination_id}/travelers?skip=0&limit=100** — optional auth → `200` `UserListItem[]`, no duplicates. `404`.

### Notifications

**NotificationPublic**
```json
{"id": 55, "type": "like",
 "actor": {"id": 3, "username": "priya", "full_name": "Priya Nair", "profile_picture_url": null},
 "post": {"id": 10, "content_preview": "Sunrise at Angkor Wat was un…", "image_url": null},
 "comment_id": null, "is_read": false, "created_at": "2026-09-02T09:05:00Z"}
```
`type` is `follow`, `like`, or `comment`. `post` is `null` for `follow`. `comment_id` is set only for `comment`.

**34. GET /api/notifications?skip=0&limit=20&unread_only=false** — auth → `200` `{"items": [NotificationPublic], "total": 12, "unread_count": 3}`, newest first. `401`.
**35. GET /api/notifications/unread-count** — auth → `200` `{"unread_count": 3}`.
**36. POST /api/notifications/{notification_id}/read** — auth → `200` `NotificationPublic` (idempotent). `404` unknown or not yours.
**37. POST /api/notifications/read-all** — auth → `200` `{"updated": 3}`.

---

# CHUNK 1 — Stabilize the MVP

**Goal:** a correct, fast, green base. No new features.

**Tasks**
1. Mount uploads: in `app/main.py`, ensure the upload directory exists at startup and mount it at `/uploads` with `StaticFiles`, so `/uploads/images/<file>` returns the image. Directory name/location must match what `app/utils/file_upload.py` writes to.
2. Eliminate N+1 queries: use `joinedload`/`selectinload` for `user` and `destination` in `feed_service.py`, `post_service.py`, and `destination_service.py` (every query that returns posts with nested user/destination). Also check follower/following list queries.
3. Test infrastructure: make tests run against a separate test database (see section 0). Create it if missing (via `docker-compose` Postgres or `createdb`), apply migrations (`alembic upgrade head`) to the **dev** database too, and make the full suite pass.
4. Add a regression test that asserts the number of SQL statements for `GET /api/feed` with 10+ posts is small and does not grow with the number of posts.
5. Walk through every one of the 22 endpoints against the real code. Fix any deviation from section 2 / `API_DOCUMENTATION.md`, and any bug you find (missing auth check, wrong status code, missing owner check on delete post / edit profile).
6. Write `code/backend/README.md`: what the project is, setup (env vars, docker compose Postgres, migrate, run, test), project layout, how auth works, link to this file.
7. Reconcile sections 4 and 5 of this file with the real schemas and real behavior of the 22 existing endpoints (see above).

**Database changes:** none (apply existing migrations only).

**Endpoints delivered:** static `GET /uploads/images/{filename}` (section 5). Image URLs returned by the API now actually work. No other contract changes.

**Tests:** upload an image via `POST /api/uploads/images`, then `GET` the returned URL → `200` and correct content type; query-count test for feed; full suite green.

**Done when**
- [ ] Uploaded images are served at the returned URL
- [ ] No N+1 in feed / post lists / destination posts
- [ ] `uv run alembic upgrade head` clean on dev and test DBs; tests never touch dev data
- [ ] Full test suite passes
- [ ] README written; sections 4 and 5 match reality

---

# CHUNK 2 — Profiles, Follows & Feed Completeness

**Goal:** the core loop works end to end: find people → follow → their posts appear on **my feed** and on **their profile** → unfollow and the feed updates.

**Tasks**
1. **Optional auth dependency:** add `get_current_user_optional` in `app/dependencies/auth.py` (no header → `None`; valid token → user; present-but-invalid → `401`).
2. **Viewer-aware profile:** extend `GET /api/users/{user_id}` (use optional auth) with `followers_count`, `following_count`, `is_following`, `is_me`. Counts via aggregate queries, not by loading rows.
3. **Profile posts:** new `GET /api/users/{user_id}/posts` (optional auth), newest first, paginated envelope.
4. **Feed correctness:** `GET /api/feed` returns posts only from users the caller follows, newest first, paginated envelope `{items, total}`; own posts excluded by default; new optional param `include_own=false`. Feed must change immediately after a follow/unfollow (no caching). Use stable ordering `created_at DESC, id DESC` so pagination never duplicates/skips items.
5. **Nested user in posts** becomes the full `UserMinimal` (adds `full_name`) everywhere posts are returned. Additive.
6. **Follow lists with flags:** `GET /api/users/{user_id}/followers`, `/following`, `GET /api/users?search=`, and `GET /api/destinations/{destination_id}/travelers` now return `UserListItem` (adds `is_following`, `is_me`) and use optional auth. Still bare arrays; add optional `skip`/`limit`. Compute `is_following` for the whole list with one query, not one per row.
7. **Suggested travelers:** new `GET /api/users/suggestions?limit=10` (auth required). Candidates = users I do not follow and who are not me. Rank by number of mutual connections (people I follow who follow the candidate), then by post count, then by id. If fewer than `limit` results, fill with most recent posters. Plain SQL — no ML. **Declare this route before `/api/users/{user_id}`** so it is not captured as a user id.
8. Follow edge cases: following a nonexistent user `404`, duplicate follow `400`, self-follow `400`, unfollow when not following `404` (unchanged).

**Database changes:** none required. Optionally add indexes in a migration: `follows(followed_id)`, `posts(user_id, created_at)`.

**Endpoints delivered (full request/response in section 5):** new #8 `GET /api/users/suggestions` and #11 `GET /api/users/{user_id}/posts`; changed #10 `GET /api/users/{user_id}` (counts, `is_following`, `is_me`), #28 `GET /api/feed` (paginated envelope, `include_own`), and #7, #12, #13, #33 (now `UserListItem`, optional auth, optional `skip`/`limit`). #26/#27 follow/unfollow unchanged.

**Tests:** follow → target's new post appears in my feed, newest first; unfollow → it disappears; feed pagination has no duplicates/gaps across pages; own posts excluded / included with `include_own=true`; profile posts only contain that user's posts; `is_following`/`is_me`/counts correct for self, followed, and unfollowed users and for anonymous; suggestions exclude me and already-followed users and rank by mutual count; invalid token with optional auth → `401`; route `/api/users/suggestions` is not shadowed by `/{user_id}`.

**Done when**
- [ ] Follow/unfollow immediately changes the feed
- [ ] Posts visible on feed and on profile (`/users/{id}/posts`)
- [ ] Counts and `is_following` correct and computed without N+1
- [ ] Suggestions endpoint works
- [ ] Tests pass; sections 4 and 5 updated

---

# CHUNK 3 — Likes & Saved Posts

**Goal:** users can like and save posts; every post shows its like count and the viewer's state.

**Tasks**
1. Models + migration: `likes` and `saved_posts` (below).
2. One shared helper in `post_service.py` (e.g. `build_post_public_list(db, posts, viewer)`) that computes `like_count`, `comment_count` (0 until Chunk 4), `liked_by_me`, `saved_by_me` for a **whole page of posts using grouped queries**. Every endpoint that returns posts must use it: `POST /api/posts`, `GET /api/posts`, `GET /api/posts/{post_id}`, `GET /api/feed`, `GET /api/users/{user_id}/posts`, `GET /api/destinations/{destination_id}/posts`, and the saved list. Those that were public now use optional auth.
3. Like/save operations are **idempotent**: liking an already-liked post returns `200` with the current state (not `400`).
4. Deleting a post cascades to its likes/saves.

**Database changes**

`likes`: `id` PK, `user_id` FK→users (CASCADE), `post_id` FK→posts (CASCADE), `created_at`; UNIQUE (`user_id`, `post_id`); index on `post_id`.
`saved_posts`: same columns and constraints; index on (`user_id`, `created_at`).

**Endpoints delivered (section 5):** new #9 `GET /api/users/me/saved`, #19–#22 like/unlike/save/unsave. `PostPublic` gains `like_count`, `comment_count`, `liked_by_me`, `saved_by_me` on #15, #16, #17, #28, #11, #32 and #9.

**Tests:** like/unlike changes count; double-like stays at 1 and returns `200`; like by two users counts 2; `liked_by_me` is per-viewer and `false` for anonymous; save/unsave and saved list order; unknown post `404`; unauthenticated `401`; deleting a post removes likes/saves; query-count test that a page of 20 posts does not issue per-post queries.

**Done when**
- [ ] Migration applied; constraints enforced
- [ ] Like/save endpoints idempotent and correct
- [ ] Every post-returning endpoint uses the shared helper and returns the new fields
- [ ] No N+1; tests pass; sections 4 and 5 updated

---

# CHUNK 4 — Comments

**Goal:** users can comment on posts and see comments.

**Tasks**
1. Model + migration for `comments`.
2. Content rules: trimmed, 1–500 characters; empty/whitespace-only → `422`.
3. Permissions: only the comment author **or** the post owner can delete a comment.
4. `comment_count` in the shared post helper now returns the real count.
5. Deleting a post cascades to its comments.

**Database changes**

`comments`: `id` PK, `post_id` FK→posts (CASCADE), `user_id` FK→users (CASCADE), `content` text not null, `created_at`; index on (`post_id`, `created_at`).

**Endpoints delivered (section 5):** new #23 create comment, #24 list comments, #25 delete comment. `comment_count` now real in every `PostPublic`.

**Tests:** create/list order; too long / empty content; delete by author, by post owner, by third party (`403`); comment on missing post; `comment_count` updates on create/delete; post deletion removes comments.

**Done when**
- [ ] Comments CRUD (create/list/delete) works with permissions
- [ ] `comment_count` accurate in all post responses
- [ ] Tests pass; sections 4 and 5 updated

---

# CHUNK 5 — Notifications

**Goal:** users are told when someone follows them, likes their post, or comments on it. Polling-based (no websockets, no email, no push).

**Tasks**
1. Model + migration for `notifications`.
2. Create notifications inside the existing services, in the same DB transaction as the action:
   - follow → notify the followed user (`type="follow"`)
   - like → notify the post owner (`type="like"`, `post_id`)
   - comment → notify the post owner (`type="comment"`, `post_id`, `comment_id`)
3. Never notify yourself (liking/commenting on your own post).
4. Undo removes the notification: unfollow deletes the follow notification; unlike deletes the like notification; deleting a comment deletes its notification. Re-liking creates a fresh one. (This prevents duplicate spam from like/unlike toggling.)
5. A user can only read/mark their own notifications (`404` for someone else's, to avoid leaking existence).
6. `type` is stored as a string with a CHECK constraint (`follow`, `like`, `comment`), not a Postgres enum, to keep migrations simple.

**Database changes**

`notifications`: `id` PK, `recipient_id` FK→users (CASCADE), `actor_id` FK→users (CASCADE), `type` string (CHECK in follow/like/comment), `post_id` FK→posts nullable (CASCADE), `comment_id` FK→comments nullable (CASCADE), `is_read` bool default false, `created_at`; index on (`recipient_id`, `is_read`, `created_at`).

**Endpoints delivered (section 5):** new #34 list notifications, #35 unread count, #36 mark read, #37 read all.

**Tests:** each event creates exactly one notification for the right recipient; self-actions create none; unfollow/unlike/comment-delete remove them; like → unlike → like leaves exactly one; mark read / read-all / `unread_only`; cannot read another user's notification; `unread_count` correct; post deletion cascades.

**Done when**
- [ ] Follow/like/comment generate notifications transactionally
- [ ] Undo actions clean up; no self-notifications; no duplicates
- [ ] List, unread-count, mark-read, read-all work with ownership checks
- [ ] Tests pass; sections 4 and 5 updated

---

# CHUNK 6 — Destination Enrichment & Discovery

**Goal:** destinations get real country and coordinates automatically, and users can discover popular destinations.

**Tasks**
1. Create `app/utils/map_api.py`: geocode a destination name using **OpenStreetMap Nominatim** (no API key). Use `httpx` with a 3-second timeout and a descriptive `User-Agent` header (Nominatim requires one). Return `{country, latitude, longitude}` or `None`.
2. Call it from `find_or_create_destination` **only when a new destination row is created**. Any failure/timeout/no-result is swallowed (logged) and the destination is saved with nulls — **post creation must never fail or slow down noticeably because of the map API.**
3. Config flag `MAP_API_ENABLED` (default `true`; `false` in tests). Tests must mock `map_api` and never hit the network.
4. Script `scripts/backfill_destinations.py` that fills country/lat/lon for existing destinations with nulls, at most 1 request per second. Document how to run it in the README. (Do not run it automatically.)
5. Destination detail gains `post_count` and `traveler_count`.
6. New popular destinations endpoint (see below). Declare before `/api/destinations/{destination_id}`.
7. `GET /api/destinations/{destination_id}/posts` gains optional `skip`/`limit` (bare array preserved; uses the shared post helper and optional auth).
8. Nested `destination` in `PostPublic` gains `country` (nullable). Additive.

**Database changes:** none expected (columns already exist). Optional migration: index `posts(destination_id, created_at)`.

**Endpoints delivered (section 5):** new #30 `GET /api/destinations/popular`; changed #31 destination detail (`post_count`, `traveler_count`) and #32 (optional `skip`/`limit`); `PostPublic.destination` gains nullable `country`.

**Tests:** geocoder success populates country/lat/lon; timeout/error/no-result still creates the post and destination with nulls; existing destination is not re-geocoded; popular ordering and `limit`; detail counts; `/destinations/popular` not shadowed by `/{destination_id}`; no test touches the network.

**Done when**
- [ ] New destinations are enriched; failures never break posting
- [ ] Popular endpoint and detail counts work
- [ ] Backfill script exists and is documented
- [ ] Tests pass (network mocked); sections 4 and 5 updated

---

# CHUNK 7 — Hardening, Docs & Deployment Readiness

**Goal:** the backend is safe, fast, documented, and ready to deploy. No new features.

**Tasks**
1. **Indexes:** one migration adding any index still missing from this list: `posts(user_id, created_at)`, `posts(destination_id, created_at)`, `follows(followed_id)`, `likes(post_id)`, `comments(post_id, created_at)`, `notifications(recipient_id, is_read, created_at)`.
2. **Input limits:** post `content` max 2000 chars; image upload limited to jpeg/png/webp/gif and a max size (e.g. 5 MB) with `400` on violation; usernames/emails validated; all enforced server-side.
3. **Security pass:** every mutating endpoint requires auth; ownership/permission checks verified server-side for delete post, delete comment, edit profile, notifications; no secrets committed; `JWT_SECRET` must be set (app refuses to start in non-debug mode with a default/empty secret); CORS origins read from `FRONTEND_ORIGIN` (comma-separated allowed).
4. **Regression:** `scripts/smoke_test.py` runs the full flow against a running server (register 3 users → profiles → posts at destinations → follow → feed → like → comment → notifications → save → destination pages → delete post and confirm it vanishes from feed/profile/destination).
5. **Query audit:** confirm no N+1 on feed, user posts, destination posts, saved, comments, notifications, follower/following lists (extend the query-count tests where missing).
6. **Contract docs:** regenerate `API_DOCUMENTATION.md` so it matches the final API exactly (every endpoint, request/response JSON, status codes, auth). Export the OpenAPI schema to `code/backend/openapi.json` (`app.openapi()`), and mention how to regenerate it in the README.
7. **Deployment readiness (do not actually deploy):** verify `Dockerfile`, `docker-compose.yml`, `Procfile`, `.env.example` (all variables documented: `DATABASE_URL`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES`, `FRONTEND_ORIGIN`, `MAP_API_ENABLED`, `TEST_DATABASE_URL`, upload dir). Write `code/backend/DEPLOYMENT.md`: provision managed Postgres, set env vars, run `alembic upgrade head`, start command, persistent storage note for `/uploads` (hosting disks are often ephemeral), CORS setup, and a post-deploy smoke-test checklist.

**Database changes:** index migration only.

**Frontend contract:** no behavior changes. Deliverables for the frontend team: final `API_DOCUMENTATION.md` and `openapi.json`.

**Tests:** full suite green from a clean database (`alembic upgrade head` then pytest); smoke script passes locally; startup refuses a missing secret in non-debug mode; oversize/wrong-type upload → `400`.

**Done when**
- [ ] Index migration applied; no N+1 anywhere
- [ ] Limits and security checks verified by tests
- [ ] Smoke script passes
- [ ] `API_DOCUMENTATION.md` and `openapi.json` match the final API
- [ ] `DEPLOYMENT.md` written; `.env.example` complete

---

## 6. Explicitly Out of Scope (do not build)

Trips/itineraries, travel alerts, admin roles and moderation, analytics/reports, chat/DMs, realtime (websockets), email/push notifications, AI/recommendation engines beyond the plain-SQL suggestions in Chunk 2, booking/payments, and any frontend change.

---

## 7. Chunk Report Format (output this at the end of every chunk)

```
## Chunk N Report — <title>

Summary: 2–4 sentences on what was done.

Files added/changed: (list)
Migrations: (names, applied to dev and test DB: yes/no)

Endpoints added/changed: (method + path, one line each — copy the final contract if it differs from this file)

Decisions made: (anything the document did not specify, and what you chose)

Tests: command run, result (passed/failed counts)

Definition of Done: (copy the checklist with [x]/[ ] — any [ ] must have a reason)

Frontend notes: (anything the frontend team must know; "none" if nothing)

Chunk N complete. Reply "continue" to start Chunk N+1.
```

After Chunk 7, replace the last line with: `All chunks complete.`
