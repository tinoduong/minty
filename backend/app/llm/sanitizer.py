"""
LLM payload sanitizer — privacy gate before any data leaves the app.

Uses an explicit allowlist. Any field not on the list is excluded by default,
including any new fields added to ParsedRow in the future.
"""

from typing import Any, Dict
from app.parsers.base import ParsedRow

# Explicit allowlist — only these fields may be sent to the LLM
_ALLOWED_FIELDS = {"date", "merchant_raw", "amount", "source_category"}


def sanitize_for_llm(row: ParsedRow) -> Dict[str, Any]:
    """
    Return a dict containing only allowlisted fields from a ParsedRow.
    account_id, reference_number, notes, post_date, direction, and any
    future fields are excluded by default.
    """
    return {
        "date": str(row.date),
        "merchant_raw": row.merchant_raw,
        "amount": row.amount,
        "source_category": row.source_category,
    }


def sanitize_spending_summary(summary: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize aggregated spending data before sending for insight generation.
    Only category-level aggregates are allowed — no transaction IDs, account IDs,
    or any per-transaction detail.
    """
    allowed_keys = {
        "month", "period_fraction", "category_totals", "prior_month_totals",
        "four_month_avg", "projected_category_totals", "transaction_counts", "top_merchants"
    }
    return {k: v for k, v in summary.items() if k in allowed_keys}
