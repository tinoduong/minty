"""Pipeline tests — idempotency."""

import pytest
from tests.fixtures import CHASE_CC_CSV, BOFA_CC_CSV, BANK_CHECK_CSV
from app.pipeline import run as run_pipeline


def _upload(db, content: bytes, filename: str, file_type: str, account_id: int):
    return run_pipeline(
        conn=db,
        content=content,
        filename=filename,
        file_type=file_type,
        account_id=account_id,
    )


class TestIdempotency:
    def test_same_file_twice_skipped(self, db):
        content = CHASE_CC_CSV.encode()
        r1 = _upload(db, content, "chase.csv", "chase_cc", 1)
        r2 = _upload(db, content, "chase.csv", "chase_cc", 1)
        assert r1.skipped is False
        assert r2.skipped is True
        assert r2.records_inserted == 0

    def test_same_content_different_filename_skipped(self, db):
        content = CHASE_CC_CSV.encode()
        r1 = _upload(db, content, "chase_jan.csv", "chase_cc", 1)
        r2 = _upload(db, content, "chase_jan_copy.csv", "chase_cc", 1)
        assert r2.skipped is True

    def test_no_duplicate_transactions_after_reupload(self, db):
        content = CHASE_CC_CSV.encode()
        _upload(db, content, "chase.csv", "chase_cc", 1)
        _upload(db, content, "chase.csv", "chase_cc", 1)
        count = db.execute(
            "SELECT COUNT(*) FROM transactions WHERE account_id=1"
        ).fetchone()[0]
        # Should be the same count as a single upload
        _upload_fresh_count = run_pipeline(
            conn=_fresh_db(),
            content=content,
            filename="chase.csv",
            file_type="chase_cc",
            account_id=1,
        ).records_inserted
        assert count == _upload_fresh_count + 3  # +3 for excluded rows (cc_payment + 2 income/returns)

    def test_reprocessing_produces_no_new_records(self, db):
        content = BOFA_CC_CSV.encode()
        r1 = _upload(db, content, "bofa.csv", "bofa_cc", 2)
        count_after_first = db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        _upload(db, content, "bofa.csv", "bofa_cc", 2)
        count_after_second = db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        assert count_after_first == count_after_second

    def test_pipeline_result_counts_consistent(self, db):
        content = BANK_CHECK_CSV.encode()
        r = _upload(db, content, "check.csv", "bank_checking", 3)
        assert r.records_parsed == r.records_inserted + r.records_excluded + r.records_duplicate


def _fresh_db():
    """Return a fresh in-memory DB for comparison counts."""
    import sqlite3
    from app.db.schema import SCHEMA_SQL
    from app.db.seed import run_seed
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA_SQL)
    run_seed(conn)
    return conn
