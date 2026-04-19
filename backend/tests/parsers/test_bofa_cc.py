"""Parser tests — BofA CC CSV."""

from datetime import date
import pytest
from tests.fixtures import BOFA_CC_CSV
from app.parsers import bofa_cc


@pytest.fixture
def rows():
    return bofa_cc.parse(BOFA_CC_CSV)


class TestBofaCcParser:
    def test_row_count(self, rows):
        assert len(rows) == 4

    def test_payment_classified_correctly(self, rows):
        payments = [r for r in rows if r.transaction_type == "cc_payment"]
        assert len(payments) == 1
        assert payments[0].amount == 350.00
        assert payments[0].direction == "credit"

    def test_spending_rows_are_debit(self, rows):
        spending = [r for r in rows if r.transaction_type == "spending"]
        assert len(spending) == 3
        assert all(r.direction == "debit" for r in spending)

    def test_amounts_positive(self, rows):
        assert all(r.amount > 0 for r in rows)

    def test_reference_number_captured(self, rows):
        spending = [r for r in rows if r.transaction_type == "spending"]
        assert all(r.reference_number is not None for r in spending)
        assert spending[0].reference_number == "24445006003300480100001"

    def test_payee_phone_stripped(self, rows):
        diner = next(r for r in rows if "FAKE DINER" in r.merchant_raw)
        assert "800-555-0001" not in diner.merchant_raw
        assert "FAKE DINER" in diner.merchant_raw

    def test_payee_state_stripped(self, rows):
        diner = next(r for r in rows if "FAKE DINER" in r.merchant_raw)
        # Should not end with bare " VA"
        assert not diner.merchant_raw.strip().endswith(" VA")

    def test_date_parsed(self, rows):
        diner = next(r for r in rows if "FAKE DINER" in r.merchant_raw)
        assert diner.date == date(2026, 1, 10)

    def test_no_post_date(self, rows):
        assert all(r.post_date is None for r in rows)
