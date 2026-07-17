"""Data-access layer for users.

Reads user records from `users.csv`. Pure Python + pandas; no Streamlit.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from backend.config import USERS_CSV
from backend.models import User


def _clean(value: object) -> Optional[str]:
    """Normalize a cell to a stripped string, or None if blank/NaN."""
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


class UserRepository:
    """Loads and looks up users from the users CSV file."""

    def __init__(self, csv_path: Path = USERS_CSV) -> None:
        self._csv_path = csv_path

    def _load(self) -> pd.DataFrame:
        # dtype=str keeps IDs and hashes intact (no numeric coercion).
        return pd.read_csv(self._csv_path, dtype=str, keep_default_na=True)

    def get_by_username(self, username: str) -> Optional[User]:
        """Return the user matching `username` (case-insensitive), or None."""
        if not username:
            return None

        df = self._load()
        target = username.strip().lower()
        matches = df[df["username"].str.strip().str.lower() == target]
        if matches.empty:
            return None

        row = matches.iloc[0]
        return User(
            user_id=_clean(row.get("user_id")) or "",
            username=_clean(row.get("username")) or "",
            email=_clean(row.get("email")) or "",
            role=_clean(row.get("role")) or "",
            member_id=_clean(row.get("member_id")),
            provider_id=_clean(row.get("provider_id")),
            password_hash=_clean(row.get("password_hash")) or "",
            status=_clean(row.get("status")) or "",
        )
