import os
import tempfile

# Must be set before the app is imported.
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("UPLOAD_DIR", tempfile.mkdtemp(prefix="cookbook-test-uploads-"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from backend.config import settings  # noqa: E402
from backend.database import Base, get_db  # noqa: E402
from backend.main import app  # noqa: E402
from backend.ratelimit import login_limiter  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A TestClient wired to a throw-away in-memory SQLite database."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(settings, "upload_dir", tmp_path / "uploads")
    login_limiter.reset_all()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def make_user(client, name="alice", email=None, password="password123"):
    email = email or f"{name}@example.com"
    response = client.post(
        "/api/signup", json={"email": email, "username": name, "password": password}
    )
    assert response.status_code == 201, response.text
    token = client.post("/api/login", json={"email": email, "password": password}).json()[
        "access_token"
    ]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def alice(client):
    return make_user(client, "alice")


@pytest.fixture()
def bob(client):
    return make_user(client, "bob")


def recipe_payload(**overrides):
    payload = {
        "title": "Tomato Soup",
        "description": "Simple and warm",
        "instructions": "Chop, simmer, blend.",
        "cooking_time": 30,
        "servings": 2,
        "calories": 250,
        "devices": ["Stove"],
        "allergens": ["Dairy"],
        "ingredients": [
            {"name": "Tomato", "quantity": "6"},
            {"name": "Cream", "quantity": "100 ml"},
        ],
    }
    payload.update(overrides)
    return payload
