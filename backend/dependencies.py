from typing import Annotated

import psycopg
from fastapi import Depends
from psycopg.rows import DictRow

from backend.database import get_connection
from backend.repository import PostgresTodoRepository
from backend.service import TodoService


def get_todo_repository(
    conn: Annotated[psycopg.Connection[DictRow], Depends(get_connection)],
) -> PostgresTodoRepository:
    return PostgresTodoRepository(conn)


def get_todo_service(
    repository: Annotated[PostgresTodoRepository, Depends(get_todo_repository)],
) -> TodoService:
    return TodoService(repository)


TodoServiceDep = Annotated[TodoService, Depends(get_todo_service)]
