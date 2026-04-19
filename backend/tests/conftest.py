"""Shared pytest fixtures — in-memory DB, seeded and ready."""

import sqlite3
import pytest

from app.db.schema import SCHEMA_SQL
from app.db.seed import run_seed


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA_SQL)
    run_seed(conn)
    yield conn
    conn.close()
