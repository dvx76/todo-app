from collections.abc import Iterator

import psycopg
from psycopg.rows import DictRow, dict_row

from backend.config import DATABASE_URL


def connect(url: str = DATABASE_URL) -> psycopg.Connection[DictRow]:
    # dict_row: every row is a dict, e.g. {"id": 1, "title": "..."}.
    # autocommit: every statement is committed immediately, unless we group
    # statements with conn.transaction().
    # timezone=UTC: created_at comes back in UTC, as the contract promises.
    # Connection[DictRow].connect(...) does the same as psycopg.connect(...),
    # but also tells the type checker that rows are dicts.
    return psycopg.Connection[DictRow].connect(
        url, row_factory=dict_row, autocommit=True, options="-c timezone=UTC"
    )


def get_connection() -> Iterator[psycopg.Connection[DictRow]]:
    # One connection per request. The code after yield runs once the request
    # is handled: leaving the with block closes the connection.
    with connect() as conn:
        yield conn
