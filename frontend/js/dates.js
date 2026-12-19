// Today in the user's own time zone, as YYYY-MM-DD like the API's due_date.
// (The Swedish date format happens to be exactly that.)
export function today() {
  return new Date().toLocaleDateString("sv-SE");
}
