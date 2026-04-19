from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.db.connection import get_db
from app.pipeline.insights import run as run_insights

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("")
def list_insights(
    month: Optional[str] = Query(default=None, description="YYYY-MM"),
    include_dismissed: bool = Query(default=False),
):
    with get_db() as conn:
        where = []
        params = []
        if month:
            where.append("month = ?")
            params.append(month)
        if not include_dismissed:
            where.append("dismissed = 0")

        where_clause = " AND ".join(where) if where else "1=1"
        rows = conn.execute(
            f"""SELECT id, month, generated_at, insight_type, insight_json, dismissed
                FROM monthly_insights WHERE {where_clause}
                ORDER BY generated_at DESC""",
            params,
        ).fetchall()

    import json
    results = []
    for r in rows:
        d = dict(r)
        d["insight_json"] = json.loads(d["insight_json"])
        results.append(d)
    return results


@router.post("/generate")
def generate(month: Optional[str] = Query(default=None, description="YYYY-MM")):
    with get_db() as conn:
        if not month:
            row = conn.execute(
                "SELECT strftime('%Y-%m', MAX(date)) as m FROM transactions WHERE transaction_type='spending'"
            ).fetchone()
            month = row["m"] if row and row["m"] else None

        if not month:
            raise HTTPException(status_code=400, detail="No spending data found")

        insight_id = run_insights(conn, month)

    if not insight_id:
        raise HTTPException(status_code=502, detail="Insight generation failed")

    return {"insight_id": insight_id, "month": month}


@router.patch("/{insight_id}/dismiss")
def dismiss_insight(insight_id: int):
    with get_db() as conn:
        row = conn.execute(
            "SELECT id FROM monthly_insights WHERE id=?", (insight_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Insight not found")
        conn.execute(
            "UPDATE monthly_insights SET dismissed=1 WHERE id=?", (insight_id,)
        )
        conn.commit()
    return {"dismissed": insight_id}
