from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, inspect
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal, engine
from app.main import app
from app.models.destination import Destination
from app.models.follow import Follow
from app.models.like import Like
from app.models.post import Post
from app.models.saved_post import SavedPost
from app.models.user import User
from app.services.auth_service import create_access_token

client = TestClient(app)


def headers(user_id):
    return {"Authorization": f"Bearer {create_access_token(f'user{user_id}')}"}


def seed(count=1):
    with SessionLocal() as db:
        db.add_all([User(username=f"user{i}", full_name=f"User {i}",
                         email=f"user{i}@example.com", password_hash="unused") for i in range(1, 4)])
        db.add(Destination(name="Kyoto"))
        db.flush()
        db.add(Follow(follower_id=1, followed_id=2))
        db.add_all([Post(user_id=2, destination_id=1, content=f"Post {i}") for i in range(count)])
        db.commit()


def test_like_idempotence_two_users_and_per_viewer_flags():
    seed()
    for _ in range(2):
        response = client.post("/api/posts/1/like", headers=headers(1))
        assert response.status_code == 200
        assert response.json() == {"post_id": 1, "like_count": 1, "liked_by_me": True}
    assert client.post("/api/posts/1/like", headers=headers(3)).json()["like_count"] == 2
    for viewer, expected in [(None, False), (1, True), (2, False), (3, True)]:
        response = client.get("/api/posts/1", headers=headers(viewer) if viewer else None)
        assert response.status_code == 200
        assert response.json()["like_count"] == 2
        assert response.json()["liked_by_me"] is expected
        assert response.json()["comment_count"] == 0
    for _ in range(2):
        response = client.delete("/api/posts/1/like", headers=headers(1))
        assert response.status_code == 200
        assert response.json() == {"post_id": 1, "like_count": 1, "liked_by_me": False}
    assert client.get("/api/posts/1", headers=headers(3)).json()["liked_by_me"] is True


def test_save_unsave_idempotence_private_order_pagination_and_resave():
    seed(3)
    assert client.get("/api/users/me/saved", headers=headers(1)).json() == {"items": [], "total": 0}
    for post_id in [1, 2, 3]:
        response = client.post(f"/api/posts/{post_id}/save", headers=headers(1))
        assert response.status_code == 200
        assert response.json() == {"post_id": post_id, "saved_by_me": True}
    with SessionLocal() as db:
        original = db.query(SavedPost).filter_by(user_id=1, post_id=1).one().created_at
    # Duplicate save does not move an existing save to the front or change timestamp.
    client.post("/api/posts/1/save", headers=headers(1))
    with SessionLocal() as db:
        assert db.query(SavedPost).filter_by(user_id=1, post_id=1).one().created_at == original
    result = client.get("/api/users/me/saved?limit=2", headers=headers(1)).json()
    assert result["total"] == 3 and [p["id"] for p in result["items"]] == [3, 2]
    assert all(p["saved_by_me"] for p in result["items"])
    assert [p["id"] for p in client.get("/api/users/me/saved?skip=2&limit=2", headers=headers(1)).json()["items"]] == [1]
    assert client.get("/api/users/me/saved?skip=99", headers=headers(1)).json() == {"items": [], "total": 3}
    assert client.get("/api/users/me/saved", headers=headers(3)).json()["items"] == []
    assert client.get("/api/posts/1").json()["saved_by_me"] is False
    assert client.get("/api/posts/1", headers=headers(3)).json()["saved_by_me"] is False
    for _ in range(2):
        response = client.delete("/api/posts/1/save", headers=headers(1))
        assert response.status_code == 200
        assert response.json() == {"post_id": 1, "saved_by_me": False}
    assert client.get("/api/users/me/saved", headers=headers(1)).json()["total"] == 2
    client.post("/api/posts/1/save", headers=headers(1))
    assert client.get("/api/users/me/saved", headers=headers(1)).json()["items"][0]["id"] == 1
    # Stable save order if timestamps tie.
    with SessionLocal() as db:
        db.query(SavedPost).update({SavedPost.created_at: datetime(2026, 1, 1, tzinfo=timezone.utc)})
        db.commit()
    assert [p["id"] for p in client.get("/api/users/me/saved", headers=headers(1)).json()["items"]] == [1, 3, 2]


def test_all_post_endpoints_share_counts_and_viewer_state():
    seed()
    client.post("/api/posts/1/like", headers=headers(1))
    client.post("/api/posts/1/save", headers=headers(1))
    expected_fields = {"like_count": 1, "comment_count": 0, "liked_by_me": True, "saved_by_me": True}
    for path in ["/api/posts", "/api/posts/1", "/api/feed", "/api/users/2/posts",
                 "/api/destinations/1/posts", "/api/users/me/saved"]:
        response = client.get(path, headers=headers(1))
        assert response.status_code == 200
        data = response.json()
        item = (data[0] if isinstance(data, list) else data["items"][0] if "items" in data else data)
        assert {key: item[key] for key in expected_fields} == expected_fields
    created = client.post("/api/posts", headers=headers(1), json={"content": "New", "destination_name": "Tokyo"})
    assert created.status_code == 201
    assert {key: created.json()[key] for key in expected_fields} == {
        "like_count": 0, "comment_count": 0, "liked_by_me": False, "saved_by_me": False}
    for path in ["/api/posts", "/api/posts/1", "/api/users/2/posts", "/api/destinations/1/posts"]:
        data = client.get(path).json()
        item = (data[-1] if isinstance(data, list) else data["items"][0] if "items" in data else data)
        assert item["liked_by_me"] is False and item["saved_by_me"] is False


@pytest.mark.parametrize("method,action", [("post", "like"), ("delete", "like"), ("post", "save"), ("delete", "save")])
def test_interaction_auth_and_missing_posts(method, action):
    seed()
    path = f"/api/posts/999/{action}"
    assert client.request(method, path).status_code == 401
    assert client.request(method, path, headers=headers(1)).status_code == 404
    assert client.request(method, path, headers={"Authorization": "Bearer invalid"}).status_code == 401


@pytest.mark.parametrize("path", ["/api/posts", "/api/posts/1", "/api/destinations/1/posts"])
@pytest.mark.parametrize("value", ["Bearer invalid", "Basic abc", ""])
def test_new_optional_auth_rejects_invalid_headers(path, value):
    seed()
    assert client.get(path, headers={"Authorization": value}).status_code == 401


def test_saved_auth_pagination_and_static_route():
    seed()
    assert client.get("/api/users/me/saved").status_code == 401
    assert client.get("/api/users/me/saved", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/api/users/me/saved", headers=headers(1)).status_code == 200
    for query in ["skip=-1", "limit=0", "limit=51"]:
        assert client.get(f"/api/users/me/saved?{query}", headers=headers(1)).status_code == 422


def test_deleting_post_cascades_likes_saves_and_other_post_views():
    seed()
    for user_id in [1, 3]:
        client.post("/api/posts/1/like", headers=headers(user_id))
        client.post("/api/posts/1/save", headers=headers(user_id))
    assert client.delete("/api/posts/1", headers=headers(1)).status_code == 403
    assert client.delete("/api/posts/1", headers=headers(2)).status_code == 204
    with SessionLocal() as db:
        assert db.query(Like).count() == db.query(SavedPost).count() == 0
    for path in ["/api/feed", "/api/users/2/posts", "/api/users/me/saved"]:
        assert client.get(path, headers=headers(1)).json() == {"items": [], "total": 0}
    assert client.get("/api/destinations/1/posts").json() == []
    assert client.get("/api/posts/1").status_code == 404


@pytest.mark.parametrize("model", [Like, SavedPost])
def test_database_constraints_and_user_cascade(model):
    seed()
    with SessionLocal() as db:
        db.add(model(user_id=1, post_id=1))
        db.commit()
        db.add(model(user_id=1, post_id=1))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        db.add(model(user_id=999, post_id=1))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        db.add(model(user_id=1, post_id=999))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        db.query(User).filter(User.id == 1).delete()
        db.commit()
        assert db.query(model).count() == 0
    inspector = inspect(engine)
    assert any(c["column_names"] == ["user_id", "post_id"] for c in inspector.get_unique_constraints(model.__tablename__))
    assert all(c["options"].get("ondelete") == "CASCADE" for c in inspector.get_foreign_keys(model.__tablename__))
    indexes = inspector.get_indexes(model.__tablename__)
    columns = ["post_id"] if model is Like else ["user_id", "created_at"]
    assert any(i["column_names"] == columns for i in indexes)
    assert any(i["name"] == "ix_posts_user_id_created_at" for i in inspector.get_indexes("posts"))


@pytest.mark.parametrize("action,model", [("like", Like), ("save", SavedPost)])
def test_concurrent_duplicate_interactions_are_idempotent(action, model):
    seed()
    def perform(_):
        with TestClient(app) as local:
            return local.post(f"/api/posts/1/{action}", headers=headers(1))
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(perform, range(4)))
    assert all(r.status_code == 200 for r in responses)
    with SessionLocal() as db:
        assert db.query(model).count() == 1


def test_enriched_post_pages_use_constant_queries():
    seed(20)
    with SessionLocal() as db:
        db.add_all([Like(user_id=1, post_id=i) for i in range(1, 21)])
        db.add_all([SavedPost(user_id=1, post_id=i) for i in range(1, 21)])
        db.commit()
    def measured(path):
        statements = []
        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)
        event.listen(engine, "before_cursor_execute", record)
        try:
            response = client.get(path, headers=headers(1))
            assert response.status_code == 200
            return response.json(), len(statements)
        finally:
            event.remove(engine, "before_cursor_execute", record)
    for path in ["/api/feed", "/api/users/2/posts", "/api/users/me/saved"]:
        _, small_count = measured(f"{path}?limit=1")
        page, large_count = measured(f"{path}?limit=20")
        assert len(page["items"]) == page["total"] == 20
        assert small_count == large_count and large_count <= 7
        assert all(p["like_count"] == 1 and p["liked_by_me"] and p["saved_by_me"] for p in page["items"])
    for path in ["/api/posts", "/api/destinations/1/posts"]:
        page, query_count = measured(path)
        assert len(page) == 20 and query_count <= 6
