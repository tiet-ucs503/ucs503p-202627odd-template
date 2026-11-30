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


def headers(user_id):
    return {"Authorization": f"Bearer {create_access_token(f'user{user_id}')}"}


def seed(count=5):
    with SessionLocal() as db:
        db.add_all([User(username=f"user{i}", full_name=f"Traveler {i}",
                         email=f"user{i}@example.com", password_hash="unused")
                    for i in range(1, count + 1)])
        db.add(Destination(name="Kyoto"))
        db.commit()


def post(user_id, content="Hello"):
    response = client.post("/api/posts", headers=headers(user_id),
                           json={"content": content, "destination_name": "Kyoto"})
    assert response.status_code == 201
    return response.json()


def follow(follower, followed):
    response = client.post("/api/follows", headers=headers(follower), json={"followed_id": followed})
    assert response.status_code == 201


def measured_get(path, auth=None):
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


def test_follow_post_unfollow_feed_and_profile_flow():
    seed()
    own = post(1)
    other = post(3)
    assert client.get("/api/feed", headers=headers(1)).json() == {"items": [], "total": 0}
    follow(1, 2)
    first = post(2, "First")
    second = post(2, "Second")
    result = client.get("/api/feed", headers=headers(1)).json()
    assert [p["id"] for p in result["items"]] == [second["id"], first["id"]]
    assert result["total"] == 2
    assert result["items"][0]["user"]["full_name"] == "Traveler 2"
    included = client.get("/api/feed?include_own=true", headers=headers(1)).json()
    assert {p["id"] for p in included["items"]} == {own["id"], first["id"], second["id"]}
    assert other["id"] not in {p["id"] for p in included["items"]}
    profile = client.get("/api/users/2/posts?limit=1").json()
    assert profile["total"] == 2 and profile["items"][0]["id"] == second["id"]
    assert client.get("/api/users/2/posts?skip=1&limit=1", headers=headers(1)).json()["items"][0]["id"] == first["id"]
    assert client.delete("/api/follows/2", headers=headers(1)).status_code == 204
    assert client.get("/api/feed", headers=headers(1)).json() == {"items": [], "total": 0}
    assert client.get("/api/users/2/posts").json()["total"] == 2
    # Own-post opt-in works even when nobody is followed.
    assert client.get("/api/feed?include_own=true", headers=headers(1)).json()["total"] == 1
    assert client.get("/api/users/999/posts").status_code == 404
    assert client.get("/api/users/5/posts").json() == {"items": [], "total": 0}


def test_tied_timestamps_paginate_without_duplicates_or_gaps():
    seed()
    follow(1, 2)
    for i in range(12):
        post(2, str(i))
    with SessionLocal() as db:
        db.query(Post).update({Post.created_at: datetime(2026, 1, 1, tzinfo=timezone.utc)})
        db.commit()
    for base, auth in [("/api/feed", headers(1)), ("/api/users/2/posts", None)]:
        ids = []
        for skip in range(0, 12, 3):
            result = client.get(f"{base}?skip={skip}&limit=3", headers=auth).json()
            assert result["total"] == 12
            ids.extend(p["id"] for p in result["items"])
        assert ids == list(range(12, 0, -1))


def test_profile_counts_and_viewer_flags():
    seed()
    follow(1, 2)
    follow(3, 2)
    follow(2, 3)
    for viewer in [None, 1, 2, 4]:
        response = client.get("/api/users/2", headers=headers(viewer) if viewer else None)
        profile = response.json()
        assert profile["followers_count"] == 2
        assert profile["following_count"] == 1
        assert profile["is_following"] == (viewer == 1)
        assert profile["is_me"] == (viewer == 2)
    updated = client.patch("/api/users/me", headers=headers(2), json={"bio": "Traveling"}).json()
    assert updated["is_me"] is True and updated["followers_count"] == 2
    assert client.get("/api/users/me", headers=headers(2)).json() == {
        "id": 2, "username": "user2", "email": "user2@example.com", "full_name": "Traveler 2"}
    client.delete("/api/follows/2", headers=headers(1))
    updated = client.get("/api/users/2", headers=headers(1)).json()
    assert updated["followers_count"] == 1 and updated["is_following"] is False


@pytest.mark.parametrize("path", ["/api/users", "/api/users/2/followers", "/api/users/1/following", "/api/destinations/1/travelers"])
def test_user_lists_flags_pagination_and_anonymous_defaults(path):
    seed()
    follow(1, 2)
    follow(3, 2)
    follow(1, 3)
    for i in range(1, 6):
        post(i)
        post(i)  # destination travelers must still be distinct
    result = client.get(path, headers=headers(1)).json()
    assert isinstance(result, list)
    assert len({u["id"] for u in result}) == len(result)
    for user in result:
        assert user["is_me"] == (user["id"] == 1)
        assert user["is_following"] == (user["id"] in {2, 3})
    anonymous = client.get(path).json()
    assert all(not u["is_me"] and not u["is_following"] for u in anonymous)
    assert client.get(f"{path}?skip=1&limit=1", headers=headers(1)).json() == result[1:2]
    assert client.get(f"{path}?skip=999").json() == []


def test_case_insensitive_search_and_missing_list_targets():
    seed()
    assert [u["id"] for u in client.get("/api/users?search=TRAVELER%202").json()] == [2]
    for path in ["/api/users/999/followers", "/api/users/999/following", "/api/destinations/999/travelers"]:
        assert client.get(path).status_code == 404


@pytest.mark.parametrize("path", ["/api/users", "/api/users/1", "/api/users/1/posts", "/api/users/1/followers", "/api/users/1/following", "/api/destinations/1/travelers"])
@pytest.mark.parametrize("kind", ["garbage", "expired", "unknown", "missing-sub", "basic", "empty"])
def test_optional_auth_rejects_present_invalid_headers(path, kind):
    seed()
    if kind in {"expired", "unknown", "missing-sub"}:
        payload = {"exp": datetime.now(timezone.utc) + timedelta(hours=1)}
        if kind == "expired":
            payload.update(sub="user1", exp=datetime.now(timezone.utc) - timedelta(hours=1))
        elif kind == "unknown":
            payload["sub"] = "nobody"
        value = "Bearer " + jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
    else:
        value = {"garbage": "Bearer garbage", "basic": "Basic abc", "empty": ""}[kind]
    assert client.get(path, headers={"Authorization": value}).status_code == 401


def test_suggestions_mutual_ranking_post_counts_id_and_recent_fallback():
    seed(9)
    follow(1, 2)
    follow(1, 3)
    for follower, followed in [(2, 4), (3, 4), (2, 5), (2, 6), (2, 7)]:
        follow(follower, followed)
    # Candidate 4 wins via mutual count even though 5 has more posts.
    post(5)
    post(5)
    post(6)
    post(7)
    post(8)  # most recent non-mutual poster fills before a user without posts
    result = client.get("/api/users/suggestions?limit=6", headers=headers(1))
    assert result.status_code == 200  # static route must precede /{user_id}
    suggestions = result.json()
    assert [u["id"] for u in suggestions] == [4, 5, 6, 7, 8, 9]
    assert [u["mutual_count"] for u in suggestions] == [2, 1, 1, 1, 0, 0]
    assert all(not u["is_me"] and not u["is_following"] for u in suggestions)
    assert client.get("/api/users/suggestions").status_code == 401
    assert len(client.get("/api/users/suggestions?limit=1", headers=headers(1)).json()) == 1
    for target in [4, 5, 6, 7, 8, 9]:
        follow(1, target)
    assert client.get("/api/users/suggestions", headers=headers(1)).json() == []


@pytest.mark.parametrize("path,max_limit", [("/api/users", 100), ("/api/users/1/followers", 100), ("/api/users/1/following", 100), ("/api/destinations/1/travelers", 100), ("/api/users/1/posts", 50), ("/api/users/suggestions", 50)])
def test_pagination_limits(path, max_limit):
    seed()
    for query in ["limit=0", f"limit={max_limit + 1}"]:
        assert client.get(f"{path}?{query}", headers=headers(1)).status_code == 422
    if "suggestions" not in path:
        assert client.get(f"{path}?skip=-1", headers=headers(1)).status_code == 422


def test_viewer_list_profile_posts_and_suggestions_query_counts_are_bounded():
    seed(22)
    with SessionLocal() as db:
        db.add_all([Follow(follower_id=1, followed_id=i) for i in range(2, 22)])
        db.add_all([Post(user_id=i, destination_id=1, content="Hi") for i in range(2, 23)])
        db.add_all([Post(user_id=2, destination_id=1, content=f"Extra {i}") for i in range(20)])
        db.commit()
    for path in ["/api/users", "/api/users/1/following", "/api/destinations/1/travelers", "/api/users/2/posts"]:
        _, one_count = measured_get(f"{path}?limit=1", headers(1))
        result, many_count = measured_get(f"{path}?limit=20", headers(1))
        assert len(result["items"] if isinstance(result, dict) else result) == 20
        assert one_count == many_count and many_count <= (7 if path.endswith("/posts") else 4)
    _, profile_count = measured_get("/api/users/2", headers(1))
    assert profile_count <= 7
    _, suggestion_count = measured_get("/api/users/suggestions", headers(1))
    assert suggestion_count <= 3
