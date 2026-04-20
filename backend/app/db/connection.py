import sqlite3
from contextlib import contextmanager
from pathlib import Path
from app.config import settings

_DB_PATH = Path(settings.db_path)


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(_DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    conn = _connect()
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    from app.db.schema import SCHEMA_SQL
    from app.db.seed import run_seed
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_db() as conn:
        conn.executescript(SCHEMA_SQL)
        existing = {row[1] for row in conn.execute("PRAGMA table_info(accounts)")}
        if "file_format" not in existing:
            conn.execute("ALTER TABLE accounts ADD COLUMN file_format TEXT")
            conn.commit()
        conn.execute("""
            UPDATE accounts SET file_format = 'boa_bank'
            WHERE file_format IN ('bank_checking', 'bank_savings') OR
                  (file_format IS NULL AND type IN ('checking', 'savings'))
        """)
        conn.commit()
        run_seed(conn)
