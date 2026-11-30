# Reconciliation of CODEX_WORKFLOW.md sections 4 and 5 — through Chunk 7

This is the verified current contract after post-MVP Chunk 7. The root workflow
explicitly limits edits to `code/backend/` while asking for corrections to its
own sections 4–5. These corrections are maintained here and in
`API_DOCUMENTATION.md` to preserve that scope boundary. Chunk 1's historical
findings remain in `CHUNK_1_REPORT.md`.

## Section 4 — current shared response shapes

- `UserMinimal`: `id`, `username`, `full_name`, nullable `profile_picture_url`.
  These fields already existed in nested posts before Chunk 2.
- `UserListItem`: `UserMinimal` plus boolean `is_following` and `is_me`.
- Public profile (`UserProfile` in code; called `UserPublic` in the roadmap):
  `id`, `username`, `full_name`, nullable `bio` and `profile_picture_url`,
  `post_count`, `destinations_visited`, `followers_count`, `following_count`,
  `is_following`, `is_me`. Visited destinations include nullable `country`.
- `PostPublic`: `id`, `user: UserMinimal`, `content`, nullable `image_url`,
  `destination: {id, name, country}`, `created_at`, `like_count`, `comment_count`,
  `liked_by_me`, `saved_by_me`. Nested `country` already existed. Like count and
  viewer state are computed in batches; `comment_count` is the real grouped
  count of comments for each post.
- `CommentPublic`: `id`, `post_id`, `user: UserMinimal`, trimmed `content`,
  `created_at`. Comment lists use `{"items": [CommentPublic], "total": N}`.
- `NotificationPublic`: `id`, `type`, `actor: UserMinimal`, nullable
  `post: {id, content_preview, image_url}`, nullable `comment_id`, `is_read`,
  UTC `created_at`. Post is null for follows; comment ID only set for comments.
  Preview uses the first 100 characters plus `…` when truncated.
- Register and GET `/users/me` return exactly `id`, `username`, `email`,
  `full_name`. PATCH `/users/me` returns the extended public profile with
  `is_me=true`, using the authenticated user as viewer.
- Feed, profile posts, and saved posts return `{"items": [PostPublic], "total": N}`.
  Existing user lists stay bare arrays; suggestions use the explicit roadmap
  exception of a bare array with `mutual_count` added to `UserListItem`.

## Section 5 — current endpoint corrections

There are now 37 API endpoints and a static upload mount.

| Endpoint number(s) in root workflow | Verified current behavior |
| --- | --- |
| 1–6 | Paths/status/auth match. GET `/users/me` has exactly four auth fields. PATCH fields may be omitted; explicit null `full_name` gives 422; nullable fields may be cleared. PATCH additionally returns follower counts and viewer flags. |
| 7, 12, 13, 33 | Optional auth. Bare `UserListItem[]`; `skip=0`, `limit=100`, maximum 100. Ordered by user ID ascending; destination travelers remain distinct. Missing target user/destination gives 404. |
| 8 | Auth required. Bare array of `UserListItem` plus `mutual_count`; `limit=10`, maximum 50. Excludes self and already-followed users. Mutual candidates rank by mutual count descending, post count descending, ID ascending. Remaining slots use zero-mutual candidates ordered by most recent post, post count, ID (non-posters last). |
| 10 | Optional auth. Public profile now includes aggregate follower/following counts and viewer flags. Anonymous flags are both false. Missing user gives 404. |
| 9 | Auth required. Saved posts return the envelope, `skip=0`, `limit=20`, maximum 50. Sorted by save timestamp then save ID, both descending; repeated saves preserve order, unsave/re-save refreshes it. Only the current user's saves are returned. |
| 11 | Optional auth. Profile posts return the envelope; `skip=0`, `limit=20`, maximum 50. Only the selected user's posts, ordered by `created_at DESC, id DESC`. Unknown user gives 404; an existing empty profile gives an empty envelope. |
| 14 | JPEG, PNG, WebP, GIF accepted, maximum 5 MiB. Invalid filename/type/size gives 400; missing/invalid multipart field gives 422. Extension mismatches are normalized to the accepted MIME type. UPLOAD_DIR controls physical storage; URL paths stay unchanged. |
| 15 | Content 1–2000 characters; trimmed destination name 1–255; nullable image URL up to 500. Name matched case-insensitively. New destinations get best-effort geocoding when enabled; existing destinations are reused without geocoding. Returns current `PostPublic`. |
| 16, 17 | Optional auth. Return enriched `PostPublic`; general post list remains an unpaginated bare array ordered by `created_at DESC`. |
| 32 | Optional auth. Bare `PostPublic[]` with `skip=0`, `limit=100`, maximum 100; newest timestamp then ID descending. Missing destination 404; beyond-end offset returns an empty array. |
| 19–22 | Auth required. Like/unlike return `post_id`, `like_count`, `liked_by_me`; save/unsave return `post_id`, `saved_by_me`. All return 200 idempotently, 404 for unknown posts, 401 without valid auth. Unique user/post pairs; user/post deletions cascade. |
| 23 | Auth required. POST comments accepts trimmed content of 1–500 characters, returning 201 `CommentPublic`. Unknown post 404, invalid content 422. |
| 24 | Public GET comments; envelope, oldest timestamp then ID ascending, `skip=0`, `limit=20`, max 50. Unknown post 404; existing empty post returns empty items/zero total. |
| 25 | Auth required. DELETE comment permits author or post owner, returns 204 without body; 403 for other users, 404 for missing/already-deleted comments. |
| 18, 26, 27 | Existing statuses/permissions preserved: owner-only post deletion 204; follow 201; unfollow 204. Duplicate/self-follow 400; missing target/follow 404. |
| 28 | Auth required. Envelope with `skip=0`, `limit=20`, existing maximum 100 preserved. Ordered by `created_at DESC, id DESC`; own posts excluded unless `include_own=true`. Follows are queried live, including total, without caching. |
| 29, 31 | Public. Search returns `DestinationMinimal[]`; detail has `id`, `name`, nullable `country`, `latitude`, `longitude`, and live `post_count` / distinct-author `traveler_count`. |
| 30 | Public. Popular destinations return a bare array of `{id, name, country, post_count}`, ordered by post count descending then ID ascending; `limit=10`, maximum 50. Zero-post destinations are included after active destinations. |
| 34 | Auth required. Notifications return `{items, total, unread_count}`, only caller-owned rows, newest timestamp/ID descending. `skip=0`, `limit=20`, max 50; optional `unread_only=false`. Total respects the filter; unread count is caller-wide and independent of pagination. |
| 35 | Auth required. Returns caller-owned `unread_count`. |
| 36 | Auth required. Mark own notification read idempotently; return 200 `NotificationPublic`. Missing or someone else's notification returns 404. |
| 37 | Auth required. Read all returns `{updated: N}` counting only newly marked caller-owned notifications; repeat returns zero. |
| Static route | Public `/uploads/images/{filename}` serves uploaded bytes; missing file gives 404. |

Optional-auth routes allow an absent header; a valid Bearer token loads the
viewer; any present invalid/expired/empty/non-Bearer header gives 401. Other
public routes do not inspect tokens yet. Protected routes require a valid token.

Negative skip or limits outside the specified range give 422. Login validates
username minimum three characters and password minimum eight; invalid input
gives 422, valid-shaped incorrect credentials give 401. Service errors use
`{"detail": "message"}`; validation errors use FastAPI's `{"detail": [...]}`.

All 37 API endpoints are complete through Chunk 7. GIF support and the
2000-character post-content cap are enforced. Registration checks the 72-byte
bcrypt password limit; full names fit the 255-character database field and
emails are validated. Non-debug startup rejects empty/default JWT secrets;
CORS accepts comma-separated explicit frontend origins. The final API reference
and exported OpenAPI include service errors and optional-auth semantics. Country and
coordinates remain nullable on geocoding failure, timeout, disabled flag, or
busy/rate-limited requests. Manual backfill fills missing fields and is not run
automatically. New follows,
likes, and comments create notifications transactionally, excluding self-actions;
undo removes them and re-like creates a fresh unread notification. Existing
actions are not backfilled. Notifications cascade on post, comment, actor, or
recipient deletion as applicable. Comments cascade when a post or author is deleted.
Every post-returning endpoint now uses the same batched post-response helper; anonymous viewer flags are false. No existing field,
endpoint, or query parameter was removed or renamed.
