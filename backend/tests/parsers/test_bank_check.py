"""Parser tests — bank checking CSV."""

from datetime import date
import pytest
from tests.fixtures import BANK_CHECK_CSV
from app.parsers import bank_check


@pytest.fixture
def rows():
    return bank_check.parse(BANK_CHECK_CSV)


class TestBankCheckParser:
    def test_summary_block_skipped(self, rows):
        # No "Beginning balance", "Total credits", "Total debits" rows
        for row in rows:
            assert "beginning balance" not in row.merchant_raw.lower()
            assert "total credits" not in row.merchant_raw.lower()

    def test_row_count(self, rows):
        # 5 transaction rows (electric, internet, transfer out, cc payment, transfer in, check)
        assert len(rows) == 6

    def test_transfer_classified(self, rows):
        transfers = [r for r in rows if r.transaction_type == "transfer"]
        assert len(transfers) == 2  # to SAV and from SAV

    def test_cc_payment_classified(self, rows):
        cc_pays = [r for r in rows if r.transaction_type == "cc_payment"]
        assert len(cc_pays) == 1
        assert cc_pays[0].amount == 350.00

    def test_spending_rows(self, rows):
        spending = [r for r in rows if r.transaction_type == "spending"]
        assert len(spending) == 3  # electric, internet, check

    def test_transfer_out_is_debit(self, rows):
        transfer_out = [r for r in rows
                        if r.transaction_type == "transfer" and r.direction == "debit"]
        assert len(transfer_out) == 1
        assert transfer_out[0].amount == 500.00

    def test_transfer_in_is_credit(self, rows):
        transfer_in = [r for r in rows
                       if r.transaction_type == "transfer" and r.direction == "credit"]
        assert len(transfer_in) == 1
        assert transfer_in[0].amount == 1000.00

    def test_amounts_positive(self, rows):
        assert all(r.amount > 0 for r in rows)

    def test_date_parsed(self, rows):
        electric = next(r for r in rows if "FAKE ELECTRIC" in r.merchant_raw)
        assert electric.date == date(2026, 1, 5)
