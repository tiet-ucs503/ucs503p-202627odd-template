# TravelSphere Frontend — Integration & Completion Workflow

The backend is finished (37 API endpoints, tested). This workflow takes the **existing** React frontend from "mostly connected, with known issues" to "every backend feature has a working screen".

It is written so it can be handed to a coding agent (or followed by hand) **one chunk at a time**.

**Companion file:** `FRONTEND_API_GUIDE.md` is the API contract (every endpoint, request/response shape, error codes, UI behavior notes). Read it before starting. Where this workflow says "endpoint #N" or names an endpoint, the details are in that guide. If the guide and the running backend disagree, the backend wins (check `http://localhost:8000/docs`) and the mismatch goes in the chunk report.

---

## 0. Operating Rules (read first, obey always)

**Scope**
- Work **only** in `code/frontend/`. Do **not** edit anything in `code/backend/` or elsewhere. If the backend needs a change, record it under **Backend requests** in the chunk report and work around it; never edit backend code.
- **Preserve the approved visual design.** Do not redesign or replace existing components, layouts, typography (Playfair Display + Plus Jakarta Sans), colors, or the intro experience. New UI (like/save buttons, comments, notification bell, etc.) must be built from the existing design language in `src/App.css` and match `PostCard`, `Navbar`, and the existing pages: same fonts, spacing, borders, hover/elevation style, Framer Motion usage. Look at how existing components are styled **before** writing new ones.
- Keep the stack: React, Vite, JavaScript, React Router DOM, Axios, Framer Motion, vanilla CSS. **Do not add libraries** (no Tailwind, no UI kits, no map libraries, no state libraries) unless a chunk explicitly allows it.
- Do not touch `src/components/intro/` or `src/data/introCanvasData.js` except where Chunk 7's optional stretch says so.

**Autonomy**
- You have full permission to create/edit files in `code/frontend/`, run `npm install` (only for dependencies already in `package.json`), `npm run dev`, `npm run build`, and `npm run lint` if it exists.
- **Do not ask for permission or confirmation during a chunk.** No "should I proceed?", no "which option do you prefer?". If something is ambiguous, follow this document; if it is silent, choose the simplest option that fits the existing code and list it under **Decisions made** in the report.
- Do not run `git commit`, `git push`, or change branches.

**Stop protocol (strict)**
- Do **exactly one chunk**, then **stop**. Never start the next chunk on your own.
- Finish each chunk with the **Chunk Report** (section 6), then end with exactly:
  `Chunk N complete. Reply "continue" to start Chunk N+1.`
- The only reason to stop mid-chunk is a hard blocker you cannot resolve (e.g. the backend is unreachable). Say what blocked you and what you tried.

**Verification (every chunk)**
- `npm run build` must succeed with no errors.
- Test against the **real backend** (`http://localhost:8000`, started by the backend developer with `uv run uvicorn app.main:app --reload`). The Vite dev server already proxies `/api` and `/uploads`. If the backend is not running, say so in the report and mark runtime checks as "not verified" instead of claiming they passed.
- Each chunk lists a **Manual test script**. Run it (or, if you cannot run a browser, state clearly which steps were not exercised). Never claim a feature works without having exercised it.
- No new `console.error`/unhandled promise rejections introduced by your changes.

**Cross-cutting rules (apply in every chunk)**
1. **API calls live only in `src/api/*.js`.** Components never call Axios directly.
2. **Always send the token** via the existing `client.js` interceptor, including on *optional-auth* endpoints, so `is_following`, `liked_by_me`, `saved_by_me`, and `is_me` are personalized.
3. **401 handling** (implemented once, in Chunk 1, in `client.js` + `AuthContext`): if a request that carried a token returns `401`, clear the stored token, reset auth state, and redirect to `/login`. Do not retry in a loop.
4. **Every data-driven screen has loading, error (with Retry), and empty states.** Reuse the existing patterns from `FeedPage`.
5. **Errors** are always shown through `formatError.js`.
6. **Image URLs** always go through `mediaUrl.js`. Missing images/avatars get a fallback (initials or neutral placeholder), never a broken image icon.
7. **Anonymous users** who click an action that needs auth (like, save, comment, follow) are sent to `/login` and returned to the page afterward if the existing router setup makes that simple.
8. **Never show a control the user cannot use**: hide follow when `is_me`; show delete post only for the post's author; show delete comment only for the comment's author or the post's owner (the backend enforces this regardless).

---

## 1. Current State (from the frontend team's own audit)

**Already built:** intro canvas + landing, Explore (ALL / DESTINATIONS / STORIES / EXPLORERS), register/login with JWT in LocalStorage and session restore, protected routes, responsive Navbar, personalized Feed, Create Post with image upload, Post detail with owner delete, Profile (view/edit, followers/following, follow), Destination detail (Stories + Travelers tabs).

**Routes today:** `/`, `/login`, `/register`, `/explore`, `/feed` (protected), `/create-post` (protected), `/post/:postId`, `/profile/:userId`, `/destination/:destinationId`.

**Routes added by this workflow:** `/saved` (protected, Chunk 3), `/notifications` (protected, Chunk 5).

**Environment:** `VITE_API_BASE_URL` (keep this name).

**Known issues to fix (Chunk 1 unless noted):**

| # | Issue | Fix |
|---|---|---|
| 1 | Components read `post.destination_name`; the API returns `post.destination` | Read `post.destination.name` / `.id` / `.country` |
| 2 | Images were 404 (backend now serves `/uploads/images/<file>`) | Verify `mediaUrl.js` loads posts' and avatars' images |
| 3 | Blank destination allowed; backend requires it | Make it required in the Create Post form |
| 4 | Explore follow state not populated | Use `is_following` from the API |
| 5 | Destination descriptions expected; backend has none | Remove; show country and counts instead |
| 6 | User `bio` expected in lists; lists don't include it | Stop reading it in lists |
| 7 | Profile posts filtered from the global list | Chunk 2: use `GET /api/users/{id}/posts` |
| 8 | Post create/delete navigates to `/` (now the intro) | Navigate to `/feed` or `/post/{id}` |
| 9 | Registration accepts passwords shorter than backend's minimum | Require 8 to 72 UTF-8 bytes |
| 10 | Cannot clear an existing profile picture | Chunk 2 (depends on a backend behavior; see there) |

---

# CHUNK 1 — Align Existing Pages With the Backend

**Goal:** everything that already exists works correctly against the real backend. No new features.

**Backend endpoints involved:** all existing ones (see `FRONTEND_API_GUIDE.md` section 8).

**Tasks**
1. **Audit the API layer.** Open each file in `src/api/` and compare every function's path, parameters, and how its result is used against the guide. Fix mismatches. Specifically confirm: `GET /api/feed` returns `{items, total}`; list endpoints for users/destinations return bare arrays; the create-post request sends `destination_name` (that is correct for the **request**; only the **response** uses a `destination` object).
2. **Issue 1:** search all of `src/` for `destination_name` reads and replace with `post.destination?.name`; destination links go to `/destination/${post.destination.id}`. Do not change the *request* field name.
3. **Issue 3:** destination is required in Create Post (trim whitespace, max 255); content required (trim, max 2000). Show inline validation errors.
4. **Issue 9:** registration validation mirrors the backend: username 3–30, valid email, password 8–72 bytes, full name ≤ 255.
5. **Issue 8:** after creating a post go to `/post/{id}` (or `/feed`); after deleting on the post detail page go to `/feed`; deleting from a list stays on the page and removes the item locally. Search for any remaining `navigate('/')`.
6. **Issue 4:** in Explore (EXPLORERS) and anywhere else a user list renders a follow button, take the initial state from `is_following`; hide the button when `is_me` is true.
7. **Issues 5 and 6:** remove reads of `destination.description` and `user.bio` in list views. For destinations show country and, where available on the detail page, `post_count`/`traveler_count`. Keep the layout intact (don't leave empty gaps).
8. **Issue 2:** verify avatars and post images load from `/uploads/images/...` through `mediaUrl.js` in dev. Add fallbacks for missing/failed images (initials for avatars, neutral block for post images).
9. **401 handling** as described in the cross-cutting rules (response interceptor in `client.js`, state reset in `AuthContext`).
10. Replace any leftover hard-coded sample data in Explore **only where a real API call already exists** for the same content; the editorial showcase content may stay.
11. Remove dead code and unused imports you touched. Keep behavior identical otherwise.

**Manual test script**
1. Register with a 5-character password → blocked client-side. Register with a valid one → success → login → lands on `/feed`.
2. Create a post with text + destination + image → redirected to the post → image loads → destination chip shows the name and links to the destination page.
3. Try to create a post with no destination → inline error, no request sent.
4. Explore → follow a traveler → button flips; reload → state persists (comes from `is_following`).
5. Delete your post from its detail page → lands on `/feed`.
6. Manually corrupt the token in LocalStorage and reload → redirected to `/login`, no error loop.

**Done when**
- [ ] No component reads `destination_name` from a response
- [ ] Create Post and Register validation match the backend
- [ ] Follow state is correct on Explore after reload
- [ ] No navigation to `/` after post actions
- [ ] Images load (or show a fallback)
- [ ] 401 handled globally
- [ ] `npm run build` passes; manual test script run

---

# CHUNK 2 — Profiles, Follows & Feed Completion

**Goal:** the core social loop is complete: find travelers → follow → see their posts in the feed and on their profile; follower/following lists are interactive.

**Backend endpoints:** `GET /api/users/{user_id}`, `GET /api/users/{user_id}/posts`, `GET /api/users/{user_id}/followers`, `GET /api/users/{user_id}/following`, `GET /api/users?search=`, `GET /api/users/suggestions`, `POST /api/follows`, `DELETE /api/follows/{followed_id}`, `GET /api/feed`, `PATCH /api/users/me`, `POST /api/uploads/images`.

**Tasks**
1. **Profile data (issue 7):** `ProfilePage` loads the profile from `GET /api/users/{id}` and shows `post_count`, `followers_count`, `following_count`, `is_following`, `is_me`, and `destinations_visited` (as small links to `/destination/{id}`) directly from that response. **Stop fetching global posts and filtering.**
2. **Profile posts:** use `GET /api/users/{id}/posts?skip=&limit=20` (returns `{items, total}`) with a **Load more** control. Add `getUserPosts(userId, {skip, limit})` to `src/api/users.js`.
3. **Follow button:** extract (or reuse, if one exists) a single `FollowButton` component taking `userId`, `initialIsFollowing`, and an optional `onChange(newState)`. It calls `POST /api/follows` / `DELETE /api/follows/{id}`, updates optimistically, rolls back on error, and is hidden when `is_me`. Use it on Profile, Explore, and in the lists below.
4. **Counts stay in sync:** when the viewer follows/unfollows from a profile, update that profile's `followers_count` locally by ±1.
5. **Followers/Following lists:** render the `UserListItem[]` responses with avatar, name, `@username`, and a `FollowButton` per row (hidden for yourself). Optional `skip`/`limit` is supported; use the default and add "Load more" only if the page returns exactly `limit` items.
6. **Feed:** add **Load more** (feed returns `{items, total}`; stop when loaded ≥ total). Keep the initial 20. Refetch the feed when the user navigates back after following/unfollowing someone (simplest: refetch on mount; no cache).
7. **Feed empty state:** when `total` is `0`, show "Follow travelers to see their posts here" and a **Suggested travelers** panel using `GET /api/users/suggestions?limit=6` (each with `FollowButton` and, if present, "N mutual connections" from `mutual_count`). The panel may also appear as a side/secondary section when the feed has items, if it fits the existing layout; otherwise only in the empty state.
8. **Profile edit (issue 10):** profile picture upload is two steps (upload → send the returned `url` as `profile_picture_url` in `PATCH /api/users/me`). Add a **Remove photo** action that sends `profile_picture_url: null`. **Test it against the real backend.** If the picture is cleared, great. If the backend keeps the old picture, do not loop or work around it: leave the control hidden, and record it under **Backend requests**.
9. **Search:** user search (Explore EXPLORERS / any search box) uses `GET /api/users?search=` with debounce (about 300 ms) and shows `FollowButton` per result.

**Manual test script**
1. Log in as user A. Open user B's profile (not followed): counts, posts, and **Follow** shown. Follow → button flips, B's `followers_count` +1 immediately.
2. Open `/feed` → B's posts appear (newest first). Unfollow B → return to feed → B's posts are gone.
3. Profile with more than 20 posts → **Load more** appends without duplicates.
4. Followers list of B → rows have working follow buttons; your own row has none.
5. New user with an empty feed → empty state with suggestions; following a suggestion works.
6. Edit profile: change bio, upload an avatar, then Remove photo (note result).

**Done when**
- [ ] Profile uses the profile-posts endpoint and shows counts and visited destinations
- [ ] One shared `FollowButton` used everywhere, optimistic with rollback
- [ ] Followers/Following lists interactive
- [ ] Feed paginated, with empty state and suggestions
- [ ] Remove-photo behavior tested and reported
- [ ] `npm run build` passes; manual test script run

---

# CHUNK 3 — Likes & Saved Posts

**Goal:** users can like and save posts from anywhere posts appear, and view their saved posts.

**Backend endpoints:** `POST/DELETE /api/posts/{post_id}/like`, `POST/DELETE /api/posts/{post_id}/save`, `GET /api/users/me/saved`. Every post already includes `like_count`, `comment_count`, `liked_by_me`, `saved_by_me`.

**Tasks**
1. Create `src/api/interactions.js` with `likePost`, `unlikePost`, `savePost`, `unsavePost`; add `getSavedPosts({skip, limit})` to `users.js` (or the interactions module).
2. Create reusable `LikeButton` and `SaveButton` components (icon buttons with `aria-label` and `aria-pressed`). Props: `postId`, initial state/count, optional `onChange`. Behavior: optimistic toggle; the **server response is the source of truth** (set the count and state from the returned `like_count` / `liked_by_me` / `saved_by_me`); roll back on error; disable while a request is in flight to avoid double-taps. The calls are idempotent, so retrying is safe.
3. Put them on `PostCard` and `PostDetailPage`. `PostCard` also shows `comment_count` (a link to the post detail). Preserve the existing card layout; add the action row in the style of the existing card details.
4. Anonymous users clicking like/save → `/login` (cross-cutting rule 7). Counts are visible to everyone.
5. **Saved page:** new protected route `/saved` using `PostCard` in the existing grid/list style, **Load more** (`{items, total}`), empty state ("Nothing saved yet — save posts to find them later"). Add the link from the profile menu area/Navbar in the least intrusive way that fits the current responsive navbar.
6. Unsaving a post **on the Saved page** removes it from the list locally.

**Manual test script**
1. Like a post in the feed → count +1 and filled state; reload → still liked. Unlike → count −1.
2. Double-click rapidly → no inconsistent count.
3. Save a post → appears on `/saved`; unsave on `/saved` → disappears.
4. Open the same post as another user → their own `liked_by_me` is independent.
5. Log out → like button sends you to `/login`.

**Done when**
- [ ] Like and save work on PostCard and PostDetail with correct state after reload
- [ ] Rollback on failure verified (e.g. stop the backend, click, see the revert)
- [ ] `/saved` works with pagination and empty state
- [ ] Accessible labels on icon buttons
- [ ] `npm run build` passes; manual test script run

---

# CHUNK 4 — Comments

**Goal:** users can read and write comments on a post.

**Backend endpoints:** `GET /api/posts/{post_id}/comments` (`{items, total}`, oldest first), `POST /api/posts/{post_id}/comments`, `DELETE /api/comments/{comment_id}`.

**Tasks**
1. Create `src/api/comments.js` with `getComments(postId, {skip, limit})`, `createComment(postId, content)`, `deleteComment(commentId)`.
2. Build a `CommentSection` component for `PostDetailPage`: list (avatar, name linking to the profile, relative time, text), **Load more** for older pages (the first 20, oldest first), and a form at the bottom for logged-in users. Anonymous users see "Log in to comment" linking to `/login`.
3. Form rules: trim; 1–500 characters; show a character counter near the limit; disable submit while empty or sending; on success append the new comment locally and clear the field; show errors through `formatError`.
4. Delete: show a delete control only when the comment's `user.id` is the logged-in user **or** the post's `user.id` is the logged-in user. Confirm before deleting (match any existing confirmation style, or a simple inline confirm). Remove it locally on success.
5. Keep `comment_count` consistent: adjust the post's count locally on add/delete (the detail page and any card on the same page).
6. Handle `404` (post deleted meanwhile) with the not-found view.

**Manual test script**
1. Add a comment → appears at the bottom; count on the post +1; reload → persists.
2. Whitespace-only comment → blocked. 501 characters → blocked.
3. As the post owner, delete someone else's comment → works. As a third user, no delete control on others' comments.
4. A post with more than 20 comments → **Load more** works, no duplicates, order stays oldest first.
5. Logged out → no form, "Log in to comment".

**Done when**
- [ ] Create/list/delete comments with correct permission-based controls
- [ ] Pagination works; counts consistent
- [ ] Loading, empty, and error states present
- [ ] `npm run build` passes; manual test script run

---

# CHUNK 5 — Notifications

**Goal:** users see when someone follows them, likes their post, or comments on it.

**Backend endpoints:** `GET /api/notifications` (`{items, total, unread_count}`), `GET /api/notifications/unread-count`, `POST /api/notifications/{notification_id}/read`, `POST /api/notifications/read-all`.

**Tasks**
1. Create `src/api/notifications.js` with `getNotifications({skip, limit, unreadOnly})`, `getUnreadCount()`, `markRead(id)`, `markAllRead()`.
2. **Unread badge:** create a small `NotificationsContext` (or hook) that, while the user is authenticated, polls `GET /api/notifications/unread-count` every **45 seconds**, pauses while the tab is hidden (`document.visibilityState`), refreshes immediately when the tab becomes visible again, and **stops on logout**. Expose `unreadCount` and `refresh()`.
3. **Navbar bell:** add a bell icon with the unread badge (hide at 0; show `9+` above 9) linking to `/notifications`. Fit the existing desktop and mobile navbar styles; add an `aria-label` that includes the count.
4. **Notifications page** (`/notifications`, protected): list newest first with **Load more**, an **All / Unread** toggle, and a **Mark all as read** button. Row content by `type`:
   - `follow`: "**{actor.full_name}** started following you" → links to `/profile/{actor.id}`
   - `like`: "**{actor.full_name}** liked your post" + `post.content_preview` (and a small thumbnail when `post.image_url` exists) → links to `/post/{post.id}`
   - `comment`: "**{actor.full_name}** commented on your post" + preview → links to `/post/{post.id}`
   Unread rows are visually distinct (subtle, in the existing design language). Show relative time (create a small `timeAgo` helper in `utils/`).
5. Clicking a row marks it read (`POST .../read`), updates the row and the badge locally, and navigates. **Mark all as read** calls `read-all`, sets all rows read, and sets the badge to 0.
6. Opening the page does **not** auto-mark everything read.
7. Edge cases: a row whose `post` is `null` for like/comment is unlikely, but guard against it; a `404` on mark-read (notification removed because the action was undone) just removes the row locally.

**Manual test script**
1. User B follows user A; A's badge shows within ~45 s (or on tab refocus). A opens the page → "B started following you".
2. B likes and comments on A's post → two new rows with correct links.
3. B unlikes → after refetch the like notification is gone.
4. Click one row → it becomes read, badge decrements, navigation works. **Mark all as read** → badge disappears.
5. A likes their own post → no notification. Log out → polling stops (check the network tab).

**Done when**
- [ ] Bell and badge with polling that pauses when the tab is hidden and stops on logout
- [ ] Notifications page with filter, pagination, and correct links per type
- [ ] Mark-read and read-all update list and badge consistently
- [ ] `npm run build` passes; manual test script run

---

# CHUNK 6 — Destinations Upgrade

**Goal:** destination discovery uses the full backend: popular destinations, richer detail, and location info.

**Backend endpoints:** `GET /api/destinations?search=`, `GET /api/destinations/popular`, `GET /api/destinations/{destination_id}`, `GET /api/destinations/{destination_id}/posts`, `GET /api/destinations/{destination_id}/travelers`.

**Tasks**
1. Add `getPopularDestinations(limit)` to `src/api/destinations.js`.
2. **Explore:** the DESTINATIONS category (and ALL, where destinations appear) uses `popular` when no search term is entered and `?search=` (debounced) when the user types. Each destination card shows name, country, and `post_count` when available. Keep existing editorial layout.
3. **Destination detail:** show country, `post_count`, and `traveler_count` from the detail response. Stories tab: `GET .../posts` returns a **bare array**; paginate with `skip`/`limit=20` and a **Load more** shown only when a page returns exactly `limit` items. Travelers tab: `UserListItem[]` rows with `FollowButton` (hidden for yourself).
4. **Location (no map library):** if both `latitude` and `longitude` are non-null, show the coordinates (rounded to 2–3 decimals) and a **View on OpenStreetMap** link: `https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=10/{lat}/{lon}` (opens in a new tab with `rel="noopener noreferrer"`). Whenever location data is shown, include the text **© OpenStreetMap contributors** (required by the data provider). If either value is null, show nothing for location and no empty placeholder.
5. **Create Post destination input:** add debounced autocomplete using `GET /api/destinations?search=` (suggestions list; selecting fills the field). Free text must still be accepted (the backend creates the destination if it does not exist). Keep the field required.
6. Post chips everywhere link to the destination page using `post.destination.id`; show `country` next to the name when present.

**Manual test script**
1. Explore → DESTINATIONS with an empty search shows popular destinations ordered by activity; typing filters via search.
2. Create a post for a brand-new destination name → open its page: country/location may be filled shortly (geocoded by the backend) or null; the page renders correctly either way.
3. A destination with coordinates shows the OSM link and attribution; one without shows neither.
4. Destination with more than 20 posts → Load more works.
5. Create Post autocomplete suggests existing destinations; typing a new name still submits.

**Done when**
- [ ] Popular + search destinations on Explore
- [ ] Destination detail shows counts, optional location with attribution, paginated stories, interactive travelers
- [ ] Create Post autocomplete with free-text fallback
- [ ] `npm run build` passes; manual test script run

---

# CHUNK 7 — Polish, Full Regression & Release Readiness

**Goal:** the integrated app is consistent, accessible, documented, and ready to deploy. No new features (except the optional stretch).

**Tasks**
1. **State audit:** walk every page and confirm loading, error (with Retry), and empty states exist and look consistent. Fix gaps.
2. **Pagination audit:** every "Load more" disables while loading, hides when everything is loaded, and never duplicates items.
3. **Responsive pass** at 375 px, 768 px, and 1280 px widths on: Feed, Profile, Post detail (with comments), Notifications, Saved, Destination detail, Explore. Fix overflow, cramped action rows, and touch-target sizes (aim for at least 40 px) without changing the design language.
4. **Accessibility pass:** every icon-only button has an `aria-label`; toggles use `aria-pressed`; focus is visible; form errors are associated with fields; route changes keep focus sensible; the bell badge is announced.
5. **Auth robustness:** expired token on any page → login with no loops; protected routes behave on hard refresh; logging out clears notification polling and any per-user state.
6. **Cleanup:** remove unused components/imports, leftover `console.log`s, and any code reading fields that no longer exist.
7. **Frontend README** (`code/frontend/README.md`): what it is, env vars (`VITE_API_BASE_URL`), run/build commands, folder structure, the API layer conventions, and how it relates to `FRONTEND_API_GUIDE.md`.
8. **Production notes** (document in the README, do not deploy): set `VITE_API_BASE_URL` to the deployed API origin (used for API calls **and** image URLs); the backend's `FRONTEND_ORIGIN` must include the deployed frontend origin or the browser will block requests (CORS); because the app uses `BrowserRouter`, the static host needs an SPA fallback (all paths rewrite to `index.html`: e.g. Netlify `_redirects`, Vercel `rewrites`); add that config file if the host is known, otherwise document it.
9. **Full end-to-end manual run**, with two accounts in two browsers (or one normal and one private window): register both → create profiles → A posts with image at a new destination → B follows A → B's feed shows it → B likes, saves, and comments → A sees notifications → A opens the destination page → B unfollows A → B's feed no longer shows A's posts → A deletes the post → it disappears everywhere. Record pass/fail per step in the report.
10. **Optional stretch** (only if everything above passes and the time budget allows): feed the intro canvas some real content from `GET /api/posts?limit=…` (public) while **falling back to the existing sample data** if the request fails or returns too little. Do not alter the canvas visuals or interactions.

**Done when**
- [ ] State, pagination, responsive, and accessibility audits done and fixes applied
- [ ] README with production notes written
- [ ] Full two-user end-to-end run recorded
- [ ] `npm run build` passes with no warnings you introduced
- [ ] Backend requests list compiled for the backend developer

---

## 5. Out of Scope (do not build)

Redesigns or new visual themes; trips/itineraries; travel alerts; admin or moderation screens; analytics; direct messages; websockets or push notifications; map libraries or tile maps; any backend change; new dependencies not allowed by a chunk.

---

## 6. Chunk Report Format (output at the end of every chunk)

```
## Chunk N Report — <title>

Summary: 2–4 sentences.

Files added/changed: (list)

Backend endpoints used / newly wired: (method + path)

Decisions made: (anything this document did not specify, and what you chose)

Manual test script: each step marked PASS / FAIL / NOT RUN (with a reason for NOT RUN)

Build: `npm run build` result

Definition of Done: (checklist with [x]/[ ] — any [ ] needs a reason)

Backend requests: (anything the backend must change or confirm; "none" if nothing)

Deviations from the design/contract: (anything that differed from this document or the guide; "none" if nothing)

Chunk N complete. Reply "continue" to start Chunk N+1.
```

After Chunk 7, replace the final line with: `All chunks complete.`
