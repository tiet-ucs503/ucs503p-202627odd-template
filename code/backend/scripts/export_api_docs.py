"""Regenerate API_DOCUMENTATION.md and openapi.json from the current app."""
import json
import re
from pathlib import Path

from app.main import app
from app.openapi import OPTIONAL_AUTH, PUBLIC, error_messages

ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-11-30T08:15:00Z"
USER = {"id": 1, "username": "amy", "full_name": "Amy Chen", "profile_picture_url": None}
DEST = {"id": 5, "name": "Kyoto, Japan", "country": "Japan"}
POST = {"id": 10, "user": USER, "content": "Sunrise in Kyoto", "image_url": None,
        "destination": DEST, "created_at": DATE, "like_count": 1, "comment_count": 1,
        "liked_by_me": True, "saved_by_me": True}
COMMENT = {"id": 21, "post_id": 10, "user": USER, "content": "Adding this to my list!", "created_at": DATE}
NOTICE = {"id": 55, "type": "like", "actor": USER,
          "post": {"id": 10, "content_preview": "Sunrise in Kyoto", "image_url": None},
          "comment_id": None, "is_read": False, "created_at": DATE}
EXAMPLES = {
    "UserMinimal": USER,
    "UserListItem": {**USER, "is_following": False, "is_me": False},
    "UserSuggestion": {**USER, "is_following": False, "is_me": False, "mutual_count": 2},
    "UserPublic": {"id": 1, "username": "amy", "email": "amy@example.com", "full_name": "Amy Chen"},
    "UserProfile": {**USER, "bio": "Traveling", "post_count": 1, "destinations_visited": [DEST],
                    "followers_count": 1, "following_count": 1, "is_following": False, "is_me": False},
    "DestinationMinimal": DEST,
    "DestinationPopular": {**DEST, "post_count": 1},
    "DestinationPublic": {**DEST, "latitude": 35.0116, "longitude": 135.7681, "post_count": 1, "traveler_count": 1},
    "PostPublic": POST, "FeedResponse": {"items": [POST], "total": 1},
    "CommentPublic": COMMENT, "CommentList": {"items": [COMMENT], "total": 1},
    "NotificationPublic": NOTICE, "NotificationPost": NOTICE["post"],
    "NotificationList": {"items": [NOTICE], "total": 1, "unread_count": 1},
    "UnreadCount": {"unread_count": 1}, "ReadAllResponse": {"updated": 1},
    "LikeResponse": {"post_id": 10, "like_count": 1, "liked_by_me": True},
    "SaveResponse": {"post_id": 10, "saved_by_me": True},
    "FollowCreate": {"followed_id": 2},
    "FollowPublic": {"follower_id": 1, "followed_id": 2, "created_at": DATE},
    "RegisterRequest": {"username": "amy", "email": "amy@example.com", "password": "securepass123", "full_name": "Amy Chen"},
    "LoginRequest": {"username": "amy", "password": "securepass123"},
    "TokenResponse": {"access_token": "<access_token>", "token_type": "bearer"},
    "UserUpdate": {"full_name": "Amy C.", "bio": "Now in Vietnam", "profile_picture_url": "/uploads/images/avatar.png"},
    "PostCreate": {"content": "Sunrise in Kyoto", "destination_name": "Kyoto, Japan", "image_url": None},
    "CommentCreate": {"content": "Adding this to my list!"},
}
NOTES = {
    "/api/auth/register": "Username 3–30 characters; valid email; full name 1–255. Password is at least 8 characters and at most 72 UTF-8 bytes (bcrypt limit).",
    "/api/auth/login": "Username minimum 3 characters and password minimum 8. Returns an HS256 access token; invalid-shaped input is 422, incorrect credentials 401.",
    "/api/auth/logout": "Stateless logout: the frontend discards its token.",
    "/api/users/me": "GET returns exactly the four auth user fields. PATCH edits only the authenticated user's profile; omitted fields stay unchanged, nullable fields can be cleared, full_name cannot be null (1–255 characters), and bio/profile_picture_url each have a 500-character cap. PATCH's profile has is_me=true.",
    "/api/users": "Case-insensitive substring search on username/full_name. Bare array, user ID ascending; is_following is batched for the page.",
    "/api/users/suggestions": "Excludes self/already-followed users. Positive-mutual candidates rank by mutual count DESC, post count DESC, ID ASC; remaining slots use zero-mutual candidates by latest post DESC (non-posters last), post count DESC, ID ASC. Mutuals are people the viewer follows who follow the candidate. Bare array is the explicit contract exception for this new endpoint.",
    "/api/users/{user_id}": "Follower/following counts are aggregates; travel history is distinct destinations derived from posts. Anonymous is_following/is_me are false.",
    "/api/users/{user_id}/posts": "Only this user's posts, newest by created_at DESC, id DESC. Envelope total is before pagination; missing user is 404; existing user without posts has empty items and total zero.",
    "/api/users/{user_id}/followers": "Bare UserListItem array, user ID ascending; anonymous viewer flags are false.",
    "/api/users/{user_id}/following": "Bare UserListItem array, user ID ascending; anonymous viewer flags are false.",
    "/api/users/me/saved": "Only the caller's saves. Newest save timestamp/ID first; duplicate save preserves order, unsave/re-save refreshes it. Empty items past the final page preserve total.",
    "/api/uploads/images": "multipart/form-data field file. JPEG/PNG/WebP/GIF MIME types only, maximum 5 MiB (5,242,880 bytes); mismatched filename extensions are normalized. MIME is checked; image bytes are not decoded. Prefix the backend origin when displaying the returned URL.",
    "/api/posts": "Creation requires content 1–2000 characters, a trimmed destination name 1–255, and optional nullable image_url up to 500 characters. New destinations get best-effort geocoding when enabled; failures/disabled/busy lookups keep nullable locations. Existing destinations are reused case-insensitively without geocoding. The GET list stays an unpaginated bare array, newest created_at first.",
    "/api/posts/{post_id}": "Deletion is owner-only and cascades to likes, saves, comments, and post notifications. Public detail remains anonymous-capable with optional viewer flags.",
    "/api/posts/{post_id}/like": "Idempotent POST/DELETE return 200. New likes notify the owner except self-actions; duplicates preserve notification/read state, unlike removes it, re-like creates a fresh event.",
    "/api/posts/{post_id}/save": "Idempotent POST/DELETE return 200. Saves are viewer-specific and create no notifications.",
    "/api/posts/{post_id}/comments": "POST trims content before enforcing 1–500 characters; whitespace-only is invalid. GET is public (headers not inspected), oldest created_at/ID first. Total is before pagination; missing post is 404.",
    "/api/comments/{comment_id}": "Only the comment author or post owner can delete. Already-deleted comments return 404. Deletion removes its notification and immediately changes post comment counts.",
    "/api/follows": "Self-follow and duplicate follow return 400; missing target 404. A successful follow generates a recipient notification in the same transaction.",
    "/api/follows/{followed_id}": "Unfollow removes the associated notification; a missing follow is 404.",
    "/api/feed": "Only followed users' posts unless include_own=true. Newest created_at DESC, id DESC; follows are queried live. Existing maximum limit 100 preserved. Envelope total is before pagination.",
    "/api/destinations": "Case-insensitive substring search on name/country; omitted search returns all in a bare array.",
    "/api/destinations/popular": "Bare array, post_count DESC then destination ID ASC. Zero-post destinations can fill remaining slots.",
    "/api/destinations/{destination_id}": "Live post_count and distinct-author traveler_count. Country/latitude/longitude remain nullable if enrichment failed, was disabled, or was skipped.",
    "/api/destinations/{destination_id}/posts": "Bare PostPublic array preserved, newest created_at DESC, id DESC. Empty or beyond-end pages return []; unknown destination is 404.",
    "/api/destinations/{destination_id}/travelers": "Distinct travelers who posted here; bare UserListItem array in user ID order.",
    "/api/notifications": "Only caller-owned rows; created_at DESC, id DESC. Total respects unread_only; unread_count always covers all caller-owned unread rows regardless of page. Actor is UserMinimal; post is null for follows; comment_id is set only for comments. Post previews use the first 100 characters plus … if truncated. Self-actions create none. Undo/cascade removes events; historical actions were not backfilled.",
    "/api/notifications/unread-count": "Count of all caller-owned unread notifications.",
    "/api/notifications/{notification_id}/read": "Idempotently marks only caller-owned notification read. Unknown or someone else's notification returns the same 404.",
    "/api/notifications/read-all": "Idempotent; updated counts only caller-owned rows changed from unread. Repeating without new unread events returns zero.",
}


def json_block(value):
    return "```json\n" + json.dumps(value, ensure_ascii=False, indent=2) + "\n```\n"


def sample(schema, components):
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        if name in EXAMPLES:
            return EXAMPLES[name]
        return sample(components[name], components)
    if "anyOf" in schema:
        return sample(next(item for item in schema["anyOf"] if item.get("type") != "null"), components)
    if "default" in schema:
        return schema["default"]
    if schema.get("type") == "array":
        return [sample(schema["items"], components)]
    if "properties" in schema:
        return {key: sample(value, components) for key, value in schema["properties"].items()}
    return {"string": "example", "integer": 1, "number": 1.0, "boolean": False}.get(schema.get("type"), {})


def export():
    schema = app.openapi()
    components = schema["components"]["schemas"]
    (ROOT / "openapi.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n")
    lines = ["# TravelSphere backend — final API reference\n",
             "Generated by `PYTHONPATH=. uv run python scripts/export_api_docs.py` from the app's OpenAPI schemas and endpoint notes. All 37 API operations are implemented.\n",
             "Base URL: `http://localhost:8000` locally; use the deployed backend origin in production. JSON in/out except multipart uploads and bodyless 204 responses. Auth header: `Authorization: Bearer <access_token>`.\n",
             "Required auth rejects missing/invalid/expired tokens with 401. Optional auth allows an absent header, supplies viewer flags for a valid token, and rejects any present invalid header with 401. Anonymous viewer flags are false. No fields or existing array shapes were removed.\n",
             "Service errors use `{\"detail\": \"message\"}`; validation errors use `{\"detail\": [...]}` with status 422. Invalid path/query parameter types return 422; unregistered routes return 404. Post counts and flags are batched; comment_count is real. Image/location fields can be null.\n",
             "See [deployment instructions](DEPLOYMENT.md) for environment, CORS, persistent uploads, and geocoding service-use requirements. Logout is stateless.\n",
             "## Endpoint index\n", "| Method | Path | Auth | Success |\n| --- | --- | --- | --- |\n"]
    operations = []
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            if method not in {"get", "post", "patch", "delete"}:
                continue
            key = (method, path)
            auth = "optional" if key in OPTIONAL_AUTH else "public" if key in PUBLIC else "required"
            success = next(code for code in operation["responses"] if code.startswith("2"))
            lines.append(f"| {method.upper()} | `{path}` | {auth} | {success} |\n")
            operations.append((path, method, operation, auth))
    assert len(operations) == 37
    for index, (path, method, operation, auth) in enumerate(operations, 1):
        lines.extend([f"\n## {index}. {method.upper()} {path}\n", f"Auth: **{auth}**.\n"])
        if path in NOTES:
            lines.append(NOTES[path] + "\n")
        if operation.get("parameters"):
            lines.append("\n| Parameter | Location | Required | Schema / limits |\n| --- | --- | --- | --- |\n")
            for param in operation["parameters"]:
                constraints = {k: v for k, v in param["schema"].items() if k != "title"}
                lines.append(f"| `{param['name']}` | {param['in']} | {param.get('required', False)} | `{json.dumps(constraints)}` |\n")
        body = operation.get("requestBody")
        if body:
            content_type, content = next(iter(body["content"].items()))
            lines.append(f"\nRequest ({content_type}):\n")
            if content_type == "multipart/form-data":
                lines.append("Binary form field `file`; accepted MIME types and size are listed above.\n")
            else:
                lines.append(json_block(sample(content["schema"], components)))
        else:
            lines.append("\nRequest body: none.\n")
        for code, response in operation["responses"].items():
            lines.append(f"\nResponse **{code}** — {response['description']}:\n")
            if code == "204":
                lines.append("No content.\n")
            elif code == "422":
                lines.append(json_block({"detail": [{"loc": ["body", "field"], "msg": "Invalid value", "type": "value_error"}]}))
            elif int(code) >= 400:
                messages = error_messages((method, path), int(code))
                lines.append(json_block({"detail": messages[0]}))
                if len(messages) > 1:
                    lines.append("Other possible detail messages: " + "; ".join(f"`{m}`" for m in messages[1:]) + ".\n")
            else:
                value = sample(response.get("content", {}).get("application/json", {}).get("schema", {}), components)
                if path == "/api/health": value = {"status": "ok"}
                if path == "/api/auth/logout": value = {"detail": "logged out"}
                if path == "/api/uploads/images": value = {"url": "/uploads/images/uuid.png"}
                if path == "/api/posts" and method == "post":
                    value = {**POST, "like_count": 0, "comment_count": 0, "liked_by_me": False, "saved_by_me": False}
                if path == "/api/users/me" and method == "patch":
                    value = {**EXAMPLES["UserProfile"], **EXAMPLES["UserUpdate"], "is_me": True}
                if path.endswith("/like") and method == "delete": value = {"post_id": 10, "like_count": 0, "liked_by_me": False}
                if path.endswith("/save") and method == "delete": value = {"post_id": 10, "saved_by_me": False}
                if path.endswith("/read") and method == "post": value = {**NOTICE, "is_read": True}
                lines.append(json_block(value))
    lines.extend(["\n## Static uploaded files\n", "`GET /uploads/images/{filename}` — public, outside `/api`. Returns 200 with the original file bytes and extension-derived content type; missing files return 404. Files are stored in `UPLOAD_DIR/images`, and `/uploads` serves `UPLOAD_DIR`. This mount is not an OpenAPI operation.\n",
                  "\n## Shared schemas\n", "The companion [openapi.json](openapi.json) defines every request/response field, requiredness, nullability, and machine-readable constraint. Representative shared response objects follow.\n"])
    for name in ("UserMinimal", "UserListItem", "UserProfile", "PostPublic", "CommentPublic", "NotificationPublic"):
        lines.extend([f"\n### {name}\n", json_block(EXAMPLES[name])])
    rendered = re.sub(r"(?<=\|)\n\n(?=\|)", "\n", "\n".join(lines))
    (ROOT / "API_DOCUMENTATION.md").write_text(rendered)
    print("Exported 37 operations to API_DOCUMENTATION.md and openapi.json")


if __name__ == "__main__":
    export()
