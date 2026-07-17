"""Data-access layer for members (patients).

Reads member records from `members.csv`. Pure Python + pandas; no Streamlit.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from backend.config import MEMBERS_CSV


class MemberRepository:
    """Loads and looks up members from the members CSV file."""

    def __init__(self, csv_path: Path = MEMBERS_CSV) -> None:
        self._csv_path = csv_path

    def _load(self) -> pd.DataFrame:
        return pd.read_csv(self._csv_path, dtype=str, keep_default_na=True)

    def get_full_name(self, member_id: Optional[str]) -> Optional[str]:
        """Return "First Last" for a member id, or None if not found."""
        if not member_id:
            return None

        df = self._load()
        matches = df[df["member_id"].str.strip() == member_id.strip()]
        if matches.empty:
            return None

        row = matches.iloc[0]
        first = str(row.get("first_name", "")).strip()
        last = str(row.get("last_name", "")).strip()
        full = f"{first} {last}".strip()
        return full or None
