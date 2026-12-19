// All data the page shows. Only app.js changes it, render.js only reads it.
export const state = {
  // The todos as the API returned them for the current filter.
  todos: [],
  // All tags in use, for the tag filter.
  tags: [],
  // "loading", "ready" or "error": where loading the list is at.
  status: "loading",
  // Message for the user when loading the list failed.
  listError: "",
  // What to ask GET /todos for. An empty string means "no filter".
  filter: { completed: "", tag: "", overdue: false, sort: "-created_at" },
  // The id of the todo in the form, or null when the form creates a new one.
  editingId: null,
  // True while a create or update request is on its way.
  saving: false,
  // Message for the user when saving the form failed.
  formError: "",
};
