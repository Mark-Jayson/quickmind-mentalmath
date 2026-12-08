import os

import psycopg
import pytest
from fastapi.testclient import TestClient

from api._lib.db import get_database_url
from api.index import app

ALL_TABLES = "users, profiles, badges, user_badges, lessons, user_lesson_progress, mathlympics_sessions"


def test_missing_tables_give_readable_error_and_startup_recreates_them(client):
    # Simulates a fresh database where nothing has created the tables yet.
    with psycopg.connect(os.environ["TEST_DATABASE_URL"]) as conn:
        conn.execute(f"DROP TABLE IF EXISTS {ALL_TABLES} CASCADE")

    res = client.post(
        "/api/auth/signup",
        json={"email": "new@example.com", "password": "password123", "username": "newbie"},
    )
    assert res.status_code == 503
    assert "isn't set up" in res.json()["detail"]

    # Starting the app again creates the tables, and signup works.
    with TestClient(app) as fresh:
        res = fresh.post(
            "/api/auth/signup",
            json={"email": "new@example.com", "password": "password123", "username": "newbie"},
        )
        assert res.status_code == 201, res.text
        assert len(fresh.get("/api/lessons").json()) == 10


def test_database_url_copy_paste_slips_are_cleaned(monkeypatch):
    url = "postgresql://u:p@ep-x-pooler.aws.neon.tech/neondb?sslmode=require"
    for raw in (url, f"  {url}\n", f"'{url}'", f"psql '{url}'", f'"{url}"'):
        monkeypatch.setenv("DATABASE_URL", raw)
        assert get_database_url() == url

    monkeypatch.setenv("DATABASE_URL", "ep-x-pooler.aws.neon.tech/neondb")
    with pytest.raises(RuntimeError, match="postgresql://"):
        get_database_url()

    monkeypatch.setenv("DATABASE_URL", "")
    with pytest.raises(RuntimeError, match="not set"):
        get_database_url()
