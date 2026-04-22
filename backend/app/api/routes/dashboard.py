import calendar
from datetime import date, datetime, timedelta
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


def _rolling_avg_by_category(conn, period: Period, current_bucket: str, n: int = 4) -> list:
    """Average category spending over the N completed periods before current_bucket."""
    if period == "monthly":
        bucket_expr = "strftime('%Y-%m', t.date)"
        bucket_col  = "strftime('%Y-%m', date)"
    elif period == "weekly":
        bucket_expr = "strftime('%Y-%W', t.date)"
        bucket_col  = "strftime('%Y-%W', date)"
    elif period == "yearly":
        bucket_expr = "strftime('%Y', t.date)"
        bucket_col  = "strftime('%Y', date)"
    else:  # quarterly — bucket like "2026-Q1"
        bucket_expr = "(strftime('%Y', t.date) || '-Q' || ((CAST(strftime('%m', t.date) AS INTEGER) + 2) / 3))"
        bucket_col  = "(strftime('%Y', date) || '-Q' || ((CAST(strftime('%m', date) AS INTEGER) + 2) / 3))"

    buckets = conn.execute(
        f"""SELECT DISTINCT {bucket_col} as bucket
            FROM transactions
            WHERE transaction_type = 'spending'
            AND {bucket_col} < ?
            ORDER BY bucket DESC
            LIMIT ?""",
        [current_bucket, n],
    ).fetchall()

    if not buckets:
        return []

    bucket_list = [b[0] for b in buckets]
    ph = ",".join("?" * len(bucket_list))

    rows = conn.execute(
        f"""SELECT sub.name as category, sub.id as category_id,
                   ROUND(AVG(sub.period_total), 2) as avg_total,
                   COUNT(DISTINCT sub.bucket) as periods_used
            FROM (
                SELECT {bucket_expr} as bucket,
                       c.id, c.name,
                       SUM(t.amount) as period_total
                FROM transactions t
                JOIN categories c ON c.id = t.category_id
                WHERE t.transaction_type = 'spending'
                AND {bucket_expr} IN ({ph})
                GROUP BY bucket, c.id
            ) sub
            GROUP BY sub.id
            ORDER BY avg_total DESC""",
        bucket_list,
    ).fetchall()
    return [dict(r) for r in rows]


def _spending_over_time(conn, period: Period, date_filter: str, params: list) -> list:
    if period == "weekly":
        bucket = "strftime('%Y-W%W', t.date)"
    elif period == "monthly":
        bucket = "strftime('%Y-%m', t.date)"
    elif period == "quarterly":
        bucket = "(strftime('%Y', t.date) || '-Q' || ((CAST(strftime('%m', t.date) AS INTEGER) + 2) / 3))"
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


def _period_fraction(period: Period, **kwargs) -> float:
    today = date.today()
    if period == "monthly":
        m = kwargs.get("m", "")
        current_ym = f"{today.year}-{today.month:02d}"
        if m == current_ym:
            return today.day / calendar.monthrange(today.year, today.month)[1]
        return 1.0
    elif period == "weekly":
        cur_week = kwargs.get("cur_week", "")
        if cur_week == today.strftime("%Y-%W"):
            return (today.weekday() + 0.5) / 7  # mid-day offset; never 1.0 within current week
        return 1.0
    elif period == "yearly":
        y = kwargs.get("y", "")
        if y == str(today.year):
            day_of_year = today.timetuple().tm_yday
            days = 366 if calendar.isleap(today.year) else 365
            return day_of_year / days
        return 1.0
    elif period == "quarterly":
        cur_year = kwargs.get("cur_year", 0)
        cur_qi = kwargs.get("cur_qi", 0)
        if cur_year == today.year and cur_qi == (today.month - 1) // 3:
            q_start = date(today.year, cur_qi * 3 + 1, 1)
            last_m = cur_qi * 3 + 3
            q_end = date(today.year, last_m, calendar.monthrange(today.year, last_m)[1])
            return ((today - q_start).days + 1) / ((q_end - q_start).days + 1)
        return 1.0
    return 1.0


def _prev_week_str(week_str: str) -> str:
    year, wnum = int(week_str.split('-')[0]), int(week_str.split('-')[1])
    if wnum == 0:
        ref = date(year, 1, 1)
    else:
        ref = datetime.strptime(f"{year}-{wnum:02d}-1", "%Y-%W-%u").date()
    return (ref - timedelta(days=7)).strftime('%Y-%W')


@router.get("")
def dashboard(
    period: Period = Query(default="monthly"),
    month: Optional[str] = Query(default=None, description="YYYY-MM for monthly"),
    year: Optional[str] = Query(default=None, description="YYYY for yearly"),
    quarter: Optional[str] = Query(default=None, description="YYYY-Q# for quarterly"),
    week: Optional[str] = Query(default=None, description="YYYY-WW for weekly"),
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
            current_bucket = m

        elif period == "yearly":
            y = year or conn.execute(
                "SELECT strftime('%Y', MAX(date)) FROM transactions WHERE transaction_type='spending'"
            ).fetchone()[0] or "2026"
            date_filter = "strftime('%Y', t.date) = ?"
            params = [y]
            prior_filter = "strftime('%Y', t.date) = ?"
            prior_params = [str(int(y) - 1)]
            current_bucket = y

        elif period == "weekly":
            cur_week = week or conn.execute("SELECT strftime('%Y-%W', date('now'))").fetchone()[0]
            prev_week = _prev_week_str(cur_week)
            date_filter = "strftime('%Y-%W', t.date) = ?"
            params = [cur_week]
            prior_filter = "strftime('%Y-%W', t.date) = ?"
            prior_params = [prev_week]
            current_bucket = cur_week

        else:  # quarterly
            if quarter:
                cur_year, q_num = int(quarter.split("-Q")[0]), int(quarter.split("-Q")[1])
                cur_qi = q_num - 1  # 0-indexed
            else:
                cur_q = conn.execute(
                    "SELECT strftime('%Y', date('now')), ((CAST(strftime('%m', date('now')) AS INTEGER) - 1) / 3)"
                ).fetchone()
                cur_year, cur_qi = int(cur_q[0]), int(cur_q[1])
            prev_year, prev_qi = (cur_year, cur_qi - 1) if cur_qi > 0 else (cur_year - 1, 3)
            def _q_filter(y, qi):
                m1 = qi * 3 + 1
                m2 = m1 + 2
                return f"(strftime('%Y', t.date) = '{y}' AND CAST(strftime('%m', t.date) AS INTEGER) BETWEEN {m1} AND {m2})"
            date_filter = _q_filter(cur_year, cur_qi)
            params = []
            prior_filter = _q_filter(prev_year, prev_qi)
            prior_params = []
            current_bucket = f"{cur_year}-Q{cur_qi + 1}"

        categories = _spending_by_category(conn, date_filter, params)
        prior_categories = _spending_by_category(conn, prior_filter, prior_params)
        rolling_avg = _rolling_avg_by_category(conn, period, current_bucket, n=4)
        if period == "monthly":
            ot_filter, ot_params = "strftime('%Y-%m', t.date) <= ?", [m]
        elif period == "yearly":
            ot_filter, ot_params = "strftime('%Y', t.date) <= ?", [y]
        elif period == "weekly":
            ot_filter, ot_params = "strftime('%Y-%W', t.date) <= ?", [cur_week]
        else:  # quarterly — cap at end of current quarter's last month
            cap_month = cur_qi * 3 + 3
            ot_filter = f"(strftime('%Y', t.date) < '{cur_year}' OR (strftime('%Y', t.date) = '{cur_year}' AND CAST(strftime('%m', t.date) AS INTEGER) <= {cap_month}))"
            ot_params = []
        over_time = _spending_over_time(conn, period, ot_filter, ot_params)
        metrics = _metric_cards(conn, date_filter, params, prior_filter, prior_params)

    if period == "monthly":
        fraction = _period_fraction(period, m=m)
    elif period == "weekly":
        fraction = _period_fraction(period, cur_week=cur_week)
    elif period == "yearly":
        fraction = _period_fraction(period, y=y)
    else:
        fraction = _period_fraction(period, cur_year=cur_year, cur_qi=cur_qi)

    return {
        "metrics": metrics,
        "period_fraction": round(fraction, 4),
        "category_breakdown": categories,
        "prior_category_breakdown": prior_categories,
        "rolling_avg_breakdown": rolling_avg,
        "spending_over_time": over_time,
    }
