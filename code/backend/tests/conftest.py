"""Select a disposable PostgreSQL database before any application imports."""
import os
import secrets
from pathlib import Path

import pytest
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

BACKEND_ROOT = Path(__file__).resolve().parents[1]
env = dotenv_values(BACKEND_ROOT / ".env")
dev_url = make_url(os.environ.get("DATABASE_URL") or env["DATABASE_URL"])
test_url = make_url(
    os.environ.get("TEST_DATABASE_URL")
    or env.get("TEST_DATABASE_URL")
    or dev_url.set(database="travelsphere_test").render_as_string(hide_password=False)
)
if (
    test_url.get_backend_name() != "postgresql"
    or not test_url.database
    or not test_url.database.endswith("_test")
    or test_url.database == dev_url.database
):
    raise pytest.UsageError(
        "TEST_DATABASE_URL must select a separate PostgreSQL database ending in '_test'; "
        "refusing to migrate or truncate the development database."
    )
os.environ["DATABASE_URL"] = test_url.render_as_string(hide_password=False)
os.environ["DEBUG"] = "false"
os.environ["JWT_SECRET"] = secrets.token_urlsafe(32)
os.environ["MAP_API_ENABLED"] = "false"

# Deliberately imported after DATABASE_URL is redirected. Legacy tests import
# SessionLocal directly, so a get_db dependency override alone is insufficient.
from alembic import command
from alembic.config import Config
from app.database import SessionLocal, engine
from app.main import app
from app.utils import file_upload


@pytest.fixture(scope="session", autouse=True)
def migrated_test_database():
    admin = create_engine(test_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": test_url.database},
            ).scalar()
            if not exists:
                identifier = connection.dialect.identifier_preparer.quote_identifier(test_url.database)
                connection.exec_driver_sql(f"CREATE DATABASE {identifier} TEMPLATE template0")
    finally:
        admin.dispose()
    with engine.connect() as connection:
        assert connection.execute(text("SELECT current_database()")).scalar_one() == test_url.database
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    command.upgrade(config, "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_test_database(migrated_test_database):
    def truncate():
        with SessionLocal() as db:
            # Verify the actual connection immediately before destructive cleanup.
            actual = db.execute(text("SELECT current_database()")).scalar_one()
            assert actual == test_url.database and actual != dev_url.database
            db.execute(text("TRUNCATE TABLE users, destinations, posts, follows RESTART IDENTITY CASCADE"))
            db.commit()
    truncate()
    yield
    truncate()


@pytest.fixture(autouse=True)
def isolated_uploads(tmp_path, monkeypatch):
    root = tmp_path / "uploads"
    images = root / "images"
    images.mkdir(parents=True)
    monkeypatch.setattr(file_upload, "UPLOAD_ROOT", images)
    mount = next(route for route in app.routes if getattr(route, "name", None) == "uploads")
    monkeypatch.setattr(mount.app, "directory", str(root))
    monkeypatch.setattr(mount.app, "all_directories", [str(root)])


@pytest.fixture(autouse=True)
def no_external_http(monkeypatch):
    import httpx
    from app.config import settings
    monkeypatch.setattr(settings, "MAP_API_ENABLED", False)
    def reject_network(*args, **kwargs):
        raise AssertionError("Tests must mock external HTTP requests")
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", reject_network)
