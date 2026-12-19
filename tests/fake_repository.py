from datetime import UTC, date, datetime

from backend.models import SortOrder, Todo, TodoCreate
from backend.repository import PostgresTodoRepository


class FakeTodoRepository(PostgresTodoRepository):
    """In-memory stand-in for PostgresTodoRepository (the repository of lesson 5).

    It inherits from PostgresTodoRepository so it can be used everywhere the
    real one is expected, but it overrides every method and never touches a
    database.
    """

    def __init__(self) -> None:
        self.todos: dict[int, Todo] = {}
        self.next_id = 1

    def get_all(
        self,
        tags: list[str],
        completed: bool | None,
        due_before: date | None,
        sort: SortOrder,
    ) -> list[Todo]:
        result = []
        for todo in self.todos.values():
            if self.matches_filters(todo, tags, completed, due_before):
                result.append(todo)
        return self.sort_todos(result, sort)

    def get(self, todo_id: int) -> Todo | None:
        return self.todos.get(todo_id)

    def add(self, data: TodoCreate) -> Todo:
        todo = Todo(
            id=self.next_id,
            completed=False,
            created_at=datetime.now(UTC),
            **data.model_dump(),
        )
        self.todos[todo.id] = todo
        self.next_id += 1
        return todo

    def update(self, todo: Todo) -> Todo | None:
        if todo.id not in self.todos:
            return None
        self.todos[todo.id] = todo
        return todo

    def delete(self, todo_id: int) -> bool:
        if todo_id not in self.todos:
            return False
        del self.todos[todo_id]
        return True

    def get_tags(self) -> list[str]:
        tags: set[str] = set()
        for todo in self.todos.values():
            tags.update(todo.tags)
        return sorted(tags)

    def matches_filters(
        self,
        todo: Todo,
        tags: list[str],
        completed: bool | None,
        due_before: date | None,
    ) -> bool:
        for tag in tags:
            if tag not in todo.tags:
                return False
        if completed is not None and todo.completed != completed:
            return False
        if due_before is not None and (
            todo.due_date is None or todo.due_date >= due_before
        ):
            return False
        return True

    def sort_todos(self, todos: list[Todo], sort: SortOrder) -> list[Todo]:
        if sort == "created_at":
            return sorted(todos, key=lambda todo: todo.created_at)
        if sort == "-created_at":
            return sorted(todos, key=lambda todo: todo.created_at, reverse=True)
        if sort == "due_date":
            return sorted(todos, key=lambda todo: todo.due_date or date.max)
        return sorted(todos, key=lambda todo: todo.due_date or date.min, reverse=True)
