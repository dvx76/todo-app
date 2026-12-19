import logging
from datetime import date
from typing import LiteralString

import psycopg
from psycopg.rows import DictRow

from backend.models import SortOrder, Todo, TodoCreate

logger = logging.getLogger(__name__)

# ORDER BY cannot use a %s placeholder, so we only ever pick one of these
# fixed fragments. The user's input never ends up in the SQL itself.
ORDER_BY: dict[str, LiteralString] = {
    "created_at": "todo.created_at",
    "-created_at": "todo.created_at DESC",
    "due_date": "todo.due_date NULLS LAST",
    "-due_date": "todo.due_date DESC NULLS LAST",
}

# One row per todo: array_agg collects the names of all its tags in one list.
# A todo without tags gives [NULL]; array_remove turns that into [].
SELECT_TODOS: LiteralString = """
    SELECT
        todo.id, todo.title, todo.description, todo.due_date,
        todo.completed, todo.created_at,
        array_remove(array_agg(tag.name ORDER BY tag.name), NULL) AS tags
    FROM todo
    LEFT JOIN todo_tag ON todo_tag.todo_id = todo.id
    LEFT JOIN tag ON tag.id = todo_tag.tag_id
"""


class PostgresTodoRepository:
    """Stores todos in PostgreSQL, with the tags in their own tables."""

    def __init__(self, conn: psycopg.Connection[DictRow]) -> None:
        self.conn = conn

    def get_all(
        self,
        tags: list[str],
        completed: bool | None,
        due_before: date | None,
        sort: SortOrder,
    ) -> list[Todo]:
        # LiteralString: only text written literally in the code. psycopg
        # requires this, so the type checker refuses SQL built from user input.
        conditions: list[LiteralString] = ["TRUE"]
        params = []
        if completed is not None:
            conditions.append("todo.completed = %s")
            params.append(completed)
        if due_before is not None:
            conditions.append("todo.due_date < %s")
            params.append(due_before)

        # The tag filter works on the grouped tags, so it goes in HAVING.
        having: LiteralString = "TRUE"
        if tags:
            having = "array_agg(tag.name) @> %s"
            params.append(tags)

        query = f"""
            {SELECT_TODOS}
            WHERE {" AND ".join(conditions)}
            GROUP BY todo.id
            HAVING {having}
            ORDER BY {ORDER_BY[sort]}, todo.id
        """
        logger.debug("Listing todos: %s %s", query, params)
        rows = self.conn.execute(query, params).fetchall()
        return [Todo(**row) for row in rows]

    def get(self, todo_id: int) -> Todo | None:
        query = f"{SELECT_TODOS} WHERE todo.id = %s GROUP BY todo.id"
        row = self.conn.execute(query, [todo_id]).fetchone()
        if row is None:
            return None
        return Todo(**row)

    def add(self, data: TodoCreate) -> Todo:
        # The todo and its tags are saved together, or not at all.
        with self.conn.transaction():
            row = self.conn.execute(
                """
                INSERT INTO todo (title, description, due_date)
                VALUES (%s, %s, %s)
                RETURNING id, title, description, due_date, completed, created_at
                """,
                [data.title, data.description, data.due_date],
            ).fetchone()
            assert row is not None  # INSERT ... RETURNING always returns a row
            self.set_tags(row["id"], data.tags)
        return Todo(**row, tags=data.tags)

    def update(self, todo: Todo) -> Todo | None:
        with self.conn.transaction():
            row = self.conn.execute(
                """
                UPDATE todo
                SET title = %s, description = %s, due_date = %s, completed = %s
                WHERE id = %s
                RETURNING id, title, description, due_date, completed, created_at
                """,
                [todo.title, todo.description, todo.due_date, todo.completed, todo.id],
            ).fetchone()
            if row is None:
                return None
            self.set_tags(todo.id, todo.tags)
        return Todo(**row, tags=todo.tags)

    def delete(self, todo_id: int) -> bool:
        # ON DELETE CASCADE also removes the rows in todo_tag.
        cursor = self.conn.execute("DELETE FROM todo WHERE id = %s", [todo_id])
        return cursor.rowcount == 1

    def get_tags(self) -> list[str]:
        # Only tags that are still linked to a todo.
        rows = self.conn.execute(
            """
            SELECT DISTINCT tag.name
            FROM tag
            JOIN todo_tag ON todo_tag.tag_id = tag.id
            ORDER BY tag.name
            """
        ).fetchall()
        return [row["name"] for row in rows]

    def set_tags(self, todo_id: int, tags: list[str]) -> None:
        """Replace all tags of a todo. Call this inside a transaction."""
        self.conn.execute("DELETE FROM todo_tag WHERE todo_id = %s", [todo_id])
        for tag in tags:
            self.conn.execute(
                "INSERT INTO tag (name) VALUES (%s) ON CONFLICT (name) DO NOTHING",
                [tag],
            )
            self.conn.execute(
                """
                INSERT INTO todo_tag (todo_id, tag_id)
                SELECT %s, id FROM tag WHERE name = %s
                """,
                [todo_id, tag],
            )
