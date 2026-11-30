# TravelSphere — Frontend Integration Guide

Everything the frontend team needs to build against the TravelSphere backend: setup, authentication, response shapes, every endpoint (37 + image serving), a screen-by-screen map of which endpoints each page uses, and UI behavior notes.

**Backend status:** all backend work is complete and tested (37 API endpoints, JWT auth, likes, saves, comments, notifications, destination discovery).

> **Source of truth:** if this guide and the running backend ever disagree, the backend wins. Check `code/backend/API_DOCUMENTATION.md`, the exported `code/backend/openapi.json`, or the live interactive docs at `http://localhost:8000/docs` (FastAPI Swagger UI). Report any mismatch to the backend developer.

---

## 1. Setup

**Run the backend locally** (backend developer will normally do this for you):
```
cd code/backend
uv run alembic upgrade head
uv run uvicorn app.main:app --reload      # http://localhost:8000
```

**Base URLs**
- API: `http://localhost:8000/api/...`
- Images: `http://localhost:8000/uploads/images/<file>`

**Dev proxy (Vite):** the existing `vite.config.js` proxies `/api` and `/uploads` to `http://localhost:8000`, so in development you can call relative URLs like `/api/feed` and render `<img src="/uploads/images/x.jpg">` without CORS problems. For production, use an env variable such as `VITE_API_URL` and prefix it to API calls **and** image URLs.

**CORS:** the backend only accepts origins listed in its `FRONTEND_ORIGIN` setting (comma-separated). If the browser shows a CORS error from a deployed site, send the backend developer the exact frontend origin to add.

**Generating types (optional):** `openapi.json` can be fed to a generator such as `openapi-typescript` to get typed request/response shapes.

---

## 2. Conventions

- **Auth header:** `Authorization: Bearer <access_token>`.
- **Three auth levels:**
  - *public* — no token needed.
  - *optional* — works without a token; with a valid token the response also includes personalized fields (`is_following`, `is_me`, `liked_by_me`, `saved_by_me`). Without a token those are `false`. **A token that is present but invalid/expired returns `401`** — so on any `401`, clear the stored token and send the user to login.
  - *auth* — token required, `401` otherwise.
- **Errors:** `{"detail": "message"}`. Validation errors are `422` (the `detail` may be a list of field errors).
- **IDs** are integers. **Timestamps** are UTC ISO 8601 strings (`2026-09-02T08:15:00Z`).
- **Pagination:**
  - New list endpoints: `?skip=0&limit=20` (max `limit=50`) → `{"items": [...], "total": N}`.
  - Older list endpoints return a **bare array** and accept optional `skip`/`limit` (default and max `limit=100`).
  - Which is which is marked on every endpoint below.
- **Image URLs** (`image_url`, `profile_picture_url`) are paths like `/uploads/images/<uuid>.jpg`. Prefix your API origin in production.
- **Nullable fields:** `bio`, `profile_picture_url`, `image_url`, and destination `country` / `latitude` / `longitude` can all be `null`. Always render a fallback.

---

## 3. Response Shapes

```jsonc
// UserMinimal — nested inside posts, comments, notifications
{ "id": 4, "username": "amychen", "full_name": "Amy Chen", "profile_picture_url": null }

// UserListItem — people lists, search, suggestions (UserMinimal + viewer flags)
{ "id": 4, "username": "amychen", "full_name": "Amy Chen", "profile_picture_url": null,
  "is_following": true, "is_me": false }

// UserPublic — profile page
{ "id": 4, "username": "amychen", "full_name": "Amy Chen", "bio": "…", "profile_picture_url": null,
  "post_count": 12,
  "destinations_visited": [ { "id": 5, "name": "Kyoto, Japan" } ],
  "followers_count": 8, "following_count": 5,
  "is_following": false, "is_me": false }

// PostPublic — every endpoint that returns posts
{ "id": 10,
  "user": { "id": 1, "username": "amychen", "full_name": "Amy Chen", "profile_picture_url": null },
  "content": "…", "image_url": "/uploads/images/x.jpg",
  "destination": { "id": 5, "name": "Kyoto, Japan", "country": "Japan" },
  "created_at": "2026-09-02T08:15:00Z",
  "like_count": 3, "comment_count": 1, "liked_by_me": false, "saved_by_me": false }

// CommentPublic
{ "id": 21, "post_id": 10,
  "user": { "id": 3, "username": "priya", "full_name": "Priya Nair", "profile_picture_url": null },
  "content": "Adding this to my list!", "created_at": "2026-09-02T09:00:00Z" }

// NotificationPublic
{ "id": 55, "type": "like",              // "follow" | "like" | "comment"
  "actor": { "id": 3, "username": "priya", "full_name": "Priya Nair", "profile_picture_url": null },
  "post": { "id": 10, "content_preview": "Sunrise at Angkor Wat was un…", "image_url": null },  // null for "follow"
  "comment_id": null,                    // set only for "comment"
  "is_read": false, "created_at": "2026-09-02T09:05:00Z" }

// Paginated<T>
{ "items": [ /* T */ ], "total": 34 }
```

---

## 4. Authentication Flow

1. **Register:** `POST /api/auth/register` → `201`. This does **not** log the user in.
2. **Login:** `POST /api/auth/login` → `{ "access_token", "token_type": "bearer" }`. Store the token (`localStorage` is fine for this project) and keep it in your auth context.
3. **Attach the header** to every request via a single axios/fetch wrapper (interceptor) — including the *optional-auth* endpoints, so `is_following`, `liked_by_me`, etc. are personalized.
4. **Who am I:** on app load, if a token exists, call `GET /api/users/me`. A `401` means the token expired → clear it and go to login.
5. **Logout:** `POST /api/auth/logout` (optional — it is stateless) and always delete the stored token on the client.
6. **Validation to mirror in forms:** username 3–30 chars; valid email; password 8–72 UTF-8 bytes; full name ≤ 255 chars; post content ≤ 2000 chars; comment 1–500 chars (trimmed); destination name ≤ 255 chars.

---

## 5. Screen → Endpoint Map

| Screen / feature | Endpoints used |
|---|---|
| **Register** | `POST /api/auth/register` |
| **Login** | `POST /api/auth/login`, then `GET /api/users/me` |
| **App shell / navbar** | `GET /api/users/me`, `GET /api/notifications/unread-count` (poll for the bell badge) |
| **Feed (home)** | `GET /api/feed`; like/save buttons → `POST/DELETE /api/posts/{id}/like` and `/save`; "Suggested travelers" sidebar → `GET /api/users/suggestions` + `POST /api/follows` |
| **Create post** | `POST /api/uploads/images` (optional image) → `POST /api/posts`; destination autocomplete → `GET /api/destinations?search=` |
| **Post detail** | `GET /api/posts/{post_id}`, `GET /api/posts/{post_id}/comments`, `POST /api/posts/{post_id}/comments`, `DELETE /api/comments/{id}`, `DELETE /api/posts/{id}` (owner only), like/save |
| **Own profile** | `GET /api/users/{my_id}`, `GET /api/users/{my_id}/posts`, `PATCH /api/users/me`, `POST /api/uploads/images` (avatar) |
| **Other traveler's profile** | `GET /api/users/{id}`, `GET /api/users/{id}/posts`, follow/unfollow → `POST /api/follows` / `DELETE /api/follows/{id}` |
| **Followers / Following lists** | `GET /api/users/{id}/followers`, `GET /api/users/{id}/following` (each row has `is_following` for an inline follow button) |
| **Find travelers (search)** | `GET /api/users?search=` |
| **Explore / destination search** | `GET /api/destinations?search=`, `GET /api/destinations/popular` |
| **Destination page** | `GET /api/destinations/{id}`, `GET /api/destinations/{id}/posts`, `GET /api/destinations/{id}/travelers` |
| **Saved posts** | `GET /api/users/me/saved` |
| **Notifications page** | `GET /api/notifications`, `POST /api/notifications/{id}/read`, `POST /api/notifications/read-all` |

---

## 6. UI Behavior Notes

- **Follow/unfollow** is a toggle on `is_following`. After a successful call, flip the button locally; the feed will reflect the change on its next fetch (refetch the feed if the user returns to it).
- **Likes and saves are idempotent.** Safe to update the UI optimistically and roll back only on an error. Use the `like_count` / `liked_by_me` in the response to correct the UI.
- **Feed excludes your own posts** by default. Pass `include_own=true` if you want them shown.
- **Empty states:** a new user's feed is `{"items": [], "total": 0}` — show "Follow travelers to see their posts" and surface suggestions.
- **"Load more":** use `skip` = number of items already loaded, and stop when `items.length` loaded ≥ `total` (for envelope endpoints). For bare-array endpoints, stop when a page returns fewer than `limit` items.
- **Image upload is two steps:** upload the file → receive `{ "url": "/uploads/images/..." }` → send that URL as `image_url` (post) or `profile_picture_url` (profile). Allowed types: JPEG, PNG, WebP, GIF; max 5 MiB. Use `multipart/form-data` with field name `file` (don't set the `Content-Type` header manually; let the browser add the boundary).
- **Destinations are created by posting.** There is no "create destination" endpoint — the user types a destination name in the create-post form and the backend finds or creates it (case-insensitive).
- **Maps:** destination `latitude`/`longitude` come from OpenStreetMap geocoding and can be `null`. Only render a map pin when both exist. **Wherever you display geocoded location data, show the attribution "© OpenStreetMap contributors"** (required by the provider).
- **Notifications are polling-based** (no websockets). Poll `GET /api/notifications/unread-count` every 30–60 seconds while the user is logged in, and fetch the full list when they open the notifications page. Undoing an action (unfollow, unlike, deleting a comment) removes its notification, so the list can shrink between fetches.
- **Notification links:** `follow` → the actor's profile; `like`/`comment` → the post in `post.id` (for `comment`, you may scroll to `comment_id`).
- **Permissions in the UI** (the backend enforces them regardless): show *Delete post* only when `post.user.id` equals the logged-in user's id; show *Delete comment* when the comment's `user.id` is you **or** the post's owner is you; hide the follow button when `is_me` is `true`.
- **Deleted/unknown resources** return `404`; handle with a "not found" view.

**Error handling cheat sheet**

| Status | Meaning | Typical UI action |
|---|---|---|
| `400` | Duplicate or rule violation (username/email taken, already following, self-follow, bad upload) | Show `detail` inline |
| `401` | Missing/invalid/expired token | Clear token, redirect to login |
| `403` | Not allowed (deleting someone else's post/comment) | Show "not allowed" message |
| `404` | Resource not found (or not yours, for notifications) | Not-found view |
| `422` | Validation failed | Show field-level errors |

---

## 7. What Changed for Existing Pages

If pages were built against the earlier API, these are the (additive) changes — nothing was removed or renamed:

- **Posts** gain `like_count`, `comment_count`, `liked_by_me`, `saved_by_me`; the nested `user` now includes `full_name`; nested `destination` includes `country`.
- **Profile** (`GET /api/users/{id}`) gains `followers_count`, `following_count`, `is_following`, `is_me`.
- **People lists** (followers, following, user search, destination travelers) now return `UserListItem` (adds `is_following`, `is_me`).
- **Destination detail** gains `post_count`, `traveler_count`; `country`/`latitude`/`longitude` may be `null`.
- **Feed** returns `{items, total}` and accepts `include_own`.
- **Uploaded images** now load correctly from `/uploads/images/<file>`.

**New endpoints with no frontend yet:** likes, saves, saved list, comments, notifications (4), user posts, traveler suggestions, popular destinations.

---

## 8. API Reference

**Global rules**
- Base path `/api`. JSON in, JSON out (uploads are `multipart/form-data`).
- Auth: `Authorization: Bearer <access_token>`. *Public* = no token needed. *Optional auth* = works anonymously, and returns viewer-specific fields (`is_following`, `is_me`, `liked_by_me`, `saved_by_me`) as `false` unless a valid token is sent; a present-but-invalid token returns `401`. *Auth* = token required, `401` without it.
- Errors: `{"detail": "message"}`. Validation errors are `422`.
- Pagination: new list endpoints take `?skip=0&limit=20` (max `limit=50`) and return `{"items": [...], "total": N}`. Older list endpoints stay bare arrays with optional `skip`/`limit` (default `limit=100`, max `100`).
- Shapes (`UserMinimal`, `UserListItem`, `UserPublic`, `PostPublic`, `CommentPublic`, `NotificationPublic`, `Paginated<T>`) are defined in section 3 and alongside the endpoints below.


### Endpoint index

| # | Method | Path | Auth |
|---|---|---|---|
| 1 | GET | /api/health | public |
| 2 | POST | /api/auth/register | public |
| 3 | POST | /api/auth/login | public |
| 4 | POST | /api/auth/logout | auth |
| 5 | GET | /api/users/me | auth |
| 6 | PATCH | /api/users/me | auth |
| 7 | GET | /api/users?search= | optional |
| 8 | GET | /api/users/suggestions | auth |
| 9 | GET | /api/users/me/saved | auth |
| 10 | GET | /api/users/{user_id} | optional |
| 11 | GET | /api/users/{user_id}/posts | optional |
| 12 | GET | /api/users/{user_id}/followers | optional |
| 13 | GET | /api/users/{user_id}/following | optional |
| 14 | POST | /api/uploads/images | auth |
| 15 | POST | /api/posts | auth |
| 16 | GET | /api/posts | optional |
| 17 | GET | /api/posts/{post_id} | optional |
| 18 | DELETE | /api/posts/{post_id} | auth (owner) |
| 19 | POST | /api/posts/{post_id}/like | auth |
| 20 | DELETE | /api/posts/{post_id}/like | auth |
| 21 | POST | /api/posts/{post_id}/save | auth |
| 22 | DELETE | /api/posts/{post_id}/save | auth |
| 23 | POST | /api/posts/{post_id}/comments | auth |
| 24 | GET | /api/posts/{post_id}/comments | public |
| 25 | DELETE | /api/comments/{comment_id} | auth (author or post owner) |
| 26 | POST | /api/follows | auth |
| 27 | DELETE | /api/follows/{followed_id} | auth |
| 28 | GET | /api/feed | auth |
| 29 | GET | /api/destinations?search= | public |
| 30 | GET | /api/destinations/popular | public |
| 31 | GET | /api/destinations/{destination_id} | public |
| 32 | GET | /api/destinations/{destination_id}/posts | optional |
| 33 | GET | /api/destinations/{destination_id}/travelers | optional |
| 34 | GET | /api/notifications | auth |
| 35 | GET | /api/notifications/unread-count | auth |
| 36 | POST | /api/notifications/{notification_id}/read | auth |
| 37 | POST | /api/notifications/read-all | auth |
| – | GET | /uploads/images/{filename} (static file, not under /api) | public |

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
