"""Small SQLite/PostgreSQL transaction adapters. SQL is parameterized."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row


class Connection:
    """Translate fixed repository SQL placeholders for the selected driver."""

    def __init__(self, raw: Any, postgres: bool) -> None:
        self._raw = raw
        self._postgres = postgres

    def execute(self, sql: str, params: tuple = ()) -> Any:
        return self._raw.execute(sql.replace("?", "%s") if self._postgres else sql, params)


class Database:
    def __init__(self, path: str, url: str = "") -> None:
        self._path = path
        self._url = url
        if not url:
            Path(path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def transaction(self, write: bool = False) -> Iterator[Connection]:
        if self._url:
            raw = psycopg.connect(self._url, row_factory=dict_row, connect_timeout=5)
        else:
            raw = sqlite3.connect(self._path, timeout=10)
            raw.row_factory = sqlite3.Row
        try:
            connection = Connection(raw, bool(self._url))
            if self._url:
                # Small, single-organization demo: serialize cross-case reservations.
                if write:
                    connection.execute("SELECT pg_advisory_xact_lock(?)", (841721,))
            else:
                connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield connection
            raw.commit()
        except Exception:
            raw.rollback()
            raise
        finally:
            raw.close()
