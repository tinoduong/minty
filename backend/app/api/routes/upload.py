import logging

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Literal, Optional

from app.db.connection import get_db
from app.pipeline import run as run_pipeline

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["upload"])

FileType = Literal["chase_cc", "bofa_cc", "bank_checking", "bank_savings"]


class UploadResult(BaseModel):
    file_id: Optional[int]
    filename: str
    skipped: bool
    records_parsed: int
    records_excluded: int
    records_duplicate: int
    records_inserted: int
    llm_calls: int


@router.post("", response_model=UploadResult)
async def upload_file(
    file: UploadFile = File(...),
    account_id: int = Form(...),
    file_type: FileType = Form(...),
    period_start: Optional[str] = Form(default=None),
    period_end: Optional[str] = Form(default=None),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")

    with get_db() as conn:
        account = conn.execute(
            "SELECT id FROM accounts WHERE id=?", (account_id,)
        ).fetchone()
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")

        try:
            result = run_pipeline(
                conn=conn,
                content=content,
                filename=file.filename or "unknown",
                file_type=file_type,
                account_id=account_id,
                period_start=period_start,
                period_end=period_end,
            )
        except (KeyError, ValueError, UnicodeDecodeError) as e:
            logger.error("Failed to parse %r as %s: %s", file.filename, file_type, e)
            raise HTTPException(
                status_code=400,
                detail=f"Failed to parse file as {file_type}: {e}. Check that the file type matches the statement format.",
            )

    return UploadResult(
        file_id=result.file_id,
        filename=file.filename or "unknown",
        skipped=result.skipped,
        records_parsed=result.records_parsed,
        records_excluded=result.records_excluded,
        records_duplicate=result.records_duplicate,
        records_inserted=result.records_inserted,
        llm_calls=result.llm_calls,
    )


@router.get("/files")
def list_processed_files():
    with get_db() as conn:
        rows = conn.execute(
            """SELECT pf.id, pf.filename, pf.file_type, pf.uploaded_at,
                      pf.period_start, pf.period_end, pf.record_count,
                      a.nickname, a.last4
               FROM processed_files pf
               JOIN accounts a ON a.id = pf.account_id
               ORDER BY pf.uploaded_at DESC"""
        ).fetchall()
    return [dict(r) for r in rows]
