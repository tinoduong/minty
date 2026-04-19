"""
Bank savings account CSV parser.

Same two-section format as checking. Savings accounts are dominated by
inter-account transfers and interest. Real spending (e.g. mortgage ACH)
is classified as spending and will be categorized downstream.
"""

import re
from typing import List

from app.parsers.base import ParsedRow
from app.parsers.bank_check import (
    parse as _check_parse,
    _classify,
    _extract_transaction_section,
    _TRANSFER_RE,
    _CC_PAYMENT_RE,
    _INCOME_RE,
)

# Additional patterns common in savings — mortgage servicers
_MORTGAGE_RE = re.compile(
    r"pennymac|loancare|mr\. cooper|nationstar|wells fargo home|"
    r"loan payment|mortgage payment|shellpoint",
    re.IGNORECASE,
)


def _classify_savings(description: str, direction: str) -> str:
    if _TRANSFER_RE.search(description):
        return "transfer"
    if direction == "debit" and _CC_PAYMENT_RE.search(description):
        return "cc_payment"
    if _INCOME_RE.search(description):
        return "income"
    # Mortgage and large ACH debits from savings = real spending
    if direction == "debit" and _MORTGAGE_RE.search(description):
        return "spending"
    return "spending" if direction == "debit" else "income"


def parse(content: str) -> List[ParsedRow]:
    """Reuse checking parser then reclassify with savings-aware rules."""
    rows = _check_parse(content)
    for row in rows:
        row.transaction_type = _classify_savings(row.merchant_raw, row.direction)
    return rows
