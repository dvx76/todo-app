// Talking to the backend. No DOM code in this file.
import { today } from "./dates.js";

// The page comes from http://localhost:5173, so the backend is another origin.
// The browser only lets us read its responses because the backend allows our
// origin with CORS (see CORS_ORIGINS in backend/config.py).
const API_URL = "http://127.0.0.1:8000";

export async function fetchTodos(filter) {
  const params = new URLSearchParams();
  if (filter.completed !== "") {
    params.set("completed", filter.completed);
  }
  if (filter.tag !== "") {
    params.set("tag", filter.tag);
  }
  if (filter.overdue) {
    params.set("due_before", today());
  }
  params.set("sort", filter.sort);
  return await requestJson("GET", `/todos?${params}`);
}

export async function fetchTags() {
  return await requestJson("GET", "/tags");
}

export async function createTodo(data) {
  return await requestJson("POST", "/todos", data);
}

export async function updateTodo(id, changes) {
  return await requestJson("PATCH", `/todos/${id}`, changes);
}

export async function deleteTodo(id) {
  await requestJson("DELETE", `/todos/${id}`);
}

// Send a request and return the JSON body of the response.
// Throws an Error with a readable message when something goes wrong.
async function requestJson(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(API_URL + path, options);
  } catch {
    // fetch only throws when there is no response we may read: the backend is
    // not running, or CORS blocked it (the browser console tells which).
    throw new Error(
      `Cannot reach the API at ${API_URL}. Is it running, and does it allow this origin (CORS)?`,
    );
  }

  // fetch does not throw on 404, 422 or 500: we check the status ourselves.
  if (!response.ok) {
    throw new Error(await errorMessage(response));
  }
  if (response.status === 204) {
    return null; // 204 No Content: there is no body to read.
  }
  return await response.json();
}

// Errors from FastAPI look like {"detail": "Todo 4 not found"}, or, for a
// 422, like {"detail": [{"loc": ["body", "title"], "msg": "..."}, ...]}.
async function errorMessage(response) {
  let data;
  try {
    data = await response.json();
  } catch {
    // Not JSON, e.g. the plain text "Internal Server Error" of a 500.
    return `Something went wrong on the server (status ${response.status}).`;
  }

  if (Array.isArray(data.detail)) {
    const lines = data.detail.map(
      (error) => `${error.loc.slice(1).join(" ")}: ${error.msg}`,
    );
    return lines.join("\n");
  }
  return data.detail;
}
