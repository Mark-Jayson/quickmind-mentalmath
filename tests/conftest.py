"""Integration-test fixtures.

These tests run the real API against a real Postgres database. Point
TEST_DATABASE_URL at a throwaway database (NOT production — tables are
truncated between tests), e.g. a Neon branch or a local Postgres:

    TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/quickmind_test pytest
"""
import os
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

if TEST_DATABASE_URL:
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["JWT_SECRET"] = "test-secret-" + uuid.uuid4().hex
os.environ.pop("GOOGLE_CLIENT_ID", None)

import psycopg  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api import init_db  # noqa: E402
from api._lib import ratelimit  # noqa: E402
from api.index import app  # noqa: E402


@pytest.fixture(scope="session")
def database():
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL not set; skipping integration tests")
    init_db.main()
    # Running it twice must be harmless (deploys run it every time).
    init_db.main()
    yield


@pytest.fixture(autouse=True)
def clean_tables(database):
    with psycopg.connect(TEST_DATABASE_URL) as conn:
        conn.execute(
            "TRUNCATE users, profiles, user_badges, user_lesson_progress, mathlympics_sessions,"
            " mathlympics_games, auth_tokens CASCADE"
        )
    ratelimit.reset()
    yield



@pytest.fixture(scope="session")
def client(database):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_user(client):
    def _make(username="mathlete", email=None, password="correct-horse-1", display_name="Math Lete"):
        email = email or f"{username}@example.com"
        res = client.post(
            "/api/auth/signup",
            json={"email": email, "password": password, "username": username, "display_name": display_name},
        )
        assert res.status_code == 201, res.text
        data = res.json()
        return {**data, "headers": {"Authorization": f"Bearer {data['token']}"}}

    return _make
