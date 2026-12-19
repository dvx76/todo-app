from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Query, status

from backend.dependencies import TodoServiceDep
from backend.models import HTTPError, SortOrder, Todo, TodoCreate, TodoUpdate

router = APIRouter(prefix="/todos", tags=["todos"])

# FastAPI does not know which errors an endpoint can return, so we document
# the 404 ourselves.
NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": HTTPError, "description": "No todo exists with this id."}
}


@router.get("", summary="List todos, with optional filters")
def list_todos(
    service: TodoServiceDep,
    tag: Annotated[
        list[str] | None,
        Query(
            description="Only todos that have this tag. May be repeated; "
            "a todo must then have **all** given tags."
        ),
    ] = None,
    completed: Annotated[
        bool | None,
        Query(description="Only completed (`true`) or open (`false`) todos."),
    ] = None,
    due_before: Annotated[
        date | None,
        Query(description="Only todos with a `due_date` strictly before this date."),
    ] = None,
    sort: Annotated[
        SortOrder,
        Query(
            description="Sort order. A leading `-` means descending. "
            "When sorting on `due_date`, todos without a due date always come last."
        ),
    ] = "-created_at",
) -> list[Todo]:
    """
    Returns all todos that match **all** given filters.
    Without filters: all todos.
    """
    return service.list_todos(tag, completed, due_before, sort)


@router.get("/{todo_id}", summary="Get a single todo", responses=NOT_FOUND)
def get_todo(todo_id: int, service: TodoServiceDep) -> Todo:
    return service.get_todo(todo_id)


@router.post(
    "",
    summary="Create a todo",
    status_code=status.HTTP_201_CREATED,
)
def create_todo(data: TodoCreate, service: TodoServiceDep) -> Todo:
    return service.create_todo(data)


@router.patch(
    "/{todo_id}",
    summary="Partially update a todo",
    responses=NOT_FOUND,
)
def update_todo(todo_id: int, data: TodoUpdate, service: TodoServiceDep) -> Todo:
    """
    Only the fields that are sent are changed.
    Mark as done: `{"completed": true}`.
    Remove the due date: `{"due_date": null}`.
    `tags` replaces the whole list.
    """
    return service.update_todo(todo_id, data)


@router.delete(
    "/{todo_id}",
    summary="Delete a todo",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=NOT_FOUND,
)
def delete_todo(todo_id: int, service: TodoServiceDep) -> None:
    service.delete_todo(todo_id)
