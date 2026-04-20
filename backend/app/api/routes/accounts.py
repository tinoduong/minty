from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Literal, Optional

from app.db.connection import get_db

router = APIRouter(prefix="/accounts", tags=["accounts"])


FORMAT_VALUES = Literal["chase_cc", "bofa_cc", "boa_bank"]


class AccountCreate(BaseModel):
    nickname: str
    last4: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")
    type: Literal["credit", "checking", "savings", "amazon",
                  "investment", "income", "brokerage", "retirement"]
    owner: Literal["joint", "person_1", "person_2"] = "joint"
    file_format: Optional[FORMAT_VALUES] = None


class AccountUpdate(BaseModel):
    nickname: Optional[str] = None
    last4: Optional[str] = Field(default=None, min_length=4, max_length=4, pattern=r"^\d{4}$")
    type: Optional[Literal["credit", "checking", "savings", "amazon",
                           "investment", "income", "brokerage", "retirement"]] = None
    owner: Optional[Literal["joint", "person_1", "person_2"]] = None
    file_format: Optional[FORMAT_VALUES] = None
    active: Optional[bool] = None


@router.get("")
def list_accounts():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, nickname, last4, type, owner, file_format, active, created_at FROM accounts ORDER BY id"
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("", status_code=201)
def create_account(body: AccountCreate):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO accounts (nickname, last4, type, owner, file_format) VALUES (?,?,?,?,?)",
            (body.nickname, body.last4, body.type, body.owner, body.file_format),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM accounts WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)


@router.patch("/{account_id}")
def update_account(account_id: int, body: AccountUpdate):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Account not found")
        updates = {k: v for k, v in body.model_dump().items() if v is not None}
        if not updates:
            return dict(row)
        fields = ", ".join(f"{k}=?" for k in updates)
        conn.execute(
            f"UPDATE accounts SET {fields} WHERE id=?",
            (*updates.values(), account_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone()
    return dict(row)
