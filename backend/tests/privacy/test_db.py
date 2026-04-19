"""
Privacy tests — no full account numbers stored in DB after ingestion.
"""

import pytest
import re

from tests.fixtures import CHASE_CC_CSV, BOFA_CC_CSV, BANK_CHECK_CSV
from app.pipeline import run as run_pipeline

_FULL_ACCOUNT_RE = re.compile(r"\b\d{12,19}\b")


def _all_text_values(conn) -> list[str]:
    """Return every text column value from every table."""
    values = []
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    for (table,) in tables:
        cols = conn.execute(f"PRAGMA table_info({table})").fetchall()
        text_cols = [c[1] for c in cols if c[2].upper() in ("TEXT", "")]
        if not text_cols:
            continue
        rows = conn.execute(
            f"SELECT {', '.join(text_cols)} FROM {table}"
        ).fetchall()
        for row in rows:
            for val in row:
                if val is not None:
                    values.append(str(val))
    return values


class TestNoAccountNumbersInDb:
    def test_chase_cc_no_full_account_numbers(self, db):
        run_pipeline(
            conn=db,
            content=CHASE_CC_CSV.encode(),
            filename="test_chase.csv",
            file_type="chase_cc",
            account_id=1,
        )
        for val in _all_text_values(db):
            assert not _FULL_ACCOUNT_RE.search(val), (
                f"Full account number found in DB: {val!r}"
            )

    def test_bofa_cc_no_full_account_numbers(self, db):
        run_pipeline(
            conn=db,
            content=BOFA_CC_CSV.encode(),
            filename="test_bofa.csv",
            file_type="bofa_cc",
            account_id=2,
        )
        for val in _all_text_values(db):
            assert not _FULL_ACCOUNT_RE.search(val), (
                f"Full account number found in DB: {val!r}"
            )

    def test_bank_checking_no_full_account_numbers(self, db):
        run_pipeline(
            conn=db,
            content=BANK_CHECK_CSV.encode(),
            filename="test_check.csv",
            file_type="bank_checking",
            account_id=3,
        )
        for val in _all_text_values(db):
            assert not _FULL_ACCOUNT_RE.search(val), (
                f"Full account number found in DB: {val!r}"
            )

    def test_raw_text_not_stored(self, db):
        """processed_files.raw_text should be None — we don't store raw CSV."""
        run_pipeline(
            conn=db,
            content=CHASE_CC_CSV.encode(),
            filename="test_chase.csv",
            file_type="chase_cc",
            account_id=1,
        )
        rows = db.execute("SELECT raw_text FROM processed_files").fetchall()
        for row in rows:
            assert row[0] is None, "raw_text should not be populated"
