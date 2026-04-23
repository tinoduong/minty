"""
Bank checking account CSV parser.

Two-section format:
  Section 1 — summary block (Beginning balance, Total credits, Total debits, Ending balance)
  blank line
  Section 2 — transaction table: Date, Description, Amount, Running Bal.

Classification logic for transaction_type:
  - "Online Banking transfer to/from CHK/SAV/BRK" → transfer
  - CC payee patterns (CHASE CREDIT CRD, TARGET CARD SRVC, etc.) → cc_payment
  - "Interest Earned" → income
  - Everything else debit → spending
"""

import csv
import io
import logging
import re
from typing import List

from app.parsers.base import ParsedRow, parse_date

logger = logging.getLogger(__name__)

_TRANSFER_RE = re.compile(
    r"online banking (transfer|payment) (to|from) (chk|sav|brk|ira)",
    re.IGNORECASE,
)

_CC_PAYMENT_RE = re.compile(
    r"chase credit crd|target card srvc|barclaycard|capital one.*transfer|"
    r"online banking payment to crd|discover|amex|american express epay|"
    r"citi(bank)? credit|synchrony|wells fargo.*card|bank of america.*credit",
    re.IGNORECASE,
)

_INCOME_RE = re.compile(r"interest earned|direct deposit|payroll", re.IGNORECASE)

_BEGINNING_BALANCE_RE = re.compile(r"beginning balance", re.IGNORECASE)


def _classify(description: str, direction: str) -> str:
    if _TRANSFER_RE.search(description):
        return "transfer"
    if direction == "debit" and _CC_PAYMENT_RE.search(description):
        return "cc_payment"
    if _INCOME_RE.search(description):
        return "income"
    return "spending" if direction == "debit" else "income"


def _extract_transaction_section(content: str) -> str:
    """Skip the summary block and return only the transaction CSV portion."""
    lines = content.splitlines()
    # Find the blank line that separates summary from transactions
    for i, line in enumerate(lines):
        if line.strip() == "":
            # Next non-empty line should be the header
            remaining = "\n".join(lines[i + 1:])
            return remaining
    # No blank line found — treat entire content as transaction table
    return content


def parse(content: str) -> List[ParsedRow]:
    tx_content = _extract_transaction_section(content)
    reader = csv.DictReader(io.StringIO(tx_content))
    rows: List[ParsedRow] = []

    for raw in reader:
        description = raw.get("Description", "").strip().strip('"')
        amount_str = raw.get("Amount", "").strip().strip('"')

        if not amount_str or _BEGINNING_BALANCE_RE.search(description):
            continue

        try:
            amount_raw = float(amount_str.replace(",", ""))
        except ValueError:
            logger.warning("bank_check: skipping row with unparseable amount %r (description=%r)", amount_str, description)
            continue
        direction = "credit" if amount_raw > 0 else "debit"
        tx_type = _classify(description, direction)

        rows.append(ParsedRow(
            date=parse_date(raw["Date"].strip()),
            post_date=None,
            merchant_raw=description,
            amount=abs(amount_raw),
            direction=direction,
            transaction_type=tx_type,
        ))

    return rows
