"""Read/write data access for appointments.

Persists changes back to appointments.csv. Pure Python + pandas; no
Streamlit dependency. The whole file is rewritten on each mutation
(fine for this single-user sample; a real system would use a database
with row-level updates and locking).
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from backend import config

COLUMNS = [
    "appointment_id",
    "member_id",
    "provider_id",
    "appointment_date",
    "appointment_time",
    "appointment_type",
    "status",
    "reason",
    "location",
]


class AppointmentRepository:
    """CRUD access to the appointments dataset."""

    def __init__(self, csv_path: Path = config.APPOINTMENTS_CSV) -> None:
        self._path = csv_path

    # ---- persistence ------------------------------------------------------
    def _load(self) -> pd.DataFrame:
        # keep_default_na=False so blanks stay "" and free-text like "None"
        # is preserved rather than coerced to NaN.
        try:
            df = pd.read_csv(self._path, dtype=str, keep_default_na=False)
        except FileNotFoundError:
            df = pd.DataFrame(columns=COLUMNS)
        for col in COLUMNS:
            if col not in df.columns:
                df[col] = ""
        return df[COLUMNS]

    def _save(self, df: pd.DataFrame) -> None:
        df[COLUMNS].to_csv(self._path, index=False)

    # ---- reads ------------------------------------------------------------
    def list_for_member(self, member_id: Optional[str]) -> pd.DataFrame:
        if not member_id:
            return pd.DataFrame(columns=COLUMNS)
        df = self._load()
        return df[df["member_id"] == member_id].copy()

    def get(self, appointment_id: str) -> Optional[pd.Series]:
        df = self._load()
        rows = df[df["appointment_id"] == appointment_id]
        return None if rows.empty else rows.iloc[0]

    def _next_id(self, df: pd.DataFrame) -> str:
        nums = [
            int(str(a)[3:])
            for a in df["appointment_id"]
            if str(a).startswith("APT") and str(a)[3:].isdigit()
        ]
        return f"APT{(max(nums) + 1) if nums else 1:03d}"

    # ---- writes -----------------------------------------------------------
    def add(
        self,
        *,
        member_id: str,
        provider_id: str,
        appointment_date: str,
        appointment_time: str,
        appointment_type: str,
        reason: str,
        location: str,
        status: str = "Scheduled",
    ) -> str:
        """Create a new appointment; returns the generated appointment_id."""
        df = self._load()
        new_id = self._next_id(df)
        row = {
            "appointment_id": new_id,
            "member_id": member_id,
            "provider_id": provider_id,
            "appointment_date": appointment_date,
            "appointment_time": appointment_time,
            "appointment_type": appointment_type,
            "status": status,
            "reason": reason,
            "location": location,
        }
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        self._save(df)
        return new_id

    def update(self, appointment_id: str, **fields: str) -> bool:
        """Update fields on an appointment. Returns True if a row changed."""
        df = self._load()
        mask = df["appointment_id"] == appointment_id
        if not mask.any():
            return False
        for key, value in fields.items():
            if key in COLUMNS:
                df.loc[mask, key] = value
        self._save(df)
        return True

    def reschedule(self, appointment_id: str, new_date: str, new_time: str) -> bool:
        return self.update(
            appointment_id,
            appointment_date=new_date,
            appointment_time=new_time,
            status="Scheduled",
        )

    def cancel(self, appointment_id: str) -> bool:
        return self.update(appointment_id, status="Cancelled")
