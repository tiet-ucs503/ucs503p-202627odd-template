from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, inspect
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal, engine
from app.main import app
from app.models.comment import Comment
from app.models.destination import Destination
from app.models.follow import Follow
from app.models.post import Post
from app.models.saved_post import SavedPost
from app.models.user import User
from app.services.auth_service import create_access_token

client = TestClient(app)


def headers(user_id):
    return {"Authorization": f"Bearer {create_access_token(f'user{user_id}')}"}


def seed(posts=1, users=3):
    with SessionLocal() as db:
        db.add_all([User(username=f"user{i}", full_name=f"User {i}", email=f"user{i}@example.com",
                         password_hash="unused", profile_picture_url=f"/uploads/images/{i}.png")
                    for i in range(1, users + 1)])
        db.add(Destination(name="Kyoto"))
        db.flush()
        db.add(Follow(follower_id=1, followed_id=2))
        db.add_all([Post(user_id=2, destination_id=1, content=f"Post {i}") for i in range(posts)])
        db.commit()


def create_comment(user_id=1, post_id=1, content="Hello"):
    response = client.post(f"/api/posts/{post_id}/comments", headers=headers(user_id), json={"content": content})
    assert response.status_code == 201
    return response.json()


def test_create_comment_trims_content_and_returns_minimal_author():
    seed()
    result = create_comment(content="  Beautiful place!\n")
    assert result["post_id"] == 1
    assert result["content"] == "Beautiful place!"
    assert result["user"] == {"id": 1, "username": "user1", "full_name": "User 1",
                              "profile_picture_url": "/uploads/images/1.png"}
    assert datetime.fromisoformat(result["created_at"].replace("Z", "+00:00")).utcoffset().total_seconds() == 0
    with SessionLocal() as db:
        assert db.get(Comment, result["id"]).content == "Beautiful place!"
    assert create_comment(content=" " + "x" * 500 + " ")["content"] == "x" * 500
    assert create_comment(content="\u2003日本へ！\u2003")["content"] == "日本へ！"


@pytest.mark.parametrize("payload", [{}, {"content": ""}, {"content": " \n\t "}, {"content": "\u2003"},
                                     {"content": "x" * 501}, {"content": None}, {"content": 123}, {"content": []}])
def test_invalid_content_returns_422_without_creating_comments(payload):
    seed()
    assert client.post("/api/posts/1/comments", headers=headers(1), json=payload).status_code == 422
    with SessionLocal() as db:
        assert db.query(Comment).count() == 0


def test_public_list_oldest_first_and_stable_pagination():
    seed()
    ids = [create_comment(user_id=1 if i % 2 == 0 else 3, content=f"Comment {i}")["id"] for i in range(6)]
    response = client.get("/api/posts/1/comments")
    assert response.status_code == 200
    assert response.json()["total"] == 6
    assert [c["id"] for c in response.json()["items"]] == ids
    with SessionLocal() as db:
        db.query(Comment).update({Comment.created_at: datetime(2026, 1, 1, tzinfo=timezone.utc)})
        db.commit()
    paged_ids = []
    for skip in range(0, 6, 2):
        data = client.get(f"/api/posts/1/comments?skip={skip}&limit=2").json()
        assert data["total"] == 6
        paged_ids.extend(c["id"] for c in data["items"])
    assert paged_ids == ids
    assert client.get("/api/posts/1/comments?skip=99").json() == {"items": [], "total": 6}
    # This endpoint is public, rather than optional auth, under section 5.
    assert client.get("/api/posts/1/comments", headers={"Authorization": "Bearer invalid"}).status_code == 200


def test_empty_missing_post_and_pagination_limits():
    seed()
    assert client.get("/api/posts/1/comments").json() == {"items": [], "total": 0}
    assert client.get("/api/posts/999/comments").status_code == 404
    assert client.post("/api/posts/999/comments", headers=headers(1), json={"content": "Hello"}).status_code == 404
    for query in ["skip=-1", "limit=0", "limit=51"]:
        assert client.get(f"/api/posts/1/comments?{query}").status_code == 422
    with SessionLocal() as db:
        db.add_all([Comment(post_id=1, user_id=1, content=str(i)) for i in range(55)])
        db.commit()
    assert len(client.get("/api/posts/1/comments").json()["items"]) == 20
    assert len(client.get("/api/posts/1/comments?limit=50").json()["items"]) == 50


@pytest.mark.parametrize("deleter", [1, 2, 3])
def test_delete_comment_author_owner_and_third_party(deleter):
    seed()
    comment = create_comment(user_id=1)
    response = client.delete(f"/api/comments/{comment['id']}", headers=headers(deleter))
    assert response.status_code == (204 if deleter in (1, 2) else 403)
    if deleter in (1, 2):
        assert response.content == b""
        assert client.delete(f"/api/comments/{comment['id']}", headers=headers(deleter)).status_code == 404
        assert client.get("/api/posts/1/comments").json() == {"items": [], "total": 0}
    else:
        assert client.get("/api/posts/1/comments").json()["total"] == 1


def test_create_and_delete_require_auth():
    seed()
    comment = create_comment()
    for auth in [None, {"Authorization": "Bearer invalid"}]:
        assert client.post("/api/posts/1/comments", headers=auth, json={"content": "Hello"}).status_code == 401
        assert client.delete(f"/api/comments/{comment['id']}", headers=auth).status_code == 401
    assert client.delete("/api/comments/999", headers=headers(1)).status_code == 404
    # The post owner may comment on and remove their own comment.
    own = create_comment(user_id=2)
    assert client.delete(f"/api/comments/{own['id']}", headers=headers(2)).status_code == 204


def test_counts_accurate_on_all_post_views_after_create_delete():
    seed(posts=2)
    client.post("/api/posts/1/like", headers=headers(1))
    client.post("/api/posts/1/like", headers=headers(3))
    client.post("/api/posts/1/save", headers=headers(1))
    comments = [create_comment(user_id=1), create_comment(user_id=3)]
    create_comment(post_id=2)
    def assert_counts(expected):
        for path in ["/api/posts", "/api/posts/1", "/api/feed", "/api/users/2/posts",
                     "/api/destinations/1/posts", "/api/users/me/saved"]:
            response = client.get(path, headers=headers(1))
            assert response.status_code == 200
            data = response.json()
            items = data if isinstance(data, list) else data["items"] if "items" in data else [data]
            item = next(p for p in items if p["id"] == 1)
            assert item["comment_count"] == expected
            assert item["like_count"] == 2 and item["liked_by_me"] and item["saved_by_me"]
            if any(p["id"] == 2 for p in items):
                assert next(p for p in items if p["id"] == 2)["comment_count"] == 1
        assert client.get("/api/posts/1").json()["comment_count"] == expected
    assert_counts(2)
    client.delete(f"/api/comments/{comments[0]['id']}", headers=headers(1))
    assert_counts(1)
    client.delete(f"/api/comments/{comments[1]['id']}", headers=headers(2))
    assert_counts(0)
    created = client.post("/api/posts", headers=headers(1), json={"content": "New", "destination_name": "Kyoto"})
    assert created.status_code == 201 and created.json()["comment_count"] == 0


def test_post_deletion_cascades_comments_and_leaves_other_posts_untouched():
    seed(posts=2)
    removed = create_comment()
    retained = create_comment(post_id=2)
    assert client.delete("/api/posts/1", headers=headers(2)).status_code == 204
    with SessionLocal() as db:
        assert db.get(Comment, removed["id"]) is None
        assert db.get(Comment, retained["id"]) is not None
    assert client.get("/api/posts/1/comments").status_code == 404
    assert client.delete(f"/api/comments/{removed['id']}", headers=headers(1)).status_code == 404
    assert client.get("/api/posts/2").json()["comment_count"] == 1


def test_user_cascade_foreign_keys_and_index():
    seed()
    comment = create_comment(user_id=1)
    with SessionLocal() as db:
        for user_id, post_id in [(999, 1), (1, 999)]:
            db.add(Comment(user_id=user_id, post_id=post_id, content="Invalid"))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
        db.query(User).filter(User.id == 1).delete()
        db.commit()
        assert db.get(Comment, comment["id"]) is None
    assert client.get("/api/posts/1").json()["comment_count"] == 0
    inspector = inspect(engine)
    assert all(fk["options"].get("ondelete") == "CASCADE" for fk in inspector.get_foreign_keys("comments"))
    assert any(idx["column_names"] == ["post_id", "created_at"] for idx in inspector.get_indexes("comments"))
    assert any(idx["name"] == "ix_posts_user_id_created_at" for idx in inspector.get_indexes("posts"))


def test_comment_list_and_post_comment_counts_do_not_issue_per_row_queries():
    seed(posts=20, users=22)
    with SessionLocal() as db:
        db.add_all([Comment(user_id=i, post_id=1, content=f"Author {i}") for i in range(1, 23)])
        db.add_all([Comment(user_id=1, post_id=i, content=f"Post {i}") for i in range(2, 21)])
        db.add_all([SavedPost(user_id=1, post_id=i) for i in range(1, 21)])
        db.commit()
    def measured(path, auth=None):
        statements = []
        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)
        event.listen(engine, "before_cursor_execute", record)
        try:
            response = client.get(path, headers=auth)
            assert response.status_code == 200
            return response.json(), len(statements)
        finally:
            event.remove(engine, "before_cursor_execute", record)
    _, small = measured("/api/posts/1/comments?limit=1")
    page, large = measured("/api/posts/1/comments?limit=20")
    assert len(page["items"]) == 20 and page["total"] == 22
    assert small == large and large <= 3
    for base in ["/api/feed", "/api/users/2/posts", "/api/users/me/saved"]:
        _, small = measured(f"{base}?limit=1", headers(1))
        page, large = measured(f"{base}?limit=20", headers(1))
        assert small == large and large <= 7
        assert len(page["items"]) == 20
        assert {p["id"]: p["comment_count"] for p in page["items"]} == {i: 22 if i == 1 else 1 for i in range(1, 21)}
