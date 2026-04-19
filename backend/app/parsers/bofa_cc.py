"""
Bank of America credit card CSV parser.

Columns: Posted Date, Reference Number, Payee, Address, Amount

- Negative amounts → debit (charge)
- Positive amounts → credit (payment from checking or refund)
- Payee contains embedded phone numbers and state codes — stripped on output
"""

import csv
import io
import re
from typing import List

from app.parsers.base import ParsedRow, parse_date

# Match trailing phone-like patterns and state abbreviations BofA appends
_PAYEE_NOISE = re.compile(
    r"\s+\d[\d\-]{6,}\s+\w{2}\s*$"   # phone + state at end
    r"|\s{2,}"                          # collapse multiple spaces
    r"|\s+\w{2}\s*$",                  # bare state abbreviation at end
    re.IGNORECASE,
)

_PAYMENT_KEYWORDS = re.compile(
    r"online payment|payment from chk|payment from sav|payment received",
    re.IGNORECASE,
)


def _clean_payee(raw: str) -> str:
    cleaned = raw.strip().strip('"')
    # Remove phone numbers (sequences of digits, spaces, dashes at end)
    cleaned = re.sub(r"\s+\d[\d\s\-\.]{5,}\s+[A-Z]{2}\s*$", "", cleaned)
    # Remove trailing state codes
    cleaned = re.sub(r"\s+[A-Z]{2}\s*$", "", cleaned)
    # Collapse whitespace
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


def parse(content: str) -> List[ParsedRow]:
    reader = csv.DictReader(io.StringIO(content))
    rows: List[ParsedRow] = []

    for raw in reader:
        payee_raw = raw.get("Payee", "").strip().strip('"')
        amount_str = raw.get("Amount", "0").strip()
        amount_raw = float(amount_str.replace(",", ""))
        ref_num = raw.get("Reference Number", "").strip() or None

        direction = "credit" if amount_raw > 0 else "debit"
        merchant = _clean_payee(payee_raw)

        if direction == "credit" and _PAYMENT_KEYWORDS.search(payee_raw):
            rows.append(ParsedRow(
                date=parse_date(raw["Posted Date"]),
                post_date=None,
                merchant_raw=merchant,
                amount=abs(amount_raw),
                direction="credit",
                transaction_type="cc_payment",
                reference_number=ref_num,
            ))
            continue

        if direction == "credit":
            # Refund or other credit — captured, excluded from spending
            rows.append(ParsedRow(
                date=parse_date(raw["Posted Date"]),
                post_date=None,
                merchant_raw=merchant,
                amount=abs(amount_raw),
                direction="credit",
                transaction_type="income",
                reference_number=ref_num,
            ))
            continue

        rows.append(ParsedRow(
            date=parse_date(raw["Posted Date"]),
            post_date=None,
            merchant_raw=merchant,
            amount=abs(amount_raw),
            direction="debit",
            transaction_type="spending",
            reference_number=ref_num,
        ))

    return rows
