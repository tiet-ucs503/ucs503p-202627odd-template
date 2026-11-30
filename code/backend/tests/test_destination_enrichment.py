from datetime import datetime, timezone
from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event

from app.config import Settings, settings
from app.database import SessionLocal, engine
from app.main import app
from app.models.destination import Destination
from app.models.post import Post
from app.models.user import User
from app.services.auth_service import create_access_token
from app.utils import map_api
from scripts import backfill_destinations as backfill

client = TestClient(app)
ENRICHMENT = {"country": "Japan", "latitude": 35.0116, "longitude": 135.7681}
RESULT = [{"lat": "35.0116", "lon": "135.7681", "address": {"country": "Japan"}}]


def seed():
    with SessionLocal() as db:
        db.add_all([User(username=f"user{i}", full_name=f"User {i}", email=f"user{i}@example.com",
                         password_hash="unused") for i in range(1, 4)])
        db.commit()


def headers(user_id=1):
    return {"Authorization": f"Bearer {create_access_token(f'user{user_id}')}"}


def post(name="Kyoto", user_id=1):
    response = client.post("/api/posts", headers=headers(user_id),
                           json={"content": "Beautiful", "destination_name": name})
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def geocoding(monkeypatch):
    monkeypatch.setattr(settings, "MAP_API_ENABLED", True)
    monkeypatch.setattr(map_api, "_next_request_at", 0.0)


def response(payload):
    return httpx.Response(200, json=payload, request=httpx.Request("GET", settings.MAP_API_URL))


def test_geocoder_success_uses_identified_bounded_request(geocoding, monkeypatch):
    request = Mock(return_value=response(RESULT))
    monkeypatch.setattr(httpx, "get", request)
    assert map_api.geocode_destination(" Kyoto ") == ENRICHMENT
    args, kwargs = request.call_args
    assert args == (settings.MAP_API_URL,)
    assert kwargs["params"] == {"q": "Kyoto", "format": "jsonv2", "addressdetails": 1, "limit": 1}
    assert kwargs["timeout"] == 3.0
    assert "TravelSphere" in kwargs["headers"]["User-Agent"]
    assert kwargs["headers"]["Accept-Language"] == "en"


@pytest.mark.parametrize("payload", [[], {}, [None], [{"lat": "bad", "lon": "1"}],
    [{"lat": "NaN", "lon": "1"}], [{"lat": "91", "lon": "1"}],
    [{"lat": "1", "lon": "181"}], [{"lat": "1"}],
    [{"lat": "1", "lon": "2", "address": None}],
    [{"lat": "1", "lon": "2", "address": {"country": []}}]])
def test_geocoder_invalid_or_absent_results_are_safe(geocoding, monkeypatch, payload):
    monkeypatch.setattr(httpx, "get", Mock(return_value=response(payload)))
    assert map_api.geocode_destination("Unknown") is None


@pytest.mark.parametrize("failure", ["timeout", "http", "json"])
def test_geocoder_network_status_and_json_failures(geocoding, monkeypatch, failure):
    if failure == "timeout":
        request = Mock(side_effect=httpx.ReadTimeout("timed out"))
    elif failure == "http":
        request = Mock(return_value=httpx.Response(503, request=httpx.Request("GET", settings.MAP_API_URL)))
    else:
        request = Mock(return_value=httpx.Response(200, content=b"not json", request=httpx.Request("GET", settings.MAP_API_URL)))
    monkeypatch.setattr(httpx, "get", request)
    assert map_api.geocode_destination("Kyoto") is None


def test_geocoder_null_country_valid_coordinates_and_configurable_provider(geocoding, monkeypatch):
    monkeypatch.setattr(settings, "MAP_API_URL", "https://geocoder.example/search")
    monkeypatch.setattr(settings, "MAP_API_USER_AGENT", "TravelSphere test deployment")
    request = Mock(return_value=response([{"lat": "0", "lon": "0"}]))
    monkeypatch.setattr(httpx, "get", request)
    assert map_api.geocode_destination("Island") == {"country": None, "latitude": 0.0, "longitude": 0.0}
    assert request.call_args.args[0] == "https://geocoder.example/search"
    assert request.call_args.kwargs["headers"]["User-Agent"] == "TravelSphere test deployment"


def test_rate_limit_skips_without_sleep_and_busy_requests_are_skipped(geocoding, monkeypatch):
    now = [10.0]
    monkeypatch.setattr(map_api.time, "monotonic", lambda: now[0])
    request = Mock(return_value=response(RESULT))
    monkeypatch.setattr(httpx, "get", request)
    assert map_api.geocode_destination("Kyoto") == ENRICHMENT
    assert map_api.geocode_destination("Tokyo") is None
    assert request.call_count == 1
    now[0] += 1.0
    assert map_api.geocode_destination("Tokyo") == ENRICHMENT
    assert request.call_count == 2
    with map_api._request_lock:
        assert map_api.geocode_destination("Osaka") is None
    assert request.call_count == 2


def test_disabled_or_empty_queries_do_not_hit_http(monkeypatch):
    request = Mock(side_effect=AssertionError("unexpected network"))
    monkeypatch.setattr(httpx, "get", request)
    assert map_api.geocode_destination("Kyoto") is None
    monkeypatch.setattr(settings, "MAP_API_ENABLED", True)
    assert map_api.geocode_destination(" \n") is None
    request.assert_not_called()
    assert Settings.model_fields["MAP_API_ENABLED"].default is True


def test_enrichment_persists_and_existing_destination_is_not_regeocoded(geocoding, monkeypatch):
    seed()
    provider = Mock(return_value=ENRICHMENT)
    monkeypatch.setattr(map_api, "geocode_destination", provider)
    first = post(" Kyoto ")
    second = post("kYoTo", user_id=2)
    assert first["destination"] == second["destination"] == {"id": 1, "name": "Kyoto", "country": "Japan"}
    provider.assert_called_once_with("Kyoto")
    detail = client.get("/api/destinations/1").json()
    assert detail == {"id": 1, "name": "Kyoto", **ENRICHMENT, "post_count": 2, "traveler_count": 2}
    assert client.get("/api/destinations?search=JAPAN").json()[0]["id"] == 1


@pytest.mark.parametrize("failure", [None, httpx.ReadTimeout("timeout"), RuntimeError("provider failure")])
def test_failed_enrichment_never_prevents_post_creation(geocoding, monkeypatch, failure):
    seed()
    provider = Mock(side_effect=failure) if isinstance(failure, Exception) else Mock(return_value=None)
    monkeypatch.setattr(map_api, "geocode_destination", provider)
    created = post()
    assert created["destination"]["country"] is None
    with SessionLocal() as db:
        destination = db.get(Destination, 1)
        assert destination.country is destination.latitude is destination.longitude is None
        assert db.query(Post).count() == 1
    post("KYOTO")
    assert provider.call_count == 1  # failed enrichment is not retried on ordinary reads/posts


def test_disabled_enrichment_skips_provider(monkeypatch):
    seed()
    provider = Mock(side_effect=AssertionError("disabled provider called"))
    monkeypatch.setattr(map_api, "geocode_destination", provider)
    assert post()["destination"]["country"] is None
    provider.assert_not_called()


def test_popular_order_limits_static_route_and_live_detail_counts():
    seed()
    assert client.get("/api/destinations/popular").json() == []
    post("Kyoto")
    post("Kyoto")
    post("Kyoto", user_id=2)
    post("Tokyo", user_id=3)
    post("Osaka", user_id=1)
    with SessionLocal() as db:
        db.add(Destination(name="Empty"))
        db.commit()
    response = client.get("/api/destinations/popular?limit=3")
    assert response.status_code == 200
    assert [(d["name"], d["post_count"]) for d in response.json()] == [("Kyoto", 3), ("Tokyo", 1), ("Osaka", 1)]
    assert len(client.get("/api/destinations/popular?limit=1").json()) == 1
    for limit in [0, 51]:
        assert client.get(f"/api/destinations/popular?limit={limit}").status_code == 422
    detail = client.get("/api/destinations/1").json()
    assert detail["post_count"] == 3 and detail["traveler_count"] == 2
    client.delete("/api/posts/3", headers=headers(2))
    detail = client.get("/api/destinations/1").json()
    assert detail["post_count"] == 2 and detail["traveler_count"] == 1
    empty = client.get("/api/destinations/4").json()
    assert empty["post_count"] == empty["traveler_count"] == 0
    assert client.get("/api/destinations/999").status_code == 404


def test_destination_posts_keep_array_paginate_stably_and_enrich_viewer_fields():
    seed()
    ids = [post()["id"] for _ in range(6)]
    with SessionLocal() as db:
        db.query(Post).update({Post.created_at: datetime(2026, 1, 1, tzinfo=timezone.utc)})
        db.commit()
    client.post("/api/posts/1/like", headers=headers(2))
    client.post("/api/posts/1/save", headers=headers(2))
    client.post("/api/posts/1/comments", headers=headers(2), json={"content": "Hello"})
    result_ids = []
    for skip in range(0, 6, 2):
        response = client.get(f"/api/destinations/1/posts?skip={skip}&limit=2", headers=headers(2))
        assert response.status_code == 200 and isinstance(response.json(), list)
        result_ids.extend(p["id"] for p in response.json())
    assert result_ids == list(reversed(ids))
    item = client.get("/api/destinations/1/posts?skip=5&limit=1", headers=headers(2)).json()[0]
    assert item["like_count"] == item["comment_count"] == 1
    assert item["liked_by_me"] and item["saved_by_me"]
    anonymous = client.get("/api/destinations/1/posts?skip=5&limit=1").json()[0]
    assert not anonymous["liked_by_me"] and not anonymous["saved_by_me"]
    assert client.get("/api/destinations/1/posts?skip=99").json() == []
    assert client.get("/api/destinations/999/posts").status_code == 404
    assert client.get("/api/destinations/1/posts", headers={"Authorization": "Bearer invalid"}).status_code == 401
    for query in ["skip=-1", "limit=0", "limit=101"]:
        assert client.get(f"/api/destinations/1/posts?{query}").status_code == 422


def test_backfill_only_missing_values_rate_limits_and_continues_after_failure(geocoding, monkeypatch):
    with SessionLocal() as db:
        db.add_all([
            Destination(name="Partial", country="Existing", latitude=10.0),
            Destination(name="Failure"), Destination(name="Complete", **ENRICHMENT),
            Destination(name="Missing"),
        ])
        db.commit()
    clock = [10.0]
    sleeps, requests = [], []
    monkeypatch.setattr(backfill.time, "monotonic", lambda: clock[0])
    def sleep(delay):
        sleeps.append(delay)
        clock[0] += delay
    monkeypatch.setattr(backfill.time, "sleep", sleep)
    def provider(name):
        requests.append((name, clock[0]))
        if name == "Failure":
            raise httpx.ReadTimeout("timeout")
        return ENRICHMENT
    monkeypatch.setattr(map_api, "geocode_destination", provider)
    with SessionLocal() as db:
        assert backfill.backfill_destinations(db, limit=3) == {"attempted": 3, "updated": 2}
    assert [name for name, _ in requests] == ["Partial", "Failure", "Missing"]
    assert all(b[1] - a[1] >= 1.0 for a, b in zip(requests, requests[1:]))
    assert sleeps == [1.0, 1.0]
    with SessionLocal() as db:
        partial = db.get(Destination, 1)
        assert partial.country == "Existing" and partial.latitude == 10.0 and partial.longitude == ENRICHMENT["longitude"]
        assert db.get(Destination, 2).latitude is None
        assert db.get(Destination, 4).country == "Japan"


def test_backfill_disabled_limit_and_no_result(monkeypatch):
    provider = Mock(return_value=None)
    monkeypatch.setattr(map_api, "geocode_destination", provider)
    with SessionLocal() as db:
        db.add_all([Destination(name="First"), Destination(name="Second")])
        db.commit()
        assert backfill.backfill_destinations(db) == {"attempted": 0, "updated": 0}
        provider.assert_not_called()
        monkeypatch.setattr(settings, "MAP_API_ENABLED", True)
        assert backfill.backfill_destinations(db, limit=1) == {"attempted": 1, "updated": 0}
    provider.assert_called_once_with("First")


def test_destination_queries_are_bounded_with_pagination():
    seed()
    with SessionLocal() as db:
        db.add(Destination(name="Kyoto"))
        db.flush()
        db.add_all([Post(user_id=1, destination_id=1, content=str(i)) for i in range(20)])
        db.commit()
    def measure(path):
        statements = []
        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)
        event.listen(engine, "before_cursor_execute", record)
        try:
            response = client.get(path, headers=headers())
            assert response.status_code == 200
            return response.json(), len(statements)
        finally:
            event.remove(engine, "before_cursor_execute", record)
    _, small = measure("/api/destinations/1/posts?limit=1")
    items, large = measure("/api/destinations/1/posts?limit=20")
    assert len(items) == 20 and small == large and large <= 6
    _, queries = measure("/api/destinations/popular")
    assert queries <= 1
    _, queries = measure("/api/destinations/1")
    assert queries <= 2
