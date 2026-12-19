from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Title = Annotated[str, Field(min_length=1, max_length=200)]
Description = Annotated[str, Field(max_length=2000)]
Tag = Annotated[str, Field(min_length=1, max_length=30)]
SortOrder = Literal["created_at", "-created_at", "due_date", "-due_date"]


class TodoCreate(BaseModel):
    title: Annotated[Title, Field(examples=["Buy groceries"])]
    description: Annotated[
        Description | None, Field(examples=["Milk, bread, cheese"])
    ] = None
    due_date: Annotated[date | None, Field(examples=["2026-11-07"])] = None
    tags: Annotated[list[Tag], Field(examples=[["home"]])] = []


class Todo(TodoCreate):
    # Without this, the generated contract marks description, due_date and
    # tags as optional in responses (they have a default in TodoCreate).
    # Our responses always contain every field, as the agreed contract says.
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    id: int
    completed: bool
    created_at: datetime


class TodoUpdate(BaseModel):
    """All fields are optional. `title` and `completed` may not be `null`."""

    title: Annotated[Title, Field(default=None)]
    description: Description | None = None
    due_date: date | None = None
    completed: Annotated[bool, Field(default=None)]
    tags: Annotated[list[Tag], Field(default=None)]


class HTTPError(BaseModel):
    detail: str
