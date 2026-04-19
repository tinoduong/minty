"""Pipeline tests — categorizer stage."""

from datetime import date
import pytest
from app.parsers.base import ParsedRow
from app.pipeline.categorizer import run


def _row(merchant: str, source_category: str = None) -> ParsedRow:
    return ParsedRow(
        date=date(2026, 1, 15),
        post_date=None,
        merchant_raw=merchant,
        amount=50.00,
        direction="debit",
        transaction_type="spending",
        source_category=source_category,
    )


def _cat_name(db, cat_id: int) -> str:
    row = db.execute("SELECT name FROM categories WHERE id=?", (cat_id,)).fetchone()
    return row["name"] if row else None


class TestCategorizer:
    def test_known_merchant_rule_match(self, db):
        results = run(db, [_row("SAFEWAY 0001")], use_llm=False)
        assert _cat_name(db, results[0].category_id) == "Groceries"

    def test_amazon_merchant_categorized(self, db):
        results = run(db, [_row("AMAZON MKTPL*TESTCODE")], use_llm=False)
        assert _cat_name(db, results[0].category_id) == "Shopping"

    def test_gas_station_categorized(self, db):
        results = run(db, [_row("EXXON A-PLUS #99")], use_llm=False)
        assert _cat_name(db, results[0].category_id) == "Auto"

    def test_restaurant_categorized_via_prefix(self, db):
        results = run(db, [_row("TST* SOME RESTAURANT")], use_llm=False)
        assert _cat_name(db, results[0].category_id) == "Dining"

    def test_unknown_merchant_goes_to_uncategorized(self, db):
        results = run(db, [_row("TOTALLY UNKNOWN VENDOR XYZ")], use_llm=False)
        assert _cat_name(db, results[0].category_id) == "Uncategorized"

    def test_chase_hint_used_as_fallback(self, db):
        # Merchant not in rules, but Chase says "Travel"
        results = run(db, [_row("GENERIC TRAVEL CO", source_category="Travel")], use_llm=False)
        assert _cat_name(db, results[0].category_id) == "Travel"

    def test_chase_hint_not_used_if_rule_matches(self, db):
        # Rule says Groceries, Chase hint says Shopping — rule wins
        results = run(db, [_row("WEGMANS RESTON 001", source_category="Shopping")], use_llm=False)
        assert _cat_name(db, results[0].category_id) == "Groceries"

    def test_no_null_categories(self, db):
        rows = [
            _row("SAFEWAY 001"),
            _row("UNKNOWN VENDOR ABC"),
            _row("TST* FAKE DINER"),
        ]
        results = run(db, rows, use_llm=False)
        assert all(r.category_id is not None for r in results)

    def test_via_llm_false_for_rule_match(self, db):
        results = run(db, [_row("NETFLIX")], use_llm=False)
        assert results[0].via_llm is False
