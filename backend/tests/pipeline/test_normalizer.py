"""Pipeline tests — normalizer stage."""

from datetime import date
import pytest
from app.parsers.base import ParsedRow
from app.pipeline.normalizer import run


def _row(**kwargs) -> ParsedRow:
    defaults = dict(
        date=date(2026, 1, 15),
        post_date=None,
        merchant_raw="FAKE MERCHANT",
        amount=50.00,
        direction="debit",
        transaction_type="spending",
    )
    defaults.update(kwargs)
    return ParsedRow(**defaults)


class TestNormalizer:
    def test_spending_rows_pass_through(self):
        rows = [_row(transaction_type="spending", direction="debit")]
        spending, excluded = run(rows)
        assert len(spending) == 1
        assert len(excluded) == 0

    def test_cc_payment_excluded(self):
        rows = [_row(transaction_type="cc_payment", direction="credit")]
        spending, excluded = run(rows)
        assert len(spending) == 0
        assert len(excluded) == 1
        assert excluded[0].transaction_type == "cc_payment"

    def test_transfer_excluded(self):
        rows = [_row(transaction_type="transfer", direction="debit")]
        spending, excluded = run(rows)
        assert len(spending) == 0
        assert len(excluded) == 1

    def test_credit_direction_excluded(self):
        rows = [_row(direction="credit", transaction_type="income")]
        spending, excluded = run(rows)
        assert len(spending) == 0
        assert len(excluded) == 1

    def test_mixed_rows(self):
        rows = [
            _row(transaction_type="spending",   direction="debit"),
            _row(transaction_type="cc_payment", direction="credit"),
            _row(transaction_type="transfer",   direction="debit"),
            _row(transaction_type="spending",   direction="debit"),
            _row(transaction_type="income",     direction="credit"),
        ]
        spending, excluded = run(rows)
        assert len(spending) == 2
        assert len(excluded) == 3

    def test_excluded_rows_preserve_transaction_type(self):
        rows = [
            _row(transaction_type="cc_payment", direction="credit"),
            _row(transaction_type="transfer",   direction="debit"),
        ]
        _, excluded = run(rows)
        types = {r.transaction_type for r in excluded}
        assert "cc_payment" in types
        assert "transfer" in types
