"""Pipeline tests — transaction dedup stage."""

from datetime import date
import pytest
from app.parsers.base import ParsedRow
from app.pipeline.dedup import run


def _row(**kwargs) -> ParsedRow:
    defaults = dict(
        date=date(2026, 1, 15),
        post_date=None,
        merchant_raw="FAKE MERCHANT",
        amount=50.00,
        direction="debit",
        transaction_type="spending",
        reference_number=None,
    )
    defaults.update(kwargs)
    return ParsedRow(**defaults)


def _insert(conn, row: ParsedRow, account_id: int = 1) -> None:
    conn.execute(
        """INSERT INTO transactions
           (date, merchant_raw, amount, direction, transaction_type, account_id, reference_number)
           VALUES (?,?,?,?,?,?,?)""",
        (str(row.date), row.merchant_raw, row.amount,
         row.direction, row.transaction_type, account_id, row.reference_number),
    )
    conn.commit()


class TestDedup:
    def test_new_rows_pass_through(self, db):
        rows = [_row(), _row(merchant_raw="ANOTHER STORE", amount=25.00)]
        new, dupes = run(db, rows, account_id=1)
        assert len(new) == 2
        assert len(dupes) == 0

    def test_exact_duplicate_detected(self, db):
        row = _row()
        _insert(db, row, account_id=1)
        new, dupes = run(db, [row], account_id=1)
        assert len(new) == 0
        assert len(dupes) == 1

    def test_same_merchant_different_amount_not_duplicate(self, db):
        row1 = _row(amount=50.00)
        _insert(db, row1, account_id=1)
        row2 = _row(amount=51.00)
        new, dupes = run(db, [row2], account_id=1)
        assert len(new) == 1
        assert len(dupes) == 0

    def test_same_row_different_account_not_duplicate(self, db):
        row = _row()
        _insert(db, row, account_id=1)
        new, dupes = run(db, [row], account_id=2)
        assert len(new) == 1
        assert len(dupes) == 0

    def test_merchant_case_insensitive(self, db):
        row_lower = _row(merchant_raw="fake merchant")
        _insert(db, _row(merchant_raw="FAKE MERCHANT"), account_id=1)
        new, dupes = run(db, [row_lower], account_id=1)
        assert len(dupes) == 1

    def test_reference_number_dedup(self, db):
        row = _row(reference_number="REF123456789012")
        _insert(db, row, account_id=2)
        new, dupes = run(db, [row], account_id=2)
        assert len(dupes) == 1

    def test_reference_number_different_ref_not_duplicate(self, db):
        row1 = _row(reference_number="REF111111111111")
        _insert(db, row1, account_id=2)
        row2 = _row(reference_number="REF222222222222")
        new, dupes = run(db, [row2], account_id=2)
        assert len(new) == 1

    def test_overlapping_date_ranges_deduplicated(self, db):
        """Rows from overlapping statement periods must not create duplicates."""
        rows = [
            _row(date=date(2026, 1, 10), amount=30.00),
            _row(date=date(2026, 1, 11), amount=40.00),
        ]
        for r in rows:
            _insert(db, r, account_id=1)
        # Same rows again (simulating overlapping statement upload)
        new, dupes = run(db, rows, account_id=1)
        assert len(dupes) == 2
        assert len(new) == 0
