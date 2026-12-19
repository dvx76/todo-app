// Wiring: what happens when the user does something.
// Every handler follows the same steps: change the state, then render().
import {
  createTodo,
  deleteTodo,
  fetchTags,
  fetchTodos,
  updateTodo,
} from "./api.js";
import { clearForm, fillForm, render } from "./render.js";
import { state } from "./state.js";

const todoForm = document.querySelector("#todo-form");
const cancelButton = document.querySelector("#cancel-button");
const filters = document.querySelector("#filters");
const todoList = document.querySelector("#todo-list");

async function loadTodos() {
  state.status = "loading";
  render();
  try {
    state.tags = await fetchTags();
    if (!state.tags.includes(state.filter.tag)) {
      // No filter, or the last todo with this tag is gone.
      state.filter.tag = "";
    }
    state.todos = await fetchTodos(state.filter);
    state.status = "ready";
  } catch (error) {
    console.error(error);
    state.listError = error.message;
    state.status = "error";
  }
  render();
}

// Read the form fields into the body for POST or PATCH /todos.
function readForm() {
  const fields = todoForm.elements;
  return {
    title: fields.title.value,
    // An empty field means "no description": null, not "".
    description: fields.description.value === "" ? null : fields.description.value,
    due_date: fields.due_date.value === "" ? null : fields.due_date.value,
    tags: fields.tags.value
      .split(",")
      .map((tag) => tag.trim())
      .filter((tag) => tag !== ""),
  };
}

function stopEditing() {
  state.editingId = null;
  state.formError = "";
  clearForm();
  render();
}

todoForm.addEventListener("submit", async (event) => {
  event.preventDefault(); // Without this line the browser reloads the page.
  state.saving = true;
  state.formError = "";
  render();
  try {
    if (state.editingId === null) {
      await createTodo(readForm());
    } else {
      await updateTodo(state.editingId, readForm());
    }
    stopEditing();
    await loadTodos();
  } catch (error) {
    console.error(error);
    state.formError = error.message;
  } finally {
    state.saving = false;
    render();
  }
});

cancelButton.addEventListener("click", stopEditing);

filters.addEventListener("change", () => {
  const fields = filters.elements;
  state.filter.completed = fields.completed.value;
  state.filter.tag = fields.tag.value;
  state.filter.overdue = fields.overdue.checked;
  state.filter.sort = fields.sort.value;
  if (state.filter.overdue) {
    // A completed todo is never overdue.
    state.filter.completed = "false";
  }
  loadTodos();
});

// One listener for the whole list: the event bubbles up from the button or
// checkbox that was clicked. data-action says what to do, the <li> which todo.
todoList.addEventListener("click", async (event) => {
  const action = event.target.dataset.action;
  if (action === undefined) {
    return;
  }
  const id = Number(event.target.closest("li").dataset.id);
  const todo = state.todos.find((todo) => todo.id === id);

  try {
    if (action === "toggle") {
      await updateTodo(id, { completed: !todo.completed });
    } else if (action === "delete") {
      if (!confirm(`Delete "${todo.title}"?`)) {
        return;
      }
      await deleteTodo(id);
      if (state.editingId === id) {
        stopEditing();
      }
    } else if (action === "edit") {
      state.editingId = id;
      state.formError = "";
      fillForm(todo);
      render();
      return;
    } else if (action === "filter-tag") {
      state.filter.tag = event.target.dataset.tag;
    }
  } catch (error) {
    // E.g. a 404 when the todo was deleted in another tab.
    console.error(error);
    alert(error.message);
  }
  await loadTodos();
});

loadTodos();
