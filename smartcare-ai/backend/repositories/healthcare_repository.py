"""Read-only data access for healthcare entities.

Loads the sample CSVs and returns member-scoped views. Pure Python +
pandas; no Streamlit dependency. Numeric columns (amounts, premiums) are
left as numbers; identifier / code columns are read as strings so values
like ZIP codes keep their leading zeros.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from backend import config


class HealthcareRepository:
    """Aggregates read access across the healthcare CSV datasets."""

    # ---- low-level loading -------------------------------------------------
    @staticmethod
    def _read(path: Path, dtype: Optional[object] = None) -> pd.DataFrame:
        try:
            return pd.read_csv(path, dtype=dtype, keep_default_na=True)
        except FileNotFoundError:
            return pd.DataFrame()

    # ---- single-record lookups --------------------------------------------
    def get_member(self, member_id: Optional[str]) -> Optional[pd.Series]:
        if not member_id:
            return None
        df = self._read(config.MEMBERS_CSV, dtype=str)
        rows = df[df["member_id"] == member_id]
        return None if rows.empty else rows.iloc[0]

    def get_plan(self, plan_id: Optional[str]) -> Optional[pd.Series]:
        if not plan_id:
            return None
        df = self._read(config.INSURANCE_PLANS_CSV)
        df["plan_id"] = df["plan_id"].astype(str)
        rows = df[df["plan_id"] == plan_id]
        return None if rows.empty else rows.iloc[0]

    def get_provider(self, provider_id: Optional[str]) -> Optional[pd.Series]:
        if not provider_id:
            return None
        df = self._read(config.PROVIDERS_CSV, dtype=str)
        rows = df[df["provider_id"] == provider_id]
        return None if rows.empty else rows.iloc[0]

    def get_all_providers(self) -> pd.DataFrame:
        """Return the full provider directory."""
        return self._read(config.PROVIDERS_CSV, dtype=str)

    def get_all_plans(self) -> pd.DataFrame:
        """Return all insurance plans (plan_id kept as string)."""
        df = self._read(config.INSURANCE_PLANS_CSV)
        if not df.empty:
            df["plan_id"] = df["plan_id"].astype(str)
        return df

    def search_providers(
        self,
        specialty: Optional[str] = None,
        hospital: Optional[str] = None,
        city: Optional[str] = None,
        plan_id: Optional[str] = None,
    ) -> pd.DataFrame:
        """Filter the provider directory. "All"/None values are ignored.

        `plan_id` matches providers whose `accepted_plans` list (a
        semicolon-separated field) contains that plan.
        """
        df = self.get_all_providers()
        if df.empty:
            return df

        def active(v: Optional[str]) -> bool:
            return bool(v) and v != "All"

        if active(specialty):
            df = df[df["specialty"] == specialty]
        if active(hospital):
            df = df[df["clinic_name"] == hospital]
        if active(city):
            df = df[df["city"] == city]
        if active(plan_id):
            df = df[
                df["accepted_plans"].apply(
                    lambda s: plan_id in str(s).split(";")
                )
            ]
        return df.copy()

    # ---- member-scoped collections ----------------------------------------
    def get_appointments(self, member_id: Optional[str]) -> pd.DataFrame:
        if not member_id:
            return pd.DataFrame()
        df = self._read(config.APPOINTMENTS_CSV, dtype=str)
        out = df[df["member_id"] == member_id].copy()
        return out.sort_values("appointment_date")

    def get_bills(self, member_id: Optional[str]) -> pd.DataFrame:
        if not member_id:
            return pd.DataFrame()
        df = self._read(config.BILLS_CSV)
        df["member_id"] = df["member_id"].astype(str)
        out = df[df["member_id"] == member_id].copy()
        return out.sort_values("service_date")

    def get_care_instructions(self, member_id: Optional[str]) -> pd.DataFrame:
        if not member_id:
            return pd.DataFrame()
        df = self._read(config.CARE_INSTRUCTIONS_CSV, dtype=str)
        out = df[df["member_id"] == member_id].copy()
        return out.sort_values("instruction_date", ascending=False)

    def get_coverage_catalog(self) -> pd.DataFrame:
        """Return the full procedure/CPT coverage catalog."""
        return self._read(config.COVERAGE_RULES_CSV, dtype=str)

    def find_coverage(self, query: str, by: str = "Procedure Name") -> pd.DataFrame:
        """Search the coverage catalog by procedure name or CPT code.

        Matching is case-insensitive and substring-based so partial terms
        (e.g. "mri" or "997") still return results.
        """
        df = self.get_coverage_catalog()
        if df.empty or not query or not query.strip():
            return pd.DataFrame(columns=df.columns)

        q = query.strip().lower()
        column = "cpt_code" if by == "CPT Code" else "procedure_name"
        mask = df[column].astype(str).str.lower().str.contains(q, na=False, regex=False)
        return df[mask].copy()
