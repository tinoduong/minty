"""
File-level hash check — first stage of the pipeline.

Returns the sha256 of the file content. If that hash already exists in
processed_files, the file is a duplicate and should be skipped.
"""

import hashlib
import sqlite3
from dataclasses import dataclass
from typing import Optional


@dataclass
class HashResult:
    sha256: str
    is_duplicate: bool
    existing_file_id: Optional[int] = None


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def check(conn: sqlite3.Connection, sha256: str) -> HashResult:
    row = conn.execute(
        "SELECT id FROM processed_files WHERE sha256 = ?", (sha256,)
    ).fetchone()
    if row:
        return HashResult(sha256=sha256, is_duplicate=True, existing_file_id=row["id"])
    return HashResult(sha256=sha256, is_duplicate=False)
