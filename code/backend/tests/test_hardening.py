import os
from pathlib import Path
import secrets
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, inspect

from app.config import Settings, settings
from app.database import SessionLocal, engine
from app.main import app
from app.models.follow import Follow
from app.models.user import User
from app.services.auth_service import create_access_token, hash_password

client = TestClient(app)
BACKEND = Path(__file__).resolve().parents[1]


def seed():
    with SessionLocal() as db:
        db.add(User(username="owner", email="owner@example.com", full_name="Owner", password_hash=hash_password("securepass123")))
        db.add(User(username="other", email="other@example.com", full_name="Other", password_hash="unused"))
        db.commit()
    return {"Authorization": f"Bearer {create_access_token('owner')}"}


@pytest.mark.parametrize("secret", [None, "", " ", "change-me"])
def test_non_debug_application_import_refuses_missing_or_default_secret(secret, tmp_path):
    env = dict(os.environ, PYTHONPATH=str(BACKEND), DEBUG="false")
    if secret is None:
        env.pop("JWT_SECRET", None)
    else:
        env["JWT_SECRET"] = secret
    # Empty cwd prevents the development .env from supplying a secret.
    result = subprocess.run([sys.executable, "-c", "import app.main"], cwd=tmp_path,
                            env=env, capture_output=True, text=True, timeout=15)
    assert result.returncode != 0
    assert "JWT_SECRET must be set to a non-default value" in result.stderr
    assert os.environ["DATABASE_URL"] not in result.stderr


def test_production_secret_debug_exception_upload_path_and_multiple_origins():
    common = {"_env_file": None, "DATABASE_URL": "postgresql+psycopg://localhost/test"}
    configured = Settings(**common, DEBUG=False, JWT_SECRET=secrets.token_urlsafe(32),
                          FRONTEND_ORIGIN=" https://one.example,https://two.example, ,https://one.example ",
                          UPLOAD_DIR="uploads")
    assert configured.frontend_origins == ["https://one.example", "https://two.example"]
    assert configured.UPLOAD_DIR == BACKEND / "uploads"
    assert Settings(**common, DEBUG=True, JWT_SECRET="change-me").DEBUG


def test_cors_allows_each_configured_origin_and_blocks_other_origin():
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    configured = Settings(_env_file=None, DATABASE_URL="postgresql+psycopg://localhost/test",
                          JWT_SECRET=secrets.token_urlsafe(32),
                          FRONTEND_ORIGIN="https://one.example, https://two.example")
    local_app = FastAPI()
    local_app.add_middleware(CORSMiddleware, allow_origins=configured.frontend_origins,
                             allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
    with TestClient(local_app) as local:
        for origin in configured.frontend_origins:
            response = local.options("/api/posts", headers={"Origin": origin,
                                     "Access-Control-Request-Method": "POST",
                                     "Access-Control-Request-Headers": "authorization,content-type"})
            assert response.status_code == 200
            assert response.headers["access-control-allow-origin"] == origin
        assert local.options("/api/posts", headers={"Origin": "https://not-allowed.example",
                             "Access-Control-Request-Method": "POST"}).status_code == 400
    # The actual app also uses the same parsed settings list.
    cors = next(m for m in app.user_middleware if m.cls is CORSMiddleware)
    assert cors.kwargs["allow_origins"] == settings.frontend_origins


MUTATIONS = [(method.upper(), path) for path, operations in app.openapi()["paths"].items()
             for method in operations if method in {"post", "patch", "delete"}
             and path not in {"/api/auth/register", "/api/auth/login"}]


@pytest.mark.parametrize("method,path", MUTATIONS)
def test_every_mutating_route_except_register_login_requires_auth(method, path):
    concrete = path
    for name in ["post_id", "comment_id", "followed_id", "notification_id"]:
        concrete = concrete.replace("{" + name + "}", "1")
    kwargs = ({"files": {"file": ("photo.png", b"png", "image/png")}} if path == "/api/uploads/images"
              else {"json": {"content": "Hello", "destination_name": "Kyoto", "followed_id": 1}})
    assert client.request(method, concrete, **kwargs).status_code == 401


@pytest.mark.parametrize("field,value", [("content", "x" * 2001), ("destination_name", "x" * 256),
                                        ("destination_name", " \n "), ("image_url", "x" * 501)])
def test_post_input_limits_return_422(field, value):
    auth = seed()
    payload = {"content": "Hello", "destination_name": "Kyoto", field: value}
    assert client.post("/api/posts", headers=auth, json=payload).status_code == 422


def test_exact_post_limit_and_gif_upload_round_trip():
    auth = seed()
    image = client.post("/api/uploads/images", headers=auth,
                        files={"file": ("photo.GIF", b"GIF89a", "image/gif")})
    assert image.status_code == 201
    fetched = client.get(image.json()["url"])
    assert fetched.content == b"GIF89a" and fetched.headers["content-type"] == "image/gif"
    response = client.post("/api/posts", headers=auth,
                           json={"content": "x" * 2000, "destination_name": "Kyoto", "image_url": image.json()["url"]})
    assert response.status_code == 201 and len(response.json()["content"]) == 2000


@pytest.mark.parametrize("field,value", [("username", "ab"), ("username", "a" * 31), ("email", "invalid"),
    ("password", "short"), ("password", "a" * 73), ("password", "😀" * 19), ("full_name", "a" * 256)])
def test_registration_validates_database_and_password_limits(field, value):
    payload = {"username": "validname", "email": "valid@example.com", "password": "securepass123", "full_name": "Valid"}
    payload[field] = value
    assert client.post("/api/auth/register", json=payload).status_code == 422


def test_profile_ownership_bounds_and_oversized_login_does_not_crash():
    auth = seed()
    other = {"Authorization": f"Bearer {create_access_token('other')}"}
    assert client.patch("/api/users/me", headers=auth, json={"full_name": "x" * 256}).status_code == 422
    assert client.patch("/api/users/me", headers=other, json={"bio": "Other bio", "id": 1}).status_code == 200
    assert client.get("/api/users/1").json()["bio"] is None
    assert client.get("/api/users/2").json()["bio"] == "Other bio"
    assert client.post("/api/auth/login", json={"username": "owner", "password": "x" * 100}).status_code == 401


def test_required_indexes_and_authenticated_follower_queries_are_bounded():
    inspector = inspect(engine)
    required = {"posts": [["user_id", "created_at"], ["destination_id", "created_at"]],
                "follows": [["followed_id"]], "likes": [["post_id"]],
                "comments": [["post_id", "created_at"]],
                "notifications": [["recipient_id", "is_read", "created_at"]]}
    for table, indexes in required.items():
        actual = [i["column_names"] for i in inspector.get_indexes(table)]
        assert all(columns in actual for columns in indexes)
    auth = seed()
    with SessionLocal() as db:
        db.add_all([User(username=f"follower{i}", email=f"follower{i}@example.com", full_name=str(i), password_hash="unused")
                    for i in range(20)])
        db.flush()
        db.add_all([Follow(follower_id=i, followed_id=1) for i in range(3, 23)])
        db.commit()
    def measure(limit):
        statements = []
        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)
        event.listen(engine, "before_cursor_execute", record)
        try:
            response = client.get(f"/api/users/1/followers?limit={limit}", headers=auth)
            assert response.status_code == 200
            return response.json(), len(statements)
        finally:
            event.remove(engine, "before_cursor_execute", record)
    _, small = measure(1)
    users, large = measure(20)
    assert len(users) == 20 and small == large and large <= 4


def test_concurrent_registration_and_follows_keep_existing_error_contracts():
    from concurrent.futures import ThreadPoolExecutor
    from app.models.notification import Notification
    seed()
    def register(_):
        with TestClient(app) as local:
            return local.post("/api/auth/register", json={"username": "concurrent", "email": "concurrent@example.com",
                              "password": "securepass123", "full_name": "Concurrent"})
    with ThreadPoolExecutor(max_workers=3) as pool:
        responses = list(pool.map(register, range(3)))
    assert sorted(r.status_code for r in responses) == [201, 400, 400]
    auth = {"Authorization": f"Bearer {create_access_token('owner')}"}
    def follow(_):
        with TestClient(app) as local:
            return local.post("/api/follows", headers=auth, json={"followed_id": 2})
    with ThreadPoolExecutor(max_workers=3) as pool:
        responses = list(pool.map(follow, range(3)))
    assert sorted(r.status_code for r in responses) == [201, 400, 400]
    with SessionLocal() as db:
        assert db.query(Follow).count() == 1 and db.query(Notification).count() == 1


def test_opposite_direction_follows_can_complete_concurrently():
    from concurrent.futures import ThreadPoolExecutor
    from app.models.notification import Notification
    seed()
    def follow(pair):
        username, followed_id = pair
        with TestClient(app) as local:
            return local.post("/api/follows", json={"followed_id": followed_id},
                              headers={"Authorization": f"Bearer {create_access_token(username)}"})
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(follow, [("owner", 2), ("other", 1)]))
    assert [r.status_code for r in responses] == [201, 201]
    with SessionLocal() as db:
        assert db.query(Follow).count() == db.query(Notification).count() == 2
