"""
Insights pipeline stage.

Builds a sanitized spending summary from the DB and calls the LLM to
generate insight cards, which are stored in monthly_insights.
"""

import json
import sqlite3
from typing import Optional

from app.llm.client import generate_insights
from app.llm.sanitizer import sanitize_spending_summary
from app.core.logging import get_logger

log = get_logger(__name__)


def _build_spending_summary(conn: sqlite3.Connection, month: str) -> dict:
    """
    Aggregate spending for the given month (YYYY-MM) and the two prior months.
    Returns sanitized summary safe for LLM consumption.
    """
    def totals_for_month(m: str) -> dict:
        rows = conn.execute(
            """SELECT c.name as category, SUM(t.amount) as total, COUNT(*) as count
               FROM transactions t
               JOIN categories c ON c.id = t.category_id
               WHERE t.transaction_type = 'spending'
                 AND strftime('%Y-%m', t.date) = ?
               GROUP BY c.name""",
            (m,),
        ).fetchall()
        return {r["category"]: round(r["total"], 2) for r in rows}

    def counts_for_month(m: str) -> dict:
        rows = conn.execute(
            """SELECT c.name as category, COUNT(*) as count
               FROM transactions t
               JOIN categories c ON c.id = t.category_id
               WHERE t.transaction_type = 'spending'
                 AND strftime('%Y-%m', t.date) = ?
               GROUP BY c.name""",
            (m,),
        ).fetchall()
        return {r["category"]: r["count"] for r in rows}

    def top_merchants(m: str, limit: int = 10) -> list:
        rows = conn.execute(
            """SELECT merchant_raw, SUM(amount) as total, COUNT(*) as count
               FROM transactions
               WHERE transaction_type = 'spending'
                 AND strftime('%Y-%m', date) = ?
               GROUP BY upper(merchant_raw)
               ORDER BY total DESC
               LIMIT ?""",
            (m, limit),
        ).fetchall()
        return [{"merchant": r["merchant_raw"], "total": round(r["total"], 2)} for r in rows]

    year, mon = month.split("-")
    mon_int = int(mon)
    prior1 = f"{year}-{mon_int-1:02d}" if mon_int > 1 else f"{int(year)-1}-12"
    prior2_int = mon_int - 2 if mon_int > 2 else (mon_int + 10)
    prior2_year = year if mon_int > 2 else str(int(year) - 1)
    prior2 = f"{prior2_year}-{prior2_int:02d}"

    current = totals_for_month(month)
    prior = totals_for_month(prior1)
    prior2_totals = totals_for_month(prior2)

    # Three-month average per category
    all_cats = set(current) | set(prior) | set(prior2_totals)
    three_month_avg = {
        cat: round(
            (current.get(cat, 0) + prior.get(cat, 0) + prior2_totals.get(cat, 0)) / 3, 2
        )
        for cat in all_cats
    }

    raw_summary = {
        "month": month,
        "category_totals": current,
        "prior_month_totals": prior,
        "three_month_avg": three_month_avg,
        "transaction_counts": counts_for_month(month),
        "top_merchants": top_merchants(month),
    }

    return sanitize_spending_summary(raw_summary)


def run(conn: sqlite3.Connection, month: str) -> Optional[int]:
    """
    Generate and store insights for the given month (YYYY-MM).
    Returns the inserted monthly_insights id, or None on failure.
    """
    log.info("insights_start", month=month)

    summary = _build_spending_summary(conn, month)
    result = generate_insights(month, summary)

    if not result:
        log.warning("insights_failed", month=month)
        return None

    insight_json = json.dumps(result)
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO monthly_insights (month, insight_type, insight_json)
           VALUES (?, 'monthly_summary', ?)""",
        (month, insight_json),
    )
    conn.commit()

    log.info("insights_stored", month=month, insight_id=cur.lastrowid)
    return cur.lastrowid
