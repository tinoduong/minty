"""Parser tests — bank savings CSV."""

import pytest
from tests.fixtures import BANK_SAVINGS_CSV
from app.parsers import bank_savings


@pytest.fixture
def rows():
    return bank_savings.parse(BANK_SAVINGS_CSV)


class TestBankSavingsParser:
    def test_row_count(self, rows):
        # transfer in, transfer out, interest
        assert len(rows) == 3

    def test_all_transfers_classified(self, rows):
        transfers = [r for r in rows if r.transaction_type == "transfer"]
        assert len(transfers) == 2

    def test_interest_is_income(self, rows):
        interest = [r for r in rows if r.transaction_type == "income"]
        assert len(interest) == 1
        assert interest[0].amount == pytest.approx(0.42)
        assert interest[0].direction == "credit"

    def test_no_spending_rows(self, rows):
        spending = [r for r in rows if r.transaction_type == "spending"]
        assert len(spending) == 0

    def test_amounts_positive(self, rows):
        assert all(r.amount > 0 for r in rows)
