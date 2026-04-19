"""Parser tests — Chase CC CSV."""

from datetime import date
import pytest
from tests.fixtures import CHASE_CC_CSV
from app.parsers import chase_cc


@pytest.fixture
def rows():
    return chase_cc.parse(CHASE_CC_CSV)


class TestChaseCcParser:
    def test_row_count(self, rows):
        assert len(rows) == 10

    def test_payment_excluded_as_cc_payment(self, rows):
        payments = [r for r in rows if r.transaction_type == "cc_payment"]
        assert len(payments) == 1
        assert payments[0].amount == 500.00
        assert payments[0].direction == "credit"

    def test_return_is_credit_income(self, rows):
        returns = [r for r in rows if r.merchant_raw == "RETURNED ITEM STORE"]
        assert len(returns) == 1
        assert returns[0].direction == "credit"
        assert returns[0].transaction_type == "income"

    def test_adjustment_is_credit_income(self, rows):
        adj = [r for r in rows if r.merchant_raw == "CASHBACK OFFER"]
        assert len(adj) == 1
        assert adj[0].direction == "credit"
        assert adj[0].transaction_type == "income"

    def test_spending_rows_are_debit(self, rows):
        spending = [r for r in rows if r.transaction_type == "spending"]
        assert all(r.direction == "debit" for r in spending)

    def test_amounts_always_positive(self, rows):
        assert all(r.amount > 0 for r in rows)

    def test_dates_parsed_correctly(self, rows):
        grocery = next(r for r in rows if r.merchant_raw == "FAKEWAY GROCERY 001")
        assert grocery.date == date(2026, 1, 15)
        assert grocery.post_date == date(2026, 1, 16)

    def test_source_category_captured(self, rows):
        grocery = next(r for r in rows if r.merchant_raw == "FAKEWAY GROCERY 001")
        assert grocery.source_category == "Groceries"

    def test_amazon_variants_parsed(self, rows):
        amazon = [r for r in rows if "AMAZON" in r.merchant_raw or "Amazon" in r.merchant_raw]
        assert len(amazon) == 2

    def test_no_account_numbers_in_merchant(self, rows):
        import re
        pattern = re.compile(r"\b\d{12,19}\b")
        for row in rows:
            assert not pattern.search(row.merchant_raw)
