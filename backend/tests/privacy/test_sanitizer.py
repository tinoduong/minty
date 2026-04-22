"""
Privacy tests — LLM payload sanitization.

These tests are the highest-priority suite. CI blocks on any failure here.
All fixtures are synthetic — no real financial data.
"""

import pytest
from datetime import date
from app.parsers.base import ParsedRow
from app.llm.sanitizer import sanitize_for_llm, sanitize_spending_summary

ALLOWLIST = {"date", "merchant_raw", "amount", "source_category"}


def _make_row(**overrides) -> ParsedRow:
    defaults = dict(
        date=date(2026, 1, 15),
        post_date=date(2026, 1, 16),
        merchant_raw="FAKE MERCHANT",
        amount=42.00,
        direction="debit",
        transaction_type="spending",
        source_category="Shopping",
        reference_number="REF123456789",
        notes="some internal note",
    )
    defaults.update(overrides)
    return ParsedRow(**defaults)


class TestSanitizeForLlm:
    def test_only_allowlisted_fields_present(self):
        row = _make_row()
        result = sanitize_for_llm(row)
        assert set(result.keys()) == ALLOWLIST

    def test_no_reference_number(self):
        row = _make_row(reference_number="REF999888777666")
        result = sanitize_for_llm(row)
        assert "reference_number" not in result
        assert "REF999888777666" not in str(result)

    def test_no_post_date(self):
        row = _make_row(post_date=date(2026, 1, 16))
        result = sanitize_for_llm(row)
        assert "post_date" not in result

    def test_no_direction(self):
        row = _make_row(direction="debit")
        result = sanitize_for_llm(row)
        assert "direction" not in result

    def test_no_transaction_type(self):
        row = _make_row(transaction_type="spending")
        result = sanitize_for_llm(row)
        assert "transaction_type" not in result

    def test_no_notes(self):
        row = _make_row(notes="internal debug note")
        result = sanitize_for_llm(row)
        assert "notes" not in result
        assert "internal debug note" not in str(result)

    def test_date_is_string(self):
        row = _make_row(date=date(2026, 1, 15))
        result = sanitize_for_llm(row)
        assert result["date"] == "2026-01-15"

    def test_amount_is_float(self):
        row = _make_row(amount=99.99)
        result = sanitize_for_llm(row)
        assert result["amount"] == 99.99

    def test_source_category_none_allowed(self):
        row = _make_row(source_category=None)
        result = sanitize_for_llm(row)
        assert "source_category" in result
        assert result["source_category"] is None

    def test_new_hypothetical_field_excluded(self):
        """Any field added to ParsedRow must be excluded unless explicitly allowlisted."""
        row = _make_row()
        # Simulate a new field being added — manually inject it
        row.__dict__["account_last4"] = "1234"
        result = sanitize_for_llm(row)
        assert "account_last4" not in result
        assert "1234" not in str(result)


class TestSanitizeSpendingSummary:
    ALLOWED = {
        "month", "period_fraction", "category_totals", "prior_month_totals",
        "four_month_avg", "projected_category_totals", "transaction_counts", "top_merchants",
    }

    def test_only_allowed_keys(self):
        raw = {
            "month": "2026-01",
            "period_fraction": 1.0,
            "category_totals": {"Groceries": 500.0},
            "prior_month_totals": {},
            "four_month_avg": {},
            "projected_category_totals": {},
            "transaction_counts": {},
            "top_merchants": [],
            "account_id": 1,           # must be stripped
            "account_last4": "1234",   # must be stripped
            "internal_field": "secret",
        }
        result = sanitize_spending_summary(raw)
        assert set(result.keys()).issubset(self.ALLOWED)
        assert "account_id" not in result
        assert "account_last4" not in result
        assert "internal_field" not in result

    def test_no_account_numbers_in_values(self):
        raw = {
            "month": "2026-01",
            "period_fraction": 1.0,
            "category_totals": {"Groceries": 100.0},
            "prior_month_totals": {},
            "four_month_avg": {},
            "transaction_counts": {},
            "top_merchants": [{"merchant": "FAKE STORE", "total": 100.0}],
        }
        result = sanitize_spending_summary(raw)
        assert "1234567890123456" not in str(result)

    def test_three_month_avg_stripped(self):
        raw = {
            "month": "2026-01",
            "category_totals": {},
            "three_month_avg": {"Groceries": 400.0},
        }
        result = sanitize_spending_summary(raw)
        assert "three_month_avg" not in result
