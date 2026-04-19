"""
Transaction-level dedup — third pipeline stage.

Primary key: (date, amount, merchant_raw UPPER, account_id)
BofA fallback: reference_number + account_id when present.

Rows already in the DB are returned as duplicates and skipped.
"""

import sqlite3
from typing import List, Tuple
from app.parsers.base import ParsedRow


def run(
    conn: sqlite3.Connection,
    rows: List[ParsedRow],
    account_id: int,
) -> Tuple[List[ParsedRow], List[ParsedRow]]:
    """
    Returns (new_rows, duplicate_rows).
    """
    new: List[ParsedRow] = []
    dupes: List[ParsedRow] = []

    for row in rows:
        if row.reference_number:
            exists = conn.execute(
                "SELECT 1 FROM transactions WHERE reference_number = ? AND account_id = ?",
                (row.reference_number, account_id),
            ).fetchone()
        else:
            exists = conn.execute(
                """SELECT 1 FROM transactions
                   WHERE date = ? AND amount = ? AND upper(merchant_raw) = ? AND account_id = ?""",
                (str(row.date), row.amount, row.merchant_raw.upper(), account_id),
            ).fetchone()

        if exists:
            dupes.append(row)
        else:
            new.append(row)

    return new, dupes
