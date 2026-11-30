"""Exercise the complete API against a running server; creates three test accounts."""
import argparse
import base64
import secrets
from uuid import uuid4

import httpx


PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aY9sAAAAASUVORK5CYII=")


def run_smoke(client):
    def request(method, path, expected=200, **kwargs):
        response = client.request(method, path, **kwargs)
        if response.status_code != expected:
            raise RuntimeError(f"{method} {path}: expected {expected}, got {response.status_code}")
        return response

    def get(path, auth=None):
        return request("GET", path, headers=auth).json()

    run_id = uuid4().hex[:10]
    password = secrets.token_urlsafe(18)
    users, auth, posts = {}, {}, []
    following = False
    try:
        assert get("/api/health") == {"status": "ok"}
        for role in ("amy", "bob", "charlie"):
            username = f"smoke_{run_id}_{role}"
            users[role] = request("POST", "/api/auth/register", 201, json={
                "username": username, "email": f"{username}@example.com", "password": password,
                "full_name": f"Smoke {role.title()}",
            }).json()
            token = request("POST", "/api/auth/login", json={"username": username, "password": password}).json()["access_token"]
            auth[role] = {"Authorization": f"Bearer {token}"}
        amy, bob, charlie = (users[role]["id"] for role in ("amy", "bob", "charlie"))
        assert get("/api/users/me", auth["amy"])["id"] == amy
        profile = request("PATCH", "/api/users/me", headers=auth["amy"], json={"bio": "Local API smoke test"}).json()
        assert profile["is_me"] and profile["bio"] == "Local API smoke test"
        assert get(f"/api/users/{amy}")["post_count"] == 0
        upload = request("POST", "/api/uploads/images", 201, headers=auth["amy"],
                         files={"file": ("smoke.png", PNG, "image/png")}).json()["url"]
        downloaded = request("GET", upload)
        assert downloaded.content == PNG and downloaded.headers["content-type"] == "image/png"
        for role, destination in [("bob", "Kyoto, Japan"), ("bob", "Oslo, Norway"), ("amy", "Kyoto, Japan")]:
            created = request("POST", "/api/posts", 201, headers=auth[role], json={
                "content": f"Smoke test {run_id}: {destination}", "destination_name": destination,
                "image_url": upload,
            }).json()
            posts.append((created["id"], role))
        first, second, own = (post_id for post_id, _ in posts)
        kyoto = get(f"/api/posts/{first}")["destination"]["id"]
        assert {first, second, own} <= {p["id"] for p in get("/api/posts")}
        assert get("/api/users?search=" + users["bob"]["username"])[0]["id"] == bob
        request("POST", "/api/follows", 201, headers=auth["amy"], json={"followed_id": bob})
        following = True
        assert get(f"/api/users/{bob}", auth["amy"])["is_following"]
        assert amy in {u["id"] for u in get(f"/api/users/{bob}/followers")}
        assert bob in {u["id"] for u in get(f"/api/users/{amy}/following", auth["amy"])}
        assert all(u["id"] not in {amy, bob} for u in get("/api/users/suggestions", auth["amy"]))
        assert {p["id"] for p in get("/api/feed", auth["amy"])["items"]} == {first, second}
        assert get("/api/feed?include_own=true", auth["amy"])["total"] == 3
        assert get(f"/api/users/{bob}/posts")["total"] == 2
        like = request("POST", f"/api/posts/{first}/like", headers=auth["amy"]).json()
        assert like["liked_by_me"] and like["like_count"] == 1
        assert request("POST", f"/api/posts/{first}/like", headers=auth["amy"]).json()["like_count"] == 1
        comment = request("POST", f"/api/posts/{first}/comments", 201, headers=auth["charlie"],
                          json={"content": "  Looks great!  "}).json()
        assert comment["content"] == "Looks great!" and comment["user"]["id"] == charlie
        assert get(f"/api/posts/{first}/comments")["total"] == 1
        notice = get("/api/notifications", auth["bob"])
        assert {n["type"] for n in notice["items"]} == {"follow", "like", "comment"}
        assert notice["unread_count"] == 3
        notification_id = notice["items"][0]["id"]
        request("POST", f"/api/notifications/{notification_id}/read", 404, headers=auth["amy"])
        assert request("POST", f"/api/notifications/{notification_id}/read", headers=auth["bob"]).json()["is_read"]
        assert get("/api/notifications/unread-count", auth["bob"])["unread_count"] == 2
        assert get("/api/notifications?unread_only=true", auth["bob"])["total"] == 2
        assert request("POST", "/api/notifications/read-all", headers=auth["bob"]).json() == {"updated": 2}
        request("POST", f"/api/posts/{first}/save", headers=auth["amy"])
        saved = get("/api/users/me/saved", auth["amy"])
        assert saved["total"] == 1 and saved["items"][0]["saved_by_me"] and saved["items"][0]["comment_count"] == 1
        assert kyoto in {d["id"] for d in get("/api/destinations?search=Kyoto")}
        assert get(f"/api/destinations/{kyoto}")["post_count"] >= 2
        assert first in {p["id"] for p in get(f"/api/destinations/{kyoto}/posts", auth["amy"])}
        assert {amy, bob} <= {u["id"] for u in get(f"/api/destinations/{kyoto}/travelers")}
        assert isinstance(get("/api/destinations/popular?limit=10"), list)
        request("DELETE", f"/api/comments/{comment['id']}", 204, headers=auth["bob"])
        assert get(f"/api/posts/{first}")["comment_count"] == 0
        assert request("DELETE", f"/api/posts/{first}/like", headers=auth["amy"]).json()["like_count"] == 0
        assert not request("DELETE", f"/api/posts/{first}/save", headers=auth["amy"]).json()["saved_by_me"]
        request("POST", f"/api/posts/{first}/save", headers=auth["amy"])
        request("DELETE", f"/api/posts/{first}", 403, headers=auth["amy"])
        request("DELETE", f"/api/posts/{first}", 204, headers=auth["bob"])
        request("GET", f"/api/posts/{first}", 404)
        for path in ["/api/feed", f"/api/users/{bob}/posts", "/api/users/me/saved"]:
            assert first not in {p["id"] for p in get(path, auth["amy"])["items"]}
        assert first not in {p["id"] for p in get(f"/api/destinations/{kyoto}/posts")}
        request("DELETE", f"/api/follows/{bob}", 204, headers=auth["amy"])
        following = False
        assert get("/api/feed", auth["amy"]) == {"items": [], "total": 0}
        assert request("POST", "/api/auth/logout", headers=auth["amy"]).json() == {"detail": "logged out"}
        return {"result": "passed", "run_id": run_id, "users_created": 3}
    finally:
        # Only remove posts/follows created by this run. Account/upload delete
        # endpoints do not exist, so those artifacts remain on persistent servers.
        for post_id, role in posts:
            try:
                client.delete(f"/api/posts/{post_id}", headers=auth[role])
            except httpx.HTTPError:
                pass
        if following:
            try:
                client.delete(f"/api/follows/{users['bob']['id']}", headers=auth["amy"])
            except httpx.HTTPError:
                pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=15.0) as client:
        print(run_smoke(client))


if __name__ == "__main__":
    main()
