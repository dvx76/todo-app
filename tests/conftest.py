"""Shared pytest fixtures for this lesson.

The tests import the app from the package backend (from backend.main import app).
That works because tests/ has an __init__.py: pytest then puts the lesson
folder on sys.path. Run pytest from the lesson folder.

The repository tests need a separate, empty test database:
    createdb todo_test
"""

import os
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import DictRow

from backend.database import connect
from backend.dependencies import get_todo_repository
from backend.main import app
from backend.repository import PostgresTodoRepository
from backend.service import TodoService
from tests.fake_repository import FakeTodoRepository

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/todo_test"
)
SCHEMA = Path(__file__).parents[1] / "schema.sql"

# --- Without a database (unit tests and API tests) ------------------------


@pytest.fixture
def fake_repository() -> FakeTodoRepository:
    # A fresh, empty repository for every test.
    return FakeTodoRepository()


@pytest.fixture
def service(fake_repository: FakeTodoRepository) -> TodoService:
    return TodoService(fake_repository)


@pytest.fixture
def client(fake_repository: FakeTodoRepository) -> Iterator[TestClient]:
    # The app gets the fake repository instead of the PostgreSQL one.
    app.dependency_overrides[get_todo_repository] = lambda: fake_repository
    yield TestClient(app)
    app.dependency_overrides.clear()


# --- With the test database (repository tests) -----------------------------


@pytest.fixture(scope="session")
def test_database() -> None:
    """Recreate the tables once per test run."""
    with connect(TEST_DATABASE_URL) as conn:
        conn.execute("DROP TABLE IF EXISTS todo_tag, tag, todo")
        # read_bytes(): psycopg only accepts SQL from a file as bytes, because
        # text from a file is not a LiteralString.
        conn.execute(SCHEMA.read_bytes())


@pytest.fixture
def conn(test_database: None) -> Iterator[psycopg.Connection[DictRow]]:
    with connect(TEST_DATABASE_URL) as conn:
        # Every test starts with empty tables and ids starting at 1.
        conn.execute("TRUNCATE todo_tag, tag, todo RESTART IDENTITY")
        yield conn


@pytest.fixture
def repository(conn: psycopg.Connection[DictRow]) -> PostgresTodoRepository:
    return PostgresTodoRepository(conn)
