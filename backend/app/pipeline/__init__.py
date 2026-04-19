"""
Pipeline orchestrator.

Stages:
  1. hash_check   — skip duplicate files
  2. parse        — source-specific CSV parser
  3. normalizer   — filter non-spending rows
  4. dedup        — skip duplicate transactions
  5. categorizer  — rules → Chase hint → LLM fallback
  6. db_write     — persist to SQLite
"""

import sqlite3
from dataclasses import dataclass
from typing import Optional

from app.pipeline import hash_check, normalizer, dedup, categorizer
from app.core.logging import get_logger

log = get_logger(__name__)

FILE_TYPE_PARSERS = {
    "chase_cc":       "app.parsers.chase_cc",
    "bofa_cc":        "app.parsers.bofa_cc",
    "bank_checking":  "app.parsers.bank_check",
    "bank_savings":   "app.parsers.bank_savings",
}


@dataclass
class PipelineResult:
    file_id: Optional[int]
    skipped: bool
    records_parsed: int
    records_excluded: int
    records_duplicate: int
    records_inserted: int
    llm_calls: int


def run(
    conn: sqlite3.Connection,
    content: bytes,
    filename: str,
    file_type: str,
    account_id: int,
    period_start: Optional[str] = None,
    period_end: Optional[str] = None,
) -> PipelineResult:
    # ── 1. Hash check ────────────────────────────────────────────────────────
    sha = hash_check.compute_sha256(content)
    hr = hash_check.check(conn, sha)
    if hr.is_duplicate:
        log.info("file_skipped", file_name=filename, sha256=sha[:12])
        return PipelineResult(
            file_id=hr.existing_file_id,
            skipped=True,
            records_parsed=0, records_excluded=0,
            records_duplicate=0, records_inserted=0, llm_calls=0,
        )

    # ── 2. Parse ─────────────────────────────────────────────────────────────
    import importlib
    parser_module = importlib.import_module(FILE_TYPE_PARSERS[file_type])
    text = content.decode("utf-8", errors="replace")
    parsed_rows = parser_module.parse(text)
    log.info("file_parsed", file_name=filename, records=len(parsed_rows))

    # ── 3. Normalize ─────────────────────────────────────────────────────────
    spending_rows, excluded_rows = normalizer.run(parsed_rows)
    log.info("normalizer_done", spending=len(spending_rows), excluded=len(excluded_rows))

    # ── 4. Dedup ─────────────────────────────────────────────────────────────
    new_rows, dupe_rows = dedup.run(conn, spending_rows, account_id)
    log.info("dedup_done", new=len(new_rows), duplicates=len(dupe_rows))

    # ── 5. Categorize ────────────────────────────────────────────────────────
    cat_results = categorizer.run(conn, [r for r in new_rows])
    llm_count = sum(1 for r in cat_results if r.via_llm)

    # ── 6. Write processed_file record ───────────────────────────────────────
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO processed_files
           (sha256, filename, account_id, file_type, period_start, period_end, record_count)
           VALUES (?,?,?,?,?,?,?)""",
        (sha, filename, account_id, file_type, period_start, period_end, len(new_rows)),
    )
    file_id = cur.lastrowid

    # ── 7. Write transactions ─────────────────────────────────────────────────
    for result in cat_results:
        row = result.row
        cur.execute(
            """INSERT INTO transactions
               (date, post_date, merchant_raw, amount, direction, transaction_type,
                account_id, category_id, subcategory_id, source_file_id,
                source_category, reference_number, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                str(row.date),
                str(row.post_date) if row.post_date else None,
                row.merchant_raw,
                row.amount,
                row.direction,
                row.transaction_type,
                account_id,
                result.category_id,
                result.subcategory_id,
                file_id,
                row.source_category,
                row.reference_number,
                row.notes,
            ),
        )

    # Write excluded rows (cc_payments, transfers) for audit
    for row in excluded_rows:
        cur.execute(
            """INSERT INTO transactions
               (date, post_date, merchant_raw, amount, direction, transaction_type,
                account_id, source_file_id, source_category, reference_number, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                str(row.date),
                str(row.post_date) if row.post_date else None,
                row.merchant_raw,
                row.amount,
                row.direction,
                row.transaction_type,
                account_id,
                file_id,
                row.source_category,
                row.reference_number,
                row.notes,
            ),
        )

    conn.commit()
    log.info(
        "pipeline_complete",
        file_name=filename,
        inserted=len(new_rows),
        llm_calls=llm_count,
    )

    return PipelineResult(
        file_id=file_id,
        skipped=False,
        records_parsed=len(parsed_rows),
        records_excluded=len(excluded_rows),
        records_duplicate=len(dupe_rows),
        records_inserted=len(new_rows),
        llm_calls=llm_count,
    )
