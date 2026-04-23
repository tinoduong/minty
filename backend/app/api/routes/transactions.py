import json
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional

from app.db.connection import get_db
from app.core.logging import get_logger

router = APIRouter(prefix="/transactions", tags=["transactions"])
log = get_logger(__name__)


class TransactionPatch(BaseModel):
    category_id: Optional[int] = None
    subcategory_id: Optional[int] = None
    notes: Optional[str] = None


class RuleUpdateRequest(BaseModel):
    merchant_pattern: str
    category_id: int
    subcategory_id: Optional[int] = None


class TransactionCreate(BaseModel):
    date: str
    merchant_raw: str
    amount: float
    direction: str
    account_id: int
    transaction_type: str = "spending"
    category_id: Optional[int] = None
    notes: Optional[str] = None


@router.get("")
def list_transactions(
    account_id: Optional[int] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    month: Optional[str] = Query(default=None, description="YYYY-MM"),
    date_from: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    date_to: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    search: Optional[str] = Query(default=None),
    sort_by: Optional[str] = Query(default=None, description="date|merchant|amount"),
    sort_dir: Optional[str] = Query(default=None, description="asc|desc"),
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0),
):
    where = ["t.transaction_type = 'spending'"]
    params: list = []

    if account_id:
        where.append("t.account_id = ?")
        params.append(account_id)
    if category_id:
        where.append("t.category_id = ?")
        params.append(category_id)
    if month:
        where.append("strftime('%Y-%m', t.date) = ?")
        params.append(month)
    if date_from:
        where.append("t.date >= ?")
        params.append(date_from)
    if date_to:
        where.append("t.date <= ?")
        params.append(date_to)
    if search:
        where.append("(upper(t.merchant_raw) LIKE upper(?) OR c.name LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])

    where_clause = " AND ".join(where)

    with get_db() as conn:
        agg = conn.execute(
            f"""SELECT COUNT(*), COALESCE(SUM(t.amount), 0) FROM transactions t
                LEFT JOIN categories c ON c.id = t.category_id
                WHERE {where_clause}""",
            params,
        ).fetchone()
        total, total_amount = agg[0], agg[1]

        rows = conn.execute(
            f"""SELECT t.id, t.date, t.merchant_raw, t.amount, t.direction,
                       t.transaction_type, t.manually_overridden,
                       t.source_category, t.notes,
                       a.nickname as account_nickname, a.last4 as account_last4,
                       c.name as category, c.id as category_id,
                       sc.name as subcategory, sc.id as subcategory_id
                FROM transactions t
                JOIN accounts a ON a.id = t.account_id
                LEFT JOIN categories c ON c.id = t.category_id
                LEFT JOIN categories sc ON sc.id = t.subcategory_id
                WHERE {where_clause}
                ORDER BY {
                    {'merchant': 't.merchant_raw', 'amount': 't.amount'}.get(sort_by, 't.date')
                } {'ASC' if sort_dir == 'asc' else 'DESC'}, t.id DESC
                LIMIT ? OFFSET ?""",
            [*params, limit, offset],
        ).fetchall()

    return {"total": total, "total_amount": round(total_amount, 2), "transactions": [dict(r) for r in rows]}


@router.post("")
def create_transaction(body: TransactionCreate):
    with get_db() as conn:
        acct = conn.execute("SELECT id FROM accounts WHERE id=?", (body.account_id,)).fetchone()
        if not acct:
            raise HTTPException(status_code=404, detail="Account not found")
        cur = conn.execute(
            """INSERT INTO transactions
               (date, merchant_raw, amount, direction, transaction_type,
                account_id, category_id, notes, manually_overridden)
               VALUES (?,?,?,?,?,?,?,?,1)""",
            (body.date, body.merchant_raw, body.amount, body.direction,
             body.transaction_type, body.account_id, body.category_id, body.notes),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM transactions WHERE id=?", (cur.lastrowid,)).fetchone()
    log.info("transaction_created", tx_id=cur.lastrowid)
    return dict(row)


@router.patch("/{tx_id}")
def patch_transaction(tx_id: int, body: TransactionPatch):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM transactions WHERE id=?", (tx_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Transaction not found")

        updates: dict = {}
        if body.category_id is not None:
            updates["category_id"] = body.category_id
            updates["manually_overridden"] = 1
        if body.subcategory_id is not None:
            updates["subcategory_id"] = body.subcategory_id
        if body.notes is not None:
            updates["notes"] = body.notes

        if not updates:
            return dict(row)

        fields = ", ".join(f"{k}=?" for k in updates)
        conn.execute(
            f"UPDATE transactions SET {fields} WHERE id=?",
            (*updates.values(), tx_id),
        )
        conn.commit()
        log.info("transaction_overridden", tx_id=tx_id)
        row = conn.execute("SELECT * FROM transactions WHERE id=?", (tx_id,)).fetchone()
    return dict(row)


@router.post("/rule-update")
def update_rule(body: RuleUpdateRequest):
    """
    Save a merchant → category rule and retroactively re-categorize all
    matching non-overridden transactions.
    """
    with get_db() as conn:
        cat = conn.execute(
            "SELECT id, name, rules_json FROM categories WHERE id=?", (body.category_id,)
        ).fetchone()
        if not cat:
            raise HTTPException(status_code=404, detail="Category not found")

        # Append rule to category
        rules = json.loads(cat["rules_json"])
        pattern = body.merchant_pattern.upper()
        if pattern not in [r.upper() for r in rules]:
            rules.append(body.merchant_pattern)
            conn.execute(
                "UPDATE categories SET rules_json=? WHERE id=?",
                (json.dumps(rules), body.category_id),
            )

        # Retroactively re-categorize matching non-overridden transactions
        conn.execute(
            """UPDATE transactions
               SET category_id=?, subcategory_id=?
               WHERE manually_overridden=0
                 AND upper(merchant_raw) LIKE upper(?)""",
            (body.category_id, body.subcategory_id, f"%{body.merchant_pattern}%"),
        )
        affected = conn.execute("SELECT changes()").fetchone()[0]
        conn.commit()

        log.info(
            "rule_updated",
            pattern=body.merchant_pattern,
            category=cat["name"],
            affected=affected,
        )

    return {"updated": affected, "rule": body.merchant_pattern, "category_id": body.category_id}
