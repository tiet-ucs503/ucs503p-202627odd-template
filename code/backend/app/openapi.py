"""Document auth and service errors that FastAPI cannot infer from dependencies."""
from fastapi.openapi.utils import get_openapi

OPTIONAL_AUTH = {
    ("get", "/api/users"), ("get", "/api/users/{user_id}"),
    ("get", "/api/users/{user_id}/posts"), ("get", "/api/users/{user_id}/followers"),
    ("get", "/api/users/{user_id}/following"), ("get", "/api/posts"),
    ("get", "/api/posts/{post_id}"), ("get", "/api/destinations/{destination_id}/posts"),
    ("get", "/api/destinations/{destination_id}/travelers"),
}
PUBLIC = {
    ("get", "/api/health"), ("post", "/api/auth/register"), ("post", "/api/auth/login"),
    ("get", "/api/destinations"), ("get", "/api/destinations/popular"),
    ("get", "/api/destinations/{destination_id}"), ("get", "/api/posts/{post_id}/comments"),
}
NOT_FOUND = {
    ("get", "/api/users/{user_id}"), ("get", "/api/users/{user_id}/posts"),
    ("get", "/api/users/{user_id}/followers"), ("get", "/api/users/{user_id}/following"),
    ("get", "/api/posts/{post_id}"), ("delete", "/api/posts/{post_id}"),
    ("post", "/api/posts/{post_id}/like"), ("delete", "/api/posts/{post_id}/like"),
    ("post", "/api/posts/{post_id}/save"), ("delete", "/api/posts/{post_id}/save"),
    ("post", "/api/posts/{post_id}/comments"), ("get", "/api/posts/{post_id}/comments"),
    ("delete", "/api/comments/{comment_id}"), ("post", "/api/follows"),
    ("delete", "/api/follows/{followed_id}"), ("get", "/api/destinations/{destination_id}"),
    ("get", "/api/destinations/{destination_id}/posts"),
    ("get", "/api/destinations/{destination_id}/travelers"),
    ("post", "/api/notifications/{notification_id}/read"),
}
BAD_REQUEST = {("post", "/api/auth/register"), ("post", "/api/uploads/images"), ("post", "/api/follows")}
FORBIDDEN = {("delete", "/api/posts/{post_id}"), ("delete", "/api/comments/{comment_id}")}


def error_messages(key, code):
    method, path = key
    if code == 401:
        return ["invalid credentials" if path == "/api/auth/login" else "invalid token"]
    if code == 400:
        if path == "/api/auth/register":
            return ["username already taken", "email already taken"]
        if path == "/api/follows":
            return ["Cannot follow yourself", "Already following this user"]
        return ["invalid file type", "file too large", "invalid file"]
    if code == 403:
        return ["not the post owner" if path.startswith("/api/posts/") else "not the comment author or post owner"]
    if path.startswith("/api/notifications"):
        return ["notification not found"]
    if path.startswith("/api/comments"):
        return ["comment not found"]
    if path.startswith("/api/destinations"):
        return ["Destination not found"]
    if path == "/api/follows/{followed_id}":
        return ["Not currently following this user"]
    if path == "/api/follows" or path.endswith(("/followers", "/following")):
        return ["User not found"]
    if path.startswith("/api/users"):
        return ["user not found"]
    return ["post not found"]


def build_openapi(app):
    if app.openapi_schema is not None:
        return app.openapi_schema
    schema = get_openapi(title=app.title, version=app.version, routes=app.routes)
    detail_schema = {"type": "object", "properties": {"detail": {"type": "string"}}, "required": ["detail"]}
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            if method not in {"get", "post", "patch", "delete"}:
                continue
            key = (method, path)
            codes = {}
            if key in OPTIONAL_AUTH:
                operation["security"] = [{"HTTPBearer": []}, {}]
                operation["description"] = "Optional Bearer auth: absent header is anonymous; any present invalid header returns 401."
            if key not in PUBLIC or key == ("post", "/api/auth/login"):
                codes[401] = "Missing or invalid credentials/token"
            if key in BAD_REQUEST:
                codes[400] = {"/api/auth/register": "Username or email already taken",
                              "/api/follows": "Duplicate follow or self-follow",
                              "/api/uploads/images": "Invalid upload filename, MIME type, or size"}[path]
            if key in FORBIDDEN:
                codes[403] = "Not permitted to delete this resource"
            if key in NOT_FOUND:
                codes[404] = "Resource not found (notifications also hide resources owned by others)"
            for code, description in codes.items():
                messages = error_messages(key, code)
                operation["responses"][str(code)] = {"description": description + ": " + "; ".join(messages), "content": {"application/json": {
                    "schema": detail_schema, "example": {"detail": messages[0]}}}}
    app.openapi_schema = schema
    return schema
