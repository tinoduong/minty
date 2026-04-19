"""
Chase credit card CSV parser.

Columns: Transaction Date, Post Date, Description, Category, Type, Amount, Memo

Type values:
  Sale        → debit spending (amount is negative in file)
  Return      → credit, excluded from spending
  Payment     → cc_payment (positive in file, payment received)
  Adjustment  → credit (cashback/offer), excluded from spending
  Fee         → debit spending (annual card fee etc.)
"""

import csv
import io
from typing import List

from app.parsers.base import ParsedRow, parse_amount, parse_date


def parse(content: str) -> List[ParsedRow]:
    reader = csv.DictReader(io.StringIO(content))
    rows: List[ParsedRow] = []

    for raw in reader:
        tx_type = raw.get("Type", "").strip()
        amount_str = raw.get("Amount", "0").strip()
        amount_raw = float(amount_str.replace(",", ""))

        if tx_type == "Payment":
            rows.append(ParsedRow(
                date=parse_date(raw["Transaction Date"]),
                post_date=parse_date(raw["Post Date"]),
                merchant_raw=raw["Description"].strip(),
                amount=abs(amount_raw),
                direction="credit",
                transaction_type="cc_payment",
                source_category=None,
            ))
            continue

        # Adjustments and Returns are credits — captured but not spending
        if tx_type in ("Adjustment", "Return"):
            rows.append(ParsedRow(
                date=parse_date(raw["Transaction Date"]),
                post_date=parse_date(raw["Post Date"]),
                merchant_raw=raw["Description"].strip(),
                amount=abs(amount_raw),
                direction="credit",
                transaction_type="income",  # normalizer will exclude from spending views
                source_category=raw.get("Category", "").strip() or None,
            ))
            continue

        # Sale or Fee → debit spending
        rows.append(ParsedRow(
            date=parse_date(raw["Transaction Date"]),
            post_date=parse_date(raw["Post Date"]),
            merchant_raw=raw["Description"].strip(),
            amount=abs(amount_raw),
            direction="debit",
            transaction_type="spending",
            source_category=raw.get("Category", "").strip() or None,
            notes=raw.get("Memo", "").strip() or None,
        ))

    return rows
