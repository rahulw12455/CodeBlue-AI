"""Storage for uploaded member documents.

Persists the file bytes to disk (data/documents/<member_id>/) and records
metadata in documents.csv. Pure Python + pandas; framework-agnostic, so
`save()` accepts raw bytes rather than a Streamlit UploadedFile.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

from backend import config

COLUMNS = [
    "document_id",
    "member_id",
    "doc_type",
    "file_name",
    "stored_filename",
    "file_size",
    "content_type",
    "upload_date",
]

DOC_TYPES = ["Medical Bill", "Discharge Summary", "Insurance Card", "Prescription"]


class DocumentRepository:
    """CRUD for uploaded documents (metadata in CSV, files on disk)."""

    def __init__(
        self,
        csv_path: Path = config.DOCUMENTS_CSV,
        storage_dir: Path = config.DOCUMENTS_DIR,
    ) -> None:
        self._csv = Path(csv_path)
        self._dir = Path(storage_dir)

    # ---- persistence ------------------------------------------------------
    def _load(self) -> pd.DataFrame:
        try:
            df = pd.read_csv(self._csv, dtype=str, keep_default_na=False)
        except FileNotFoundError:
            df = pd.DataFrame(columns=COLUMNS)
        for col in COLUMNS:
            if col not in df.columns:
                df[col] = ""
        return df[COLUMNS]

    def _save(self, df: pd.DataFrame) -> None:
        self._csv.parent.mkdir(parents=True, exist_ok=True)
        df[COLUMNS].to_csv(self._csv, index=False)

    def _next_id(self, df: pd.DataFrame) -> str:
        nums = [
            int(str(x)[3:])
            for x in df["document_id"]
            if str(x).startswith("DOC") and str(x)[3:].isdigit()
        ]
        return f"DOC{(max(nums) + 1) if nums else 1:04d}"

    @staticmethod
    def _safe_name(name: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name).strip("._")
        return cleaned[:80] or "file"

    # ---- reads ------------------------------------------------------------
    def list_for_member(self, member_id: Optional[str]) -> pd.DataFrame:
        if not member_id:
            return pd.DataFrame(columns=COLUMNS)
        df = self._load()
        out = df[df["member_id"] == member_id].copy()
        return out.sort_values("upload_date", ascending=False)

    def path_for(self, row: pd.Series) -> Path:
        return self._dir / str(row["member_id"]) / str(row["stored_filename"])

    def read_bytes(self, row: pd.Series) -> bytes:
        return self.path_for(row).read_bytes()

    # ---- writes -----------------------------------------------------------
    def save(
        self,
        *,
        member_id: str,
        doc_type: str,
        file_name: str,
        data: bytes,
        content_type: str = "",
        upload_date: Optional[str] = None,
    ) -> dict:
        """Persist a file and record its metadata; returns the record."""
        df = self._load()
        doc_id = self._next_id(df)

        member_dir = self._dir / member_id
        member_dir.mkdir(parents=True, exist_ok=True)
        stored_filename = f"{doc_id}_{self._safe_name(file_name)}"
        (member_dir / stored_filename).write_bytes(data)

        record = {
            "document_id": doc_id,
            "member_id": member_id,
            "doc_type": doc_type,
            "file_name": file_name,
            "stored_filename": stored_filename,
            "file_size": str(len(data)),
            "content_type": content_type or "",
            "upload_date": upload_date
            or datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        df = pd.concat([df, pd.DataFrame([record])], ignore_index=True)
        self._save(df)
        return record

    def delete(self, document_id: str) -> bool:
        """Delete a document's metadata row and its file. Returns success."""
        df = self._load()
        mask = df["document_id"] == document_id
        if not mask.any():
            return False
        row = df[mask].iloc[0]
        try:
            self.path_for(row).unlink()
        except FileNotFoundError:
            pass
        self._save(df[~mask])
        return True
