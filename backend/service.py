import logging
from datetime import date

from backend.models import SortOrder, Todo, TodoCreate, TodoUpdate
from backend.repository import PostgresTodoRepository

logger = logging.getLogger(__name__)


class TodoNotFoundError(Exception):
    pass


def normalize_tags(tags: list[str]) -> list[str]:
    """Lowercase, strip whitespace, drop empty tags and duplicates."""
    cleaned = {tag.strip().lower() for tag in tags}
    cleaned.discard("")
    return sorted(cleaned)


class TodoService:
    """Business rules. Knows nothing about HTTP or about how todos are stored.

    We log ids and field names, never the content: titles and descriptions
    may contain personal data.
    """

    def __init__(self, repository: PostgresTodoRepository) -> None:
        self.repository = repository

    def list_todos(
        self,
        tags: list[str] | None,
        completed: bool | None,
        due_before: date | None,
        sort: SortOrder,
    ) -> list[Todo]:
        return self.repository.get_all(
            normalize_tags(tags or []), completed, due_before, sort
        )

    def get_todo(self, todo_id: int) -> Todo:
        todo = self.repository.get(todo_id)
        if todo is None:
            raise TodoNotFoundError(f"Todo {todo_id} not found")
        return todo

    def create_todo(self, data: TodoCreate) -> Todo:
        data = data.model_copy(update={"tags": normalize_tags(data.tags)})
        todo = self.repository.add(data)
        logger.info("Created todo %s", todo.id)
        return todo

    def update_todo(self, todo_id: int, data: TodoUpdate) -> Todo:
        todo = self.get_todo(todo_id)
        changes = data.model_dump(exclude_unset=True)
        if "tags" in changes:
            changes["tags"] = normalize_tags(changes["tags"])
        updated = self.repository.update(todo.model_copy(update=changes))
        if updated is None:
            raise TodoNotFoundError(f"Todo {todo_id} not found")
        logger.info("Updated todo %s (fields: %s)", todo_id, ", ".join(changes))
        return updated

    def delete_todo(self, todo_id: int) -> None:
        if not self.repository.delete(todo_id):
            raise TodoNotFoundError(f"Todo {todo_id} not found")
        logger.info("Deleted todo %s", todo_id)

    def list_tags(self) -> list[str]:
        return self.repository.get_tags()
