"""Lesson 8: logging, project structure and integration.

The complete reference implementation of the Todo API, organised like
FastAPI's "Bigger Applications" example:

    backend/
        main.py          the app: middleware, error handlers, routers
        config.py        settings from environment variables
        database.py      connections to PostgreSQL
        dependencies.py  which repository and service the routes get
        models.py        what the data looks like
        repository.py    SQL
        service.py       business rules
        routers/         the routes, one module per resource

New compared to lesson 7: logging, CORS, and database errors become a clean
500 response, with the details in the log.

Run (from the lesson folder):
    psql -d todo -f schema.sql   # once, for a new database
    DATABASE_URL="postgresql://<user>:<password>@localhost:5432/todo" \
        uv run fastapi dev

`uv run fastapi dev` finds the app through [tool.fastapi] in pyproject.toml.
"""

import logging

import psycopg
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import CORS_ORIGINS
from backend.routers import tags, todos
from backend.service import TodoNotFoundError

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Todo API",
    version="1.0.0",
    description="Shared contract between the Backend (4) and Frontend (5) modules.",
)

# Allow a frontend on another origin (protocol + host + port) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(todos.router)
app.include_router(tags.router)


@app.exception_handler(TodoNotFoundError)
def todo_not_found_handler(request: Request, exc: TodoNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)}
    )


@app.exception_handler(psycopg.Error)
def database_error_handler(request: Request, exc: psycopg.Error) -> JSONResponse:
    # The full error (with traceback) goes to the log, never to the client.
    # We are not inside an except block here, so logger.exception() would not
    # find the error: we pass it explicitly with exc_info.
    logger.error(
        "Database error during %s %s",
        request.method,
        request.url.path,
        exc_info=exc,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )
