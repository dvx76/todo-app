# Todo app

Needs [uv](https://docs.astral.sh/uv/) and PostgreSQL. Run everything from this
folder.

Create the database (once):

```bash
createdb todo
psql -d todo -f schema.sql
```

Start the backend:

```bash
export DATABASE_URL="postgresql://<user>:<password>@localhost:5432/todo"
uv run fastapi dev
```

Start the frontend, in a second terminal:

```bash
uv run python -m http.server 5173 -d frontend
```

Open <http://localhost:5173> (not `127.0.0.1`: CORS only allows `localhost`).
The API docs are on <http://127.0.0.1:8000/docs>.
