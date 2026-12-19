// Showing the state on the page. No fetch in this file.
import { today } from "./dates.js";
import { state } from "./state.js";

const todoForm = document.querySelector("#todo-form");
const formTitle = document.querySelector("#form-title");
const formError = document.querySelector("#form-error");
const submitButton = document.querySelector("#submit-button");
const cancelButton = document.querySelector("#cancel-button");
const filters = document.querySelector("#filters");
const listMessage = document.querySelector("#list-message");
const todoList = document.querySelector("#todo-list");

// Rebuild everything that depends on the state. Call it after every change.
export function render() {
  renderForm();
  renderFilters();
  renderList();
}

function renderForm() {
  const editing = state.editingId !== null;
  formTitle.textContent = editing ? `Edit todo #${state.editingId}` : "New todo";
  submitButton.textContent = editing ? "Save" : "Add";
  submitButton.disabled = state.saving;
  submitButton.setAttribute("aria-busy", state.saving);
  cancelButton.hidden = !editing;
  formError.textContent = state.formError;
  formError.hidden = state.formError === "";
}

function renderFilters() {
  const fields = filters.elements;

  fields.tag.textContent = "";
  fields.tag.appendChild(createOption("All tags", ""));
  for (const tag of state.tags) {
    fields.tag.appendChild(createOption(tag, tag));
  }

  fields.completed.value = state.filter.completed;
  fields.completed.disabled = state.filter.overdue; // Overdue means open.
  fields.tag.value = state.filter.tag;
  fields.overdue.checked = state.filter.overdue;
  fields.sort.value = state.filter.sort;
}

function createOption(text, value) {
  const option = document.createElement("option");
  option.textContent = text;
  option.value = value;
  return option;
}

function renderList() {
  todoList.textContent = "";
  listMessage.removeAttribute("aria-busy");
  listMessage.classList.remove("error");

  if (state.status === "loading") {
    listMessage.textContent = "Loading todos...";
    listMessage.setAttribute("aria-busy", "true");
    return;
  }
  if (state.status === "error") {
    listMessage.textContent = state.listError;
    listMessage.classList.add("error");
    return;
  }

  // Derived from the state, so not stored in it.
  const open = state.todos.filter((todo) => !todo.completed).length;
  if (state.todos.length > 0) {
    listMessage.textContent = `${state.todos.length} todos, ${open} open.`;
  } else if (state.filter.completed !== "" || state.filter.tag !== "") {
    listMessage.textContent = "No todos match this filter.";
  } else {
    listMessage.textContent = "No todos yet. Add one above!";
  }

  for (const todo of state.todos) {
    todoList.appendChild(createTodoItem(todo));
  }
}

// One <li> per todo. Always textContent, never innerHTML: the text comes from
// users and must never be interpreted as HTML.
function createTodoItem(todo) {
  const item = document.createElement("li");
  item.dataset.id = todo.id; // So a click on a button knows which todo it is.
  if (todo.completed) {
    item.classList.add("completed");
  }

  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.checked = todo.completed;
  checkbox.dataset.action = "toggle";
  checkbox.setAttribute("aria-label", `Completed: ${todo.title}`);

  const content = document.createElement("div");
  content.className = "content";

  const title = document.createElement("strong");
  title.textContent = todo.title;
  content.appendChild(title);

  if (todo.description) {
    const description = document.createElement("p");
    description.textContent = todo.description;
    content.appendChild(description);
  }

  if (todo.due_date !== null) {
    const dueDate = document.createElement("p");
    dueDate.textContent = `Due ${todo.due_date}`;
    // YYYY-MM-DD strings sort like dates, so < works.
    if (!todo.completed && todo.due_date < today()) {
      dueDate.textContent += " (overdue)";
      dueDate.classList.add("error");
    }
    content.appendChild(dueDate);
  }

  if (todo.tags.length > 0) {
    const tags = document.createElement("div");
    for (const tag of todo.tags) {
      const tagButton = document.createElement("button");
      tagButton.type = "button";
      tagButton.className = "tag";
      tagButton.textContent = tag;
      tagButton.title = `Show only todos with tag ${tag}`;
      tagButton.dataset.action = "filter-tag";
      tagButton.dataset.tag = tag;
      tags.appendChild(tagButton);
    }
    content.appendChild(tags);
  }

  const details = document.createElement("small");
  const created = new Date(todo.created_at).toLocaleString();
  details.textContent = `#${todo.id}, created ${created}`;
  content.appendChild(details);

  const actions = document.createElement("div");
  actions.className = "actions";
  actions.appendChild(createButton("Edit", "edit", "secondary outline"));
  actions.appendChild(createButton("Delete", "delete", "contrast outline"));

  item.appendChild(checkbox);
  item.appendChild(content);
  item.appendChild(actions);
  return item;
}

function createButton(text, action, className) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = text;
  button.className = className;
  button.dataset.action = action;
  return button;
}

// Put a todo in the form fields, to edit it.
export function fillForm(todo) {
  const fields = todoForm.elements;
  fields.title.value = todo.title;
  fields.description.value = todo.description ?? "";
  fields.due_date.value = todo.due_date ?? "";
  fields.tags.value = todo.tags.join(", ");
  fields.title.focus();
}

export function clearForm() {
  todoForm.reset();
}
