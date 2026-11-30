"""Post-MVP Chunk 1: preserve contracts and prevent performance regressions."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import event

from app.config import settings
from app.database import SessionLocal, engine
from app.main import app
from app.models.destination import Destination
from app.models.follow import Follow
from app.models.post import Post
from app.models.user import User
from app.services.auth_service import create_access_token

client = TestClient(app)


def seed_posts(count):
    with SessionLocal() as db:
        viewer = User(username="viewer", email="viewer@example.com", full_name="Viewer", password_hash="unused")
        db.add(viewer)
        db.flush()
        for i in range(count):
            # Different users AND destinations expose N+1 hidden by identity-map reuse.
            author = User(username=f"author{i}", email=f"a{i}@example.com", full_name=f"Author {i}", password_hash="unused")
            destination = Destination(name=f"Destination {i}")
            db.add_all([author, destination])
            db.flush()
            db.add(Follow(follower_id=viewer.id, followed_id=author.id))
            db.add(Post(user_id=author.id, destination_id=destination.id, content=f"Post {i}"))
        db.commit()
    return {"Authorization": f"Bearer {create_access_token('viewer')}"}


def measured_get(path, headers=None):
    statements = []
    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    event.listen(engine, "before_cursor_execute", record)
    try:
        response = client.get(path, headers=headers)
        assert response.status_code == 200
        return response.json(), len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_feed_queries_constant_for_one_and_twenty_posts():
    headers = seed_posts(20)
    small, small_count = measured_get("/api/feed?limit=1", headers)
    large, large_count = measured_get("/api/feed?limit=20", headers)
    assert len(small["items"]) == 1
    assert len(large["items"]) == large["total"] == 20
    assert small_count == large_count
    assert large_count <= 6  # auth, total, eager page, grouped likes/comments, saves


def test_public_post_lists_and_follow_lists_have_bounded_queries():
    seed_posts(20)
    posts, count = measured_get("/api/posts")
    assert len(posts) == 20 and count <= 3
    with SessionLocal() as db:
        first_destination = db.query(Destination).order_by(Destination.id).first()
        destination_id = first_destination.id
        # One destination with many distinct authors also catches user N+1.
        db.query(Post).update({Post.destination_id: destination_id})
        db.commit()
    posts, count = measured_get(f"/api/destinations/{destination_id}/posts")
    assert len(posts) == 20 and count <= 4
    users, count = measured_get("/api/users/1/following")
    assert len(users) == 20 and count <= 2
    with SessionLocal() as db:
        db.query(Follow).delete()
        db.add_all([Follow(follower_id=i, followed_id=1) for i in range(2, 22)])
        db.commit()
    users, count = measured_get("/api/users/1/followers")
    assert len(users) == 20 and count <= 2


@pytest.mark.parametrize("extension,mime,content", [
    ("png", "image/png", b"\x89PNG\r\n\x1a\nexample"),
    ("jpg", "image/jpeg", b"\xff\xd8\xffexample"),
    ("webp", "image/webp", b"RIFFexampleWEBP"),
])
def test_upload_url_serves_exact_bytes_publicly(extension, mime, content):
    headers = seed_posts(0)
    response = client.post("/api/uploads/images", headers=headers,
                           files={"file": (f"photo.{extension}", content, mime)})
    assert response.status_code == 201
    url = response.json()["url"]
    downloaded = client.get(url)
    assert downloaded.status_code == 200
    assert downloaded.headers["content-type"] == mime
    assert downloaded.content == content
    assert client.get("/uploads/images/missing.png").status_code == 404
    assert client.get("/uploads/images/%2e%2e/%2e%2e/.env").status_code == 404


@pytest.mark.parametrize("method,path,kwargs", [
    ("post", "/api/auth/logout", {}),
    ("patch", "/api/users/me", {"json": {"bio": "hello"}}),
    ("post", "/api/uploads/images", {"files": {"file": ("a.png", b"x", "image/png")}}),
    ("post", "/api/posts", {"json": {"content": "Hi", "destination_name": "Paris"}}),
    ("delete", "/api/posts/1", {}),
    ("post", "/api/follows", {"json": {"followed_id": 1}}),
    ("delete", "/api/follows/1", {}),
])
def test_all_mutations_require_auth(method, path, kwargs):
    assert client.request(method, path, **kwargs).status_code == 401


@pytest.mark.parametrize("token", ["broken", "expired", "missing-sub", "unknown-user"])
def test_invalid_tokens_return_401(token):
    if token != "broken":
        payload = {"exp": datetime.now(timezone.utc) + timedelta(hours=1)}
        if token == "expired":
            payload.update(sub="viewer", exp=datetime.now(timezone.utc) - timedelta(hours=1))
        elif token == "unknown-user":
            payload["sub"] = "missing"
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
    assert client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_profile_null_full_name_returns_validation_error_without_changing_user():
    headers = seed_posts(0)
    assert client.patch("/api/users/me", headers=headers, json={"full_name": None}).status_code == 422
    assert client.get("/api/users/me", headers=headers).json()["full_name"] == "Viewer"
    # Nullable fields still support clearing and omitted fields stay untouched.
    response = client.patch("/api/users/me", headers=headers, json={"bio": None, "profile_picture_url": None})
    assert response.status_code == 200
    assert response.json()["full_name"] == "Viewer"


def test_upload_rejects_oversize_and_unsupported_type():
    headers = seed_posts(0)
    for filename, content, mime in [
        ("large.png", b"x" * (5 * 1024 * 1024 + 1), "image/png"),
        ("notes.txt", b"hello", "text/plain"),
    ]:
        assert client.post("/api/uploads/images", headers=headers,
                           files={"file": (filename, content, mime)}).status_code == 400


def test_upload_normalizes_non_image_extension():
    headers = seed_posts(0)
    response = client.post("/api/uploads/images", headers=headers,
                           files={"file": ("image.html", b"image-bytes", "image/png")})
    assert response.status_code == 201
    url = response.json()["url"]
    assert url.endswith(".png")
    assert client.get(url).headers["content-type"] == "image/png"


@pytest.mark.parametrize("database", ["development", "same-as-dev"])
def test_unsafe_test_database_configuration_refused_before_app_import(database):
    import os
    from pathlib import Path
    import subprocess
    import sys
    from sqlalchemy.engine import make_url
    # This subprocess only imports conftest, never invokes cleanup or fixtures.
    from conftest import dev_url
    unsafe = dev_url if database == "same-as-dev" else make_url("postgresql+psycopg://localhost/development")
    process_env = dict(os.environ)
    process_env["DATABASE_URL"] = dev_url.render_as_string(hide_password=False)
    process_env["TEST_DATABASE_URL"] = unsafe.render_as_string(hide_password=False)
    result = subprocess.run(
        [sys.executable, "-c", "import runpy; runpy.run_path('tests/conftest.py')"],
        cwd=Path(__file__).resolve().parents[1], env=process_env,
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode != 0
    assert "refusing to migrate or truncate the development database" in result.stderr
