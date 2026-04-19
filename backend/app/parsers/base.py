from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class ParsedRow:
    """Normalized row produced by every parser before the pipeline touches it."""
    date: date
    post_date: Optional[date]
    merchant_raw: str
    amount: float               # always positive
    direction: str              # 'debit' | 'credit'
    transaction_type: str       # 'spending' | 'cc_payment' | 'transfer' | 'income' | 'unknown'
    source_category: Optional[str] = None   # Chase hint only
    reference_number: Optional[str] = None  # BofA only
    notes: Optional[str] = None


def parse_amount(raw: str) -> float:
    """Strip currency symbols, commas, and whitespace; return positive float."""
    cleaned = raw.strip().replace(",", "").replace("$", "").replace(" ", "")
    return abs(float(cleaned))


def parse_date(raw: str) -> date:
    """Parse MM/DD/YYYY dates from CC and bank CSVs."""
    from datetime import datetime
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognised date format: {raw!r}")
