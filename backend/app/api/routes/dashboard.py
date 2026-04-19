from fastapi import APIRouter, Query
from typing import Literal, Optional

from app.db.connection import get_db

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

Period = Literal["weekly", "monthly", "quarterly", "yearly"]


def _spending_by_category(conn, date_filter: str, params: list) -> dict:
    rows = conn.execute(
        f"""SELECT c.name as category, c.id as category_id,
                   SUM(t.amount) as total, COUNT(*) as count
            FROM transactions t
            JOIN categories c ON c.id = t.category_id
            WHERE t.transaction_type = 'spending' AND {date_filter}
            GROUP BY c.id ORDER BY total DESC""",
        params,
    ).fetchall()
    return [dict(r) for r in rows]


def _spending_over_time(conn, period: Period, date_filter: str, params: list) -> list:
    if period == "weekly":
        bucket = "strftime('%Y-W%W', t.date)"
    elif period == "monthly":
        bucket = "strftime('%Y-%m', t.date)"
    elif period == "quarterly":
        bucket = "strftime('%Y-Q', t.date)"  # post-processed below
    else:
        bucket = "strftime('%Y', t.date)"

    rows = conn.execute(
        f"""SELECT {bucket} as period_bucket,
                   c.name as category, c.id as category_id,
                   SUM(t.amount) as total
            FROM transactions t
            JOIN categories c ON c.id = t.category_id
            WHERE t.transaction_type = 'spending' AND {date_filter}
            GROUP BY period_bucket, c.id
            ORDER BY period_bucket, total DESC""",
        params,
    ).fetchall()
    return [dict(r) for r in rows]


def _metric_cards(conn, date_filter: str, params: list, prior_filter: str, prior_params: list):
    total = conn.execute(
        f"SELECT COALESCE(SUM(t.amount),0) FROM transactions t WHERE t.transaction_type='spending' AND {date_filter}",
        params,
    ).fetchone()[0]

    prior_total = conn.execute(
        f"SELECT COALESCE(SUM(t.amount),0) FROM transactions t WHERE t.transaction_type='spending' AND {prior_filter}",
        prior_params,
    ).fetchone()[0]

    largest = conn.execute(
        f"""SELECT c.name, SUM(t.amount) as total
            FROM transactions t JOIN categories c ON c.id=t.category_id
            WHERE t.transaction_type='spending' AND {date_filter}
            GROUP BY c.id ORDER BY total DESC LIMIT 1""",
        params,
    ).fetchone()

    uncategorized = conn.execute(
        f"""SELECT COUNT(*) FROM transactions t
            JOIN categories c ON c.id=t.category_id
            WHERE t.transaction_type='spending' AND c.name='Uncategorized' AND {date_filter}""",
        params,
    ).fetchone()[0]

    pct_change = round((total - prior_total) / prior_total * 100, 1) if prior_total else None

    return {
        "total_spent": round(total, 2),
        "prior_total": round(prior_total, 2),
        "pct_change": pct_change,
        "largest_category": dict(largest) if largest else None,
        "uncategorized_count": uncategorized,
    }


@router.get("")
def dashboard(
    period: Period = Query(default="monthly"),
    month: Optional[str] = Query(default=None, description="YYYY-MM for monthly"),
    year: Optional[str] = Query(default=None, description="YYYY for yearly"),
):
    with get_db() as conn:
        if period == "monthly":
            m = month or conn.execute(
                "SELECT strftime('%Y-%m', MAX(date)) FROM transactions WHERE transaction_type='spending'"
            ).fetchone()[0] or "2026-01"
            date_filter = "strftime('%Y-%m', t.date) = ?"
            params = [m]
            y, mo = m.split("-")
            prior_mo = f"{y}-{int(mo)-1:02d}" if int(mo) > 1 else f"{int(y)-1}-12"
            prior_filter = "strftime('%Y-%m', t.date) = ?"
            prior_params = [prior_mo]

        elif period == "yearly":
            y = year or conn.execute(
                "SELECT strftime('%Y', MAX(date)) FROM transactions WHERE transaction_type='spending'"
            ).fetchone()[0] or "2026"
            date_filter = "strftime('%Y', t.date) = ?"
            params = [y]
            prior_filter = "strftime('%Y', t.date) = ?"
            prior_params = [str(int(y) - 1)]

        else:
            # weekly / quarterly — use all available data, no prior comparison
            date_filter = "1=1"
            params = []
            prior_filter = "1=0"
            prior_params = []

        categories = _spending_by_category(conn, date_filter, params)
        over_time = _spending_over_time(conn, period, "1=1", [])
        metrics = _metric_cards(conn, date_filter, params, prior_filter, prior_params)

    return {
        "metrics": metrics,
        "category_breakdown": categories,
        "spending_over_time": over_time,
    }
