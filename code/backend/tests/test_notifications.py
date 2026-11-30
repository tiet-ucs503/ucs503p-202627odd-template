from concurrent.futures import ThreadPoolExecutor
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
from app.models.like import Like
from app.models.notification import Notification
from app.models.post import Post
from app.models.user import User
from app.schemas.comment import CommentCreate
from app.services.auth_service import create_access_token
from app.services.comment_service import create_comment, delete_comment
from app.services.follow_service import follow_user, unfollow_user
from app.services.post_service import set_post_like

client = TestClient(app)


def headers(user_id):
    return {"Authorization": f"Bearer {create_access_token(f'user{user_id}')}"}


def seed(users=3):
    with SessionLocal() as db:
        db.add_all([User(username=f"user{i}", full_name=f"User {i}", email=f"user{i}@example.com",
                         password_hash="unused") for i in range(1, users + 1)])
        db.add(Destination(name="Kyoto"))
        db.flush()
        db.add(Post(user_id=2, destination_id=1, content="x" * 120, image_url="/uploads/images/photo.png"))
        db.commit()


def events():
    assert client.post("/api/follows", headers=headers(1), json={"followed_id": 2}).status_code == 201
    assert client.post("/api/posts/1/like", headers=headers(1)).status_code == 200
    response = client.post("/api/posts/1/comments", headers=headers(1), json={"content": "Hello"})
    assert response.status_code == 201
    return response.json()["id"]


def notifications(user_id=2, query=""):
    response = client.get(f"/api/notifications{query}", headers=headers(user_id))
    assert response.status_code == 200
    return response.json()


def test_events_target_correct_recipient_and_return_public_shapes():
    seed()
    comment_id = events()
    result = notifications()
    assert result["total"] == result["unread_count"] == 3
    assert [item["type"] for item in result["items"]] == ["comment", "like", "follow"]
    for item in result["items"]:
        assert item["actor"] == {"id": 1, "username": "user1", "full_name": "User 1", "profile_picture_url": None}
        assert item["is_read"] is False
        assert datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")).utcoffset().total_seconds() == 0
        if item["type"] == "follow":
            assert item["post"] is None and item["comment_id"] is None
        else:
            assert item["post"] == {"id": 1, "content_preview": "x" * 100 + "…", "image_url": "/uploads/images/photo.png"}
            assert item["comment_id"] == (comment_id if item["type"] == "comment" else None)
    for other in [1, 3]:
        assert notifications(other) == {"items": [], "total": 0, "unread_count": 0}
    assert client.get("/api/notifications/unread-count", headers=headers(2)).json() == {"unread_count": 3}


def test_self_actions_and_saves_never_notify():
    seed()
    client.post("/api/posts/1/like", headers=headers(2))
    client.post("/api/posts/1/comments", headers=headers(2), json={"content": "My post"})
    client.post("/api/posts/1/save", headers=headers(1))
    assert client.post("/api/follows", headers=headers(2), json={"followed_id": 2}).status_code == 400
    assert notifications()["total"] == 0


def test_duplicate_and_undo_actions_cleanup_and_recreate_fresh_notifications():
    seed()
    comment_id = events()
    before = {n["type"]: n for n in notifications()["items"]}
    client.post(f"/api/notifications/{before['like']['id']}/read", headers=headers(2))
    assert client.post("/api/follows", headers=headers(1), json={"followed_id": 2}).status_code == 400
    for _ in range(2):
        client.post("/api/posts/1/like", headers=headers(1))
    repeated = {n["type"]: n for n in notifications()["items"]}
    assert repeated["like"]["id"] == before["like"]["id"]
    assert repeated["like"]["is_read"] is True
    for _ in range(2):
        assert client.delete("/api/posts/1/like", headers=headers(1)).status_code == 200
    assert client.delete("/api/follows/2", headers=headers(1)).status_code == 204
    assert client.delete(f"/api/comments/{comment_id}", headers=headers(2)).status_code == 204
    assert notifications() == {"items": [], "total": 0, "unread_count": 0}
    client.post("/api/posts/1/like", headers=headers(1))
    fresh = notifications()["items"]
    assert len(fresh) == 1 and fresh[0]["id"] != before["like"]["id"]
    assert fresh[0]["is_read"] is False
    assert fresh[0]["created_at"] >= before["like"]["created_at"]
    client.post("/api/follows", headers=headers(1), json={"followed_id": 2})
    assert len([n for n in notifications()["items"] if n["type"] == "follow"]) == 1


def test_read_read_all_unread_filter_and_cross_user_isolation():
    seed()
    events()
    client.post("/api/follows", headers=headers(1), json={"followed_id": 3})
    notification_id = notifications()["items"][0]["id"]
    for _ in range(2):
        response = client.post(f"/api/notifications/{notification_id}/read", headers=headers(2))
        assert response.status_code == 200 and response.json()["is_read"] is True
    unread = notifications(query="?unread_only=true&limit=1")
    assert len(unread["items"]) == 1 and unread["total"] == unread["unread_count"] == 2
    assert all(not n["is_read"] for n in unread["items"])
    all_rows = notifications(query="?limit=1")
    assert all_rows["total"] == 3 and all_rows["unread_count"] == 2
    assert notifications(query="?skip=99")["unread_count"] == 2
    assert client.post(f"/api/notifications/{notification_id}/read", headers=headers(1)).status_code == 404
    assert client.post("/api/notifications/999/read", headers=headers(2)).status_code == 404
    assert client.post("/api/notifications/read-all", headers=headers(2)).json() == {"updated": 2}
    assert client.post("/api/notifications/read-all", headers=headers(2)).json() == {"updated": 0}
    assert notifications(query="?unread_only=true") == {"items": [], "total": 0, "unread_count": 0}
    assert client.get("/api/notifications/unread-count", headers=headers(2)).json() == {"unread_count": 0}
    assert notifications(3)["unread_count"] == 1


@pytest.mark.parametrize("method,path", [("get", "/api/notifications"), ("get", "/api/notifications/unread-count"),
                                         ("post", "/api/notifications/1/read"), ("post", "/api/notifications/read-all")])
def test_every_notification_endpoint_requires_auth(method, path):
    for auth in [None, {"Authorization": "Bearer invalid"}]:
        assert client.request(method, path, headers=auth).status_code == 401


def test_newest_first_pagination_ties_and_validation():
    seed()
    events()
    with SessionLocal() as db:
        db.query(Notification).update({Notification.created_at: datetime(2026, 1, 1, tzinfo=timezone.utc)})
        db.commit()
    ids = []
    for skip in range(3):
        data = notifications(query=f"?skip={skip}&limit=1")
        assert data["total"] == 3 and data["unread_count"] == 3
        ids.append(data["items"][0]["id"])
    assert ids == sorted(ids, reverse=True) and len(set(ids)) == 3
    assert notifications(query="?skip=99")["items"] == []
    for query in ["skip=-1", "limit=0", "limit=51", "unread_only=invalid"]:
        assert client.get(f"/api/notifications?{query}", headers=headers(2)).status_code == 422


@pytest.mark.parametrize("action,model", [("follow", Follow), ("like", Like), ("comment", Comment)])
def test_event_and_notification_rollback_together_on_notification_insert_failure(action, model):
    seed()
    def reject(mapper, connection, target):
        raise RuntimeError("simulated notification persistence failure")
    event.listen(Notification, "before_insert", reject)
    try:
        with SessionLocal() as db:
            with pytest.raises(RuntimeError, match="simulated notification"):
                if action == "follow":
                    follow_user(db, 1, 2)
                elif action == "like":
                    set_post_like(db, 1, 1, True)
                else:
                    create_comment(db, 1, 1, CommentCreate(content="Hi"))
            db.rollback()
    finally:
        event.remove(Notification, "before_insert", reject)
    with SessionLocal() as db:
        assert db.query(model).count() == 0
        assert db.query(Notification).count() == 0


@pytest.mark.parametrize("action", ["follow", "like", "comment"])
def test_undo_and_notification_cleanup_rollback_together(action):
    seed()
    comment_id = events()
    def reject(session):
        raise RuntimeError("simulated commit failure")
    with SessionLocal() as db:
        event.listen(db, "before_commit", reject)
        try:
            with pytest.raises(RuntimeError, match="simulated commit"):
                if action == "follow":
                    unfollow_user(db, 1, 2)
                elif action == "like":
                    set_post_like(db, 1, 1, False)
                else:
                    delete_comment(db, comment_id, 1)
            db.rollback()
        finally:
            event.remove(db, "before_commit", reject)
    with SessionLocal() as db:
        assert db.query(Follow).count() == db.query(Like).count() == db.query(Comment).count() == 1
        assert db.query(Notification).count() == 3


def test_post_deletion_removes_post_notifications_but_preserves_follow():
    seed()
    events()
    client.delete("/api/posts/1", headers=headers(2))
    result = notifications()
    assert result["total"] == result["unread_count"] == 1
    assert result["items"][0]["type"] == "follow"


@pytest.mark.parametrize("deleted_user", [1, 2])
def test_actor_recipient_cascade_and_type_check(deleted_user):
    seed()
    events()
    with SessionLocal() as db:
        db.add(Notification(recipient_id=2, actor_id=1, type="invalid"))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        db.query(User).filter(User.id == deleted_user).delete()
        db.commit()
        assert db.query(Notification).count() == 0
    inspector = inspect(engine)
    assert len(inspector.get_foreign_keys("notifications")) == 4
    assert all(fk["options"].get("ondelete") == "CASCADE" for fk in inspector.get_foreign_keys("notifications"))
    assert any(idx["column_names"] == ["recipient_id", "is_read", "created_at"]
               for idx in inspector.get_indexes("notifications"))


def test_concurrent_duplicate_likes_create_one_notification():
    seed()
    def like(_):
        with TestClient(app) as local:
            return local.post("/api/posts/1/like", headers=headers(1))
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(like, range(4)))
    assert all(r.status_code == 200 for r in responses)
    assert notifications()["total"] == 1


def test_notification_lists_load_distinct_actors_and_posts_without_n_plus_one():
    seed(users=23)
    with SessionLocal() as db:
        for actor_id in range(3, 23):
            post = Post(user_id=2, destination_id=1, content=f"Post {actor_id}")
            db.add(post)
            db.flush()
            db.add(Notification(recipient_id=2, actor_id=actor_id, type="like", post_id=post.id))
        db.commit()
    def measured(limit):
        statements = []
        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)
        event.listen(engine, "before_cursor_execute", record)
        try:
            response = client.get(f"/api/notifications?limit={limit}", headers=headers(2))
            assert response.status_code == 200
            return response.json(), len(statements)
        finally:
            event.remove(engine, "before_cursor_execute", record)
    _, small = measured(1)
    page, large = measured(20)
    assert len(page["items"]) == page["total"] == page["unread_count"] == 20
    assert small == large and large <= 4
    assert len({n["actor"]["id"] for n in page["items"]}) == 20
    assert len({n["post"]["id"] for n in page["items"]}) == 20
    assert all(n["post"]["content_preview"] == f"Post {n['actor']['id']}" for n in page["items"])
