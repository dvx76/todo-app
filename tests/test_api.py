"""API tests (Testing module, lessons 5-6).

Real HTTP requests through FastAPI with TestClient, but with the fake
repository instead of PostgreSQL. We check what the contract promises:
status codes and the shape of the responses.
"""

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend.dependencies import get_todo_repository
from backend.main import app
from backend.repository import PostgresTodoRepository


def create(client: TestClient, **fields: object) -> dict:
    response = client.post("/todos", json={"title": "A todo", **fields})
    assert response.status_code == 201
    return response.json()


def test_create_todo(client: TestClient) -> None:
    response = client.post(
        "/todos",
        json={"title": "Buy groceries", "due_date": "2026-11-07", "tags": ["Home"]},
    )

    assert response.status_code == 201
    todo = response.json()
    assert todo["id"] == 1
    assert todo["title"] == "Buy groceries"
    assert todo["description"] is None
    assert todo["due_date"] == "2026-11-07"
    assert todo["completed"] is False
    assert todo["tags"] == ["home"]
    assert todo["created_at"].endswith("Z")


def test_create_todo_without_title(client: TestClient) -> None:
    response = client.post("/todos", json={"description": "No title"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "title"]


def test_create_todo_with_empty_title(client: TestClient) -> None:
    response = client.post("/todos", json={"title": ""})

    assert response.status_code == 422


def test_get_todo(client: TestClient) -> None:
    todo = create(client)

    response = client.get(f"/todos/{todo['id']}")

    assert response.status_code == 200
    assert response.json() == todo


def test_get_unknown_todo(client: TestClient) -> None:
    response = client.get("/todos/42")

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo 42 not found"}


def test_get_todo_with_invalid_id(client: TestClient) -> None:
    response = client.get("/todos/abc")

    assert response.status_code == 422


def test_list_todos_with_filters(client: TestClient) -> None:
    home = create(client, tags=["home"])
    work = create(client, tags=["work", "urgent"])
    done = create(client, tags=["work"])
    client.patch(f"/todos/{done['id']}", json={"completed": True})

    def ids(url: str) -> list[int]:
        return [todo["id"] for todo in client.get(url).json()]

    assert ids("/todos?sort=created_at") == [home["id"], work["id"], done["id"]]
    assert ids("/todos?tag=work&sort=created_at") == [work["id"], done["id"]]
    assert ids("/todos?tag=work&tag=urgent") == [work["id"]]
    assert ids("/todos?completed=false&sort=created_at") == [home["id"], work["id"]]


def test_list_todos_with_invalid_sort(client: TestClient) -> None:
    response = client.get("/todos?sort=title")

    assert response.status_code == 422


def test_update_todo(client: TestClient) -> None:
    todo = create(client, due_date="2026-11-07")

    response = client.patch(
        f"/todos/{todo['id']}", json={"completed": True, "due_date": None}
    )

    assert response.status_code == 200
    assert response.json()["completed"] is True
    assert response.json()["due_date"] is None
    assert response.json()["title"] == todo["title"]


def test_update_todo_title_to_null(client: TestClient) -> None:
    todo = create(client)

    response = client.patch(f"/todos/{todo['id']}", json={"title": None})

    assert response.status_code == 422


def test_update_unknown_todo(client: TestClient) -> None:
    response = client.patch("/todos/42", json={"completed": True})

    assert response.status_code == 404


def test_delete_todo(client: TestClient) -> None:
    todo = create(client)

    response = client.delete(f"/todos/{todo['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/todos/{todo['id']}").status_code == 404


def test_delete_unknown_todo(client: TestClient) -> None:
    response = client.delete("/todos/42")

    assert response.status_code == 404


def test_list_tags(client: TestClient) -> None:
    create(client, tags=["work", "urgent"])
    create(client, tags=["Home", "work"])

    response = client.get("/tags")

    assert response.status_code == 200
    assert response.json() == ["home", "urgent", "work"]


# --- Lesson 8: CORS and database errors ------------------------------------


def test_cors_allows_the_frontend(client: TestClient) -> None:
    response = client.options(
        "/todos",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_database_error_gives_a_clean_500(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    def broken_repository() -> PostgresTodoRepository:
        raise psycopg.OperationalError("connection refused")

    app.dependency_overrides[get_todo_repository] = broken_repository

    response = client.get("/todos")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "connection refused" not in response.text  # no details for the client
    assert "Database error during GET /todos" in caplog.text  # but in the log
