"""
Insights pipeline stage.

Builds a sanitized spending summary from the DB and calls the LLM to
generate insight cards, which are stored in monthly_insights.
"""

import calendar
import json
import sqlite3
from datetime import date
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
            """SELECT t.merchant_raw, c.name as category, SUM(t.amount) as total, COUNT(*) as count
               FROM transactions t
               LEFT JOIN categories c ON c.id = t.category_id
               WHERE t.transaction_type = 'spending'
                 AND strftime('%Y-%m', t.date) = ?
               GROUP BY upper(t.merchant_raw)
               ORDER BY total DESC
               LIMIT ?""",
            (m, limit),
        ).fetchall()
        return [{"merchant": r["merchant_raw"], "category": r["category"], "total": round(r["total"], 2)} for r in rows]

    year, mon = month.split("-")
    mon_int = int(mon)

    def prior_month(base_year: int, base_mon: int, n: int) -> str:
        m = base_mon - n
        y = base_year
        while m < 1:
            m += 12
            y -= 1
        return f"{y}-{m:02d}"

    current = totals_for_month(month)
    prior_months = [prior_month(int(year), mon_int, i) for i in range(1, 5)]
    prior_totals = [totals_for_month(m) for m in prior_months]

    # Four prior month average per category (excludes current, matches dashboard)
    all_cats = set(current) | set().union(*[set(p) for p in prior_totals])
    four_month_avg = {
        cat: round(sum(p.get(cat, 0) for p in prior_totals) / 4, 2)
        for cat in all_cats
    }

    today = date.today()
    current_ym = f"{today.year}-{today.month:02d}"
    if month == current_ym:
        fraction = today.day / calendar.monthrange(today.year, today.month)[1]
    else:
        fraction = 1.0

    raw_summary = {
        "month": month,
        "period_fraction": round(fraction, 4),
        "category_totals": current,
        "prior_month_totals": prior_totals[0],
        "four_month_avg": four_month_avg,
        "transaction_counts": counts_for_month(month),
        "top_merchants": top_merchants(month),
    }

    if fraction < 0.99:
        raw_summary["projected_category_totals"] = {
            cat: round(total / fraction, 2)
            for cat, total in current.items()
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
