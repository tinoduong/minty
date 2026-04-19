import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.db.connection import get_db
from app.core.logging import get_logger

router = APIRouter(prefix="/categories", tags=["categories"])
log = get_logger(__name__)


class CategoryCreate(BaseModel):
    name: str
    parent_id: Optional[int] = None


class CategoryRename(BaseModel):
    name: str


class CategoryDelete(BaseModel):
    move_to_id: int
    update_rules: bool = True


@router.get("")
def list_categories():
    with get_db() as conn:
        rows = conn.execute(
            """SELECT id, name, parent_id, rules_json, protected, created_at
               FROM categories ORDER BY parent_id NULLS FIRST, name"""
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("", status_code=201)
def create_category(body: CategoryCreate):
    with get_db() as conn:
        if body.parent_id:
            parent = conn.execute(
                "SELECT id FROM categories WHERE id=? AND parent_id IS NULL",
                (body.parent_id,),
            ).fetchone()
            if not parent:
                raise HTTPException(status_code=404, detail="Parent category not found")

        try:
            cur = conn.execute(
                "INSERT INTO categories (name, parent_id) VALUES (?,?)",
                (body.name, body.parent_id),
            )
            conn.commit()
        except Exception:
            raise HTTPException(status_code=409, detail="Category already exists")

        row = conn.execute("SELECT * FROM categories WHERE id=?", (cur.lastrowid,)).fetchone()
    log.info("category_created", name=body.name, parent_id=body.parent_id)
    return dict(row)


@router.patch("/{category_id}/rename")
def rename_category(category_id: int, body: CategoryRename):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM categories WHERE id=?", (category_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Category not found")
        if row["protected"]:
            raise HTTPException(status_code=400, detail="Protected category cannot be renamed")

        conn.execute("UPDATE categories SET name=? WHERE id=?", (body.name, category_id))
        conn.commit()
        log.info("category_renamed", id=category_id, new_name=body.name)
        row = conn.execute("SELECT * FROM categories WHERE id=?", (category_id,)).fetchone()
    return dict(row)


@router.delete("/{category_id}")
def delete_category(category_id: int, body: CategoryDelete):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM categories WHERE id=?", (category_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Category not found")
        if row["protected"]:
            raise HTTPException(status_code=400, detail="Protected category cannot be deleted")

        target = conn.execute(
            "SELECT id FROM categories WHERE id=?", (body.move_to_id,)
        ).fetchone()
        if not target:
            raise HTTPException(status_code=404, detail="Target category not found")

        # Move all transactions to destination
        conn.execute(
            "UPDATE transactions SET category_id=? WHERE category_id=?",
            (body.move_to_id, category_id),
        )

        # Optionally merge categorization rules into target
        if body.update_rules:
            src_rules = json.loads(row["rules_json"])
            tgt_row = conn.execute(
                "SELECT rules_json FROM categories WHERE id=?", (body.move_to_id,)
            ).fetchone()
            tgt_rules = json.loads(tgt_row["rules_json"])
            merged = list({r.upper(): r for r in tgt_rules + src_rules}.values())
            conn.execute(
                "UPDATE categories SET rules_json=? WHERE id=?",
                (json.dumps(merged), body.move_to_id),
            )

        # Delete subcategories first, then the category
        conn.execute("DELETE FROM categories WHERE parent_id=?", (category_id,))
        conn.execute("DELETE FROM categories WHERE id=?", (category_id,))
        conn.commit()

        log.info("category_deleted", id=category_id, moved_to=body.move_to_id)
    return {"deleted": category_id, "moved_to": body.move_to_id}
