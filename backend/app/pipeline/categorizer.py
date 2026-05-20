"""
Categorizer — fourth pipeline stage.

Two-layer approach:
  1. Rule-based: merchant substring match against categories.rules_json
  2. Chase source_category hint: map to our taxonomy via CHASE_CATEGORY_MAP
  3. LLM fallback: for rows that remain unmatched after rules (rare)

manually_overridden transactions are never re-categorized.
"""

import json
import sqlite3
from dataclasses import dataclass
from typing import List, Optional, Tuple

from app.parsers.base import ParsedRow
from app.db.seed import CHASE_CATEGORY_MAP


@dataclass
class CategoryResult:
    row: ParsedRow
    category_id: Optional[int]
    subcategory_id: Optional[int]
    via_llm: bool = False


def _load_rules(conn: sqlite3.Connection) -> List[dict]:
    """Load all top-level categories with their rules and id."""
    rows = conn.execute(
        "SELECT id, name, rules_json FROM categories WHERE parent_id IS NULL"
    ).fetchall()
    return [
        {"id": r["id"], "name": r["name"], "rules": json.loads(r["rules_json"])}
        for r in rows
    ]


def _get_category_id(conn: sqlite3.Connection, name: str) -> Optional[int]:
    row = conn.execute(
        "SELECT id FROM categories WHERE name = ? AND parent_id IS NULL", (name,)
    ).fetchone()
    return row["id"] if row else None


def _match_rules(merchant: str, categories: List[dict]) -> Optional[int]:
    merchant_upper = merchant.upper()
    for cat in categories:
        for rule in cat["rules"]:
            if rule.upper() in merchant_upper:
                return cat["id"]
    return None


def _match_chase_hint(
    source_category: Optional[str], conn: sqlite3.Connection
) -> Optional[int]:
    if not source_category:
        return None
    our_name = CHASE_CATEGORY_MAP.get(source_category)
    if not our_name:
        return None
    return _get_category_id(conn, our_name)


def _uncategorized_id(conn: sqlite3.Connection) -> int:
    row = conn.execute(
        "SELECT id FROM categories WHERE name = 'Uncategorized' AND parent_id IS NULL"
    ).fetchone()
    return row["id"]


def run(
    conn: sqlite3.Connection,
    rows: List[ParsedRow],
    use_llm: bool = False,
) -> List[CategoryResult]:
    categories = _load_rules(conn)
    uncategorized = _uncategorized_id(conn)
    results: List[CategoryResult] = []
    llm_needed: List[Tuple[int, ParsedRow]] = []

    for i, row in enumerate(rows):
        # 1. Rule match
        cat_id = _match_rules(row.merchant_raw, categories)

        # 2. Chase hint fallback
        if cat_id is None:
            cat_id = _match_chase_hint(row.source_category, conn)

        if cat_id is not None:
            results.append(CategoryResult(row=row, category_id=cat_id, subcategory_id=None))
        else:
            llm_needed.append((i, row))
            results.append(CategoryResult(row=row, category_id=None, subcategory_id=None))

    if llm_needed and use_llm:
        _run_llm_batch(conn, llm_needed, results, categories, uncategorized)

    # Anything still unmatched → Uncategorized
    for result in results:
        if result.category_id is None:
            result.category_id = uncategorized

    return results


def _run_llm_batch(
    conn: sqlite3.Connection,
    llm_needed: List[Tuple[int, ParsedRow]],
    results: List[CategoryResult],
    categories: List[dict],
    uncategorized: int,
) -> None:
    from app.llm.client import categorize_batch
    from app.llm.sanitizer import sanitize_for_llm

    category_names = [c["name"] for c in categories if c["name"] != "Uncategorized"]
    sanitized = [sanitize_for_llm(row) for _, row in llm_needed]

    try:
        llm_results = categorize_batch(sanitized, category_names)
    except Exception:
        # LLM unavailable — leave as Uncategorized, don't crash pipeline
        return

    for (i, row), llm_cat_name in zip(llm_needed, llm_results):
        if llm_cat_name:
            cat_id = next(
                (c["id"] for c in categories if c["name"] == llm_cat_name), None
            )
            if cat_id:
                results[i].category_id = cat_id
                results[i].via_llm = True
