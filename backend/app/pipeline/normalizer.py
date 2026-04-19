"""
Normalizer — second pipeline stage.

Takes raw ParsedRows and filters out rows that should never appear in
spending views:
  - cc_payment rows (excluded from all spending)
  - transfer rows (inter-account moves)
  - credit direction rows (refunds, income) for non-income transaction types

Spending rows are returned unchanged for the dedup stage.
"""

from typing import List, Tuple
from app.parsers.base import ParsedRow


_SPENDING_TYPES = {"spending", "unknown"}
_EXCLUDED_TYPES = {"cc_payment", "transfer"}


def run(rows: List[ParsedRow]) -> Tuple[List[ParsedRow], List[ParsedRow]]:
    """
    Returns (spending_rows, excluded_rows).

    spending_rows  — pass to dedup + categorizer
    excluded_rows  — stored with their transaction_type for audit/phase-2 use
    """
    spending: List[ParsedRow] = []
    excluded: List[ParsedRow] = []

    for row in rows:
        if row.transaction_type in _EXCLUDED_TYPES:
            excluded.append(row)
            continue
        # All credits (refunds, payments, income) excluded from spending views
        if row.direction == "credit":
            excluded.append(row)
            continue
        spending.append(row)

    return spending, excluded
