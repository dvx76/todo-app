"""Repository tests against a real (test) database (Testing module, lessons 5-6).

These check our SQL: filters, sorting, NULL handling and the mapping from
database rows to Todo models.
"""

from datetime import UTC, date, datetime, timedelta
from typing import LiteralString

import psycopg
from psycopg.rows import DictRow

from backend.models import Todo, TodoCreate
from backend.repository import PostgresTodoRepository


def titles(todos: list[Todo]) -> list[str]:
    return [todo.title for todo in todos]


def test_add_and_get(repository: PostgresTodoRepository) -> None:
    todo = repository.add(TodoCreate(title="Read", tags=["books"]))

    assert todo.id == 1
    assert todo.completed is False
    assert todo.tags == ["books"]
    assert todo.created_at.utcoffset() == timedelta(0)  # UTC, as the contract says
    assert repository.get(todo.id) == todo


def test_get_unknown(repository: PostgresTodoRepository) -> None:
    assert repository.get(42) is None


def test_get_all_filters(repository: PostgresTodoRepository) -> None:
    home = repository.add(TodoCreate(title="Home", tags=["home"]))
    repository.add(
        TodoCreate(title="Work", tags=["urgent", "work"], due_date=date(2026, 11, 10))
    )
    repository.update(home.model_copy(update={"completed": True}))

    def get_all(
        tags: list[str] | None = None,
        completed: bool | None = None,
        due_before: date | None = None,
    ) -> list[str]:
        todos = repository.get_all(tags or [], completed, due_before, "created_at")
        return titles(todos)

    assert get_all() == ["Home", "Work"]
    assert get_all(tags=["work"]) == ["Work"]
    assert get_all(tags=["work", "home"]) == []
    assert get_all(completed=True) == ["Home"]
    assert get_all(due_before=date(2026, 11, 11)) == ["Work"]
    assert get_all(due_before=date(2026, 11, 10)) == []


def test_get_all_sorts(repository: PostgresTodoRepository) -> None:
    repository.add(TodoCreate(title="Someday"))
    repository.add(TodoCreate(title="Later", due_date=date(2026, 12, 1)))
    repository.add(TodoCreate(title="Sooner", due_date=date(2026, 11, 10)))

    by_due_date = repository.get_all([], None, None, "due_date")
    by_due_date_desc = repository.get_all([], None, None, "-due_date")
    by_created_at = repository.get_all([], None, None, "created_at")

    # Todos without a due date always come last.
    assert titles(by_due_date) == ["Sooner", "Later", "Someday"]
    assert titles(by_due_date_desc) == ["Later", "Sooner", "Someday"]
    assert titles(by_created_at) == ["Someday", "Later", "Sooner"]


def test_tag_with_quotes_is_just_a_value(repository: PostgresTodoRepository) -> None:
    repository.add(TodoCreate(title="Read"))

    result = repository.get_all(["x'); DROP TABLE todo; --"], None, None, "created_at")

    assert result == []
    assert len(repository.get_all([], None, None, "created_at")) == 1


def test_update(repository: PostgresTodoRepository) -> None:
    todo = repository.add(TodoCreate(title="Read", due_date=date(2026, 11, 10)))
    changed = todo.model_copy(
        update={"title": "Read more", "due_date": None, "tags": ["books"]}
    )

    updated = repository.update(changed)

    assert updated == changed
    assert repository.get(todo.id) == changed


def test_update_unknown(repository: PostgresTodoRepository) -> None:
    todo = Todo(id=42, title="Ghost", completed=False, created_at=datetime.now(UTC))

    assert repository.update(todo) is None


def test_delete(repository: PostgresTodoRepository) -> None:
    todo = repository.add(TodoCreate(title="Read"))

    assert repository.delete(todo.id) is True
    assert repository.delete(todo.id) is False
    assert repository.get(todo.id) is None


def test_get_tags(repository: PostgresTodoRepository) -> None:
    repository.add(TodoCreate(title="One", tags=["urgent", "work"]))
    repository.add(TodoCreate(title="Two", tags=["home", "work"]))

    assert repository.get_tags() == ["home", "urgent", "work"]


# --- Tags in their own tables (lesson 7) -----------------------------------


def count(conn: psycopg.Connection[DictRow], query: LiteralString) -> int:
    row = conn.execute(query).fetchone()
    assert row is not None
    return row["count"]


def test_tags_are_shared_between_todos(
    repository: PostgresTodoRepository, conn: psycopg.Connection[DictRow]
) -> None:
    repository.add(TodoCreate(title="One", tags=["home", "work"]))
    repository.add(TodoCreate(title="Two", tags=["work"]))

    assert count(conn, "SELECT count(*) FROM tag") == 2
    assert count(conn, "SELECT count(*) FROM todo_tag") == 3


def test_update_replaces_tags(repository: PostgresTodoRepository) -> None:
    todo = repository.add(TodoCreate(title="Read", tags=["home", "work"]))

    repository.update(todo.model_copy(update={"tags": ["books"]}))

    updated = repository.get(todo.id)
    assert updated is not None
    assert updated.tags == ["books"]


def test_delete_removes_links_but_keeps_tags(
    repository: PostgresTodoRepository, conn: psycopg.Connection[DictRow]
) -> None:
    todo = repository.add(TodoCreate(title="Read", tags=["books"]))
    repository.add(TodoCreate(title="Write", tags=["work"]))

    repository.delete(todo.id)

    assert count(conn, "SELECT count(*) FROM todo_tag") == 1  # ON DELETE CASCADE
    assert count(conn, "SELECT count(*) FROM tag") == 2  # "books" still exists ...
    assert repository.get_tags() == ["work"]  # ... but is no longer in use
