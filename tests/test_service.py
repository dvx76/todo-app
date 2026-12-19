"""Unit tests for the service layer (Testing module, lessons 3-4).

No HTTP and no database: the service gets the fake repository.
"""

from datetime import date

import pytest

from backend.models import TodoCreate, TodoUpdate
from backend.service import TodoNotFoundError, TodoService, normalize_tags


def test_normalize_tags_cleans_up() -> None:
    assert normalize_tags([" Work", "work", "HOME", "   "]) == ["home", "work"]


def test_normalize_tags_empty() -> None:
    assert normalize_tags([]) == []


def test_create_todo(service: TodoService) -> None:
    todo = service.create_todo(
        TodoCreate(title="Read a book", tags=["Books", " books "])
    )

    assert todo.title == "Read a book"
    assert todo.completed is False
    assert todo.tags == ["books"]
    assert service.get_todo(todo.id) == todo


def test_get_unknown_todo(service: TodoService) -> None:
    with pytest.raises(TodoNotFoundError):
        service.get_todo(42)


def test_list_todos_filters_on_normalized_tags(service: TodoService) -> None:
    work = service.create_todo(TodoCreate(title="Prepare lesson", tags=["work"]))
    service.create_todo(TodoCreate(title="Buy groceries", tags=["home"]))

    result = service.list_todos(["WORK"], None, None, "-created_at")

    assert result == [work]


def test_list_todos_sorts_on_due_date_without_date_last(service: TodoService) -> None:
    no_date = service.create_todo(TodoCreate(title="Someday"))
    later = service.create_todo(TodoCreate(title="Later", due_date=date(2026, 12, 1)))
    sooner = service.create_todo(
        TodoCreate(title="Sooner", due_date=date(2026, 11, 10))
    )

    assert service.list_todos(None, None, None, "due_date") == [sooner, later, no_date]
    assert service.list_todos(None, None, None, "-due_date") == [later, sooner, no_date]


# TodoUpdate.model_validate({...}) builds the update the way FastAPI does from
# the JSON body: only the keys we pass count as "set".


def test_update_only_changes_given_fields(service: TodoService) -> None:
    todo = service.create_todo(TodoCreate(title="Read", description="A book"))

    updated = service.update_todo(
        todo.id, TodoUpdate.model_validate({"completed": True})
    )

    assert updated.completed is True
    assert updated.title == "Read"
    assert updated.description == "A book"


def test_update_with_null_clears_the_value(service: TodoService) -> None:
    todo = service.create_todo(TodoCreate(title="Read", due_date=date(2026, 11, 10)))

    updated = service.update_todo(
        todo.id, TodoUpdate.model_validate({"due_date": None})
    )

    assert updated.due_date is None


def test_update_normalizes_tags(service: TodoService) -> None:
    todo = service.create_todo(TodoCreate(title="Read"))

    updated = service.update_todo(
        todo.id, TodoUpdate.model_validate({"tags": ["A", "a"]})
    )

    assert updated.tags == ["a"]


def test_update_unknown_todo(service: TodoService) -> None:
    with pytest.raises(TodoNotFoundError):
        service.update_todo(42, TodoUpdate.model_validate({"completed": True}))


def test_delete_todo(service: TodoService) -> None:
    todo = service.create_todo(TodoCreate(title="Read"))

    service.delete_todo(todo.id)

    with pytest.raises(TodoNotFoundError):
        service.get_todo(todo.id)


def test_delete_unknown_todo(service: TodoService) -> None:
    with pytest.raises(TodoNotFoundError):
        service.delete_todo(42)


def test_list_tags(service: TodoService) -> None:
    service.create_todo(TodoCreate(title="One", tags=["work", "urgent"]))
    service.create_todo(TodoCreate(title="Two", tags=["home", "work"]))

    assert service.list_tags() == ["home", "urgent", "work"]
