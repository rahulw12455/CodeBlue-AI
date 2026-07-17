"""Patient Context Builder.

Assembles a compact, member-scoped context block for the logged-in patient
so that ONLY that patient's relevant information is sent to Claude. This
serves two goals:

  * Data isolation — the model only ever sees the current member's own
    records, never another patient's.
  * Token efficiency — a concise, capped summary is sent instead of raw
    tables, keeping prompts small.

Framework-agnostic (no Streamlit). Repositories are injected (DIP) so the
builder is testable and reuses the existing data-access layer.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional

import pandas as pd

from backend.repositories.healthcare_repository import HealthcareRepository
from backend.services.billing_service import summarize_bills

logger = logging.getLogger(__name__)

# Caps keep the context small (token efficiency).
MAX_UPCOMING_APPOINTMENTS = 3
MAX_CARE_PLANS = 2

CONTEXT_PREAMBLE = (
    "The following is the CURRENT patient's own record. Use it to personalize "
    "your answer. Do not reference or infer information about any other "
    "patient. If the record does not contain what the member asks for, say so "
    "and point them to the relevant section of the app."
)


def _money(value: object) -> str:
    try:
        return f"${float(value):,.0f}"
    except (TypeError, ValueError):
        return "N/A"


@dataclass
class PatientContext:
    """A member-scoped context, organized into labeled sections."""

    member_id: str
    sections: Dict[str, str] = field(default_factory=dict)

    def is_empty(self) -> bool:
        return not self.sections

    def to_prompt(self) -> str:
        """Render a compact prompt block, or an empty string if no data."""
        if self.is_empty():
            return ""
        parts = [CONTEXT_PREAMBLE, ""]
        for title, body in self.sections.items():
            parts.append(f"## {title}")
            parts.append(body)
            parts.append("")
        return "\n".join(parts).strip()


class PatientContextBuilder:
    """Builds a `PatientContext` for a member from the healthcare data."""

    def __init__(self, healthcare_repo: Optional[HealthcareRepository] = None) -> None:
        self._hc = healthcare_repo or HealthcareRepository()

    def build(self, member_id: Optional[str]) -> PatientContext:
        """Collect the current patient's relevant information.

        Returns an empty context (safely) when there is no member — e.g. an
        admin account — so no patient data leaks into the prompt.
        """
        if not member_id:
            return PatientContext(member_id="")

        member = self._hc.get_member(member_id)
        if member is None:
            logger.warning("Context requested for unknown member_id=%s", member_id)
            return PatientContext(member_id=str(member_id))

        sections: Dict[str, str] = {}
        plan = self._hc.get_plan(member.get("plan_id"))

        insurance = self._insurance_section(member, plan)
        if insurance:
            sections["Insurance Details"] = insurance

        coverage = self._coverage_section(member, plan)
        if coverage:
            sections["Coverage Information"] = coverage

        provider = self._provider_section(member)
        if provider:
            sections["Provider Information"] = provider

        appointments = self._appointments_section(member_id)
        if appointments:
            sections["Upcoming Appointments"] = appointments

        billing = self._billing_section(member_id)
        if billing:
            sections["Billing Details"] = billing

        care = self._care_section(member_id)
        if care:
            sections["Care Instructions"] = care

        return PatientContext(member_id=str(member_id), sections=sections)

    # --- section builders --------------------------------------------------
    @staticmethod
    def _insurance_section(member: pd.Series, plan: Optional[pd.Series]) -> str:
        if plan is None:
            return ""
        return (
            f"Plan: {plan['plan_name']} ({plan['payer']}, {plan['plan_type']}, "
            f"{plan['metal_tier']} tier). "
            f"Policy: {member.get('policy_number', 'N/A')}. "
            f"Status: {member.get('member_status', 'N/A')}. "
            f"Coverage: {member.get('coverage_start', 'N/A')} to "
            f"{member.get('coverage_end', 'N/A')}."
        )

    @staticmethod
    def _coverage_section(member: pd.Series, plan: Optional[pd.Series]) -> str:
        if plan is None:
            return ""
        try:
            coinsurance = f"{float(plan['coinsurance_rate']) * 100:.0f}%"
        except (TypeError, ValueError):
            coinsurance = "N/A"
        return (
            f"Annual deductible: {_money(plan['annual_deductible'])} "
            f"(remaining {_money(member.get('deductible_remaining'))}). "
            f"Out-of-pocket max: {_money(plan['out_of_pocket_max'])}. "
            f"Primary care copay: {_money(plan['copay_primary'])}. "
            f"Specialist copay: {_money(plan['copay_specialist'])}. "
            f"Coinsurance: {coinsurance}."
        )

    def _provider_section(self, member: pd.Series) -> str:
        provider = self._hc.get_provider(member.get("primary_provider_id"))
        if provider is None:
            return ""
        return (
            f"Primary care provider: Dr. {provider['first_name']} "
            f"{provider['last_name']}, {provider['specialty']}, "
            f"{provider['clinic_name']}, {provider['city']}, {provider['state']}. "
            f"Phone: {provider['phone']}."
        )

    def _appointments_section(self, member_id: str) -> str:
        appts = self._hc.get_appointments(member_id)
        if appts.empty:
            return ""
        today = date.today().isoformat()
        upcoming = appts[
            (appts["status"] == "Scheduled") & (appts["appointment_date"] >= today)
        ].head(MAX_UPCOMING_APPOINTMENTS)
        if upcoming.empty:
            return "No upcoming appointments scheduled."

        lines: List[str] = []
        for _, row in upcoming.iterrows():
            provider = self._hc.get_provider(row["provider_id"])
            who = (
                f"Dr. {provider['last_name']} ({provider['specialty']})"
                if provider is not None
                else row["provider_id"]
            )
            lines.append(
                f"- {row['appointment_date']} {row['appointment_time']} — "
                f"{row['appointment_type']} with {who} at {row['location']}; "
                f"reason: {row['reason']}."
            )
        return "\n".join(lines)

    def _billing_section(self, member_id: str) -> str:
        bills = self._hc.get_bills(member_id)
        if bills.empty:
            return ""
        summary = summarize_bills(bills)
        return (
            f"{summary.invoice_count} invoice(s); "
            f"total billed {_money(summary.total_billed)}, "
            f"insurance paid {_money(summary.insurance_paid)}, "
            f"you paid {_money(summary.patient_paid)}, "
            f"outstanding {_money(summary.outstanding)} "
            f"across {summary.open_invoices} open invoice(s)."
        )

    def _care_section(self, member_id: str) -> str:
        care = self._hc.get_care_instructions(member_id)
        if care.empty:
            return ""
        lines: List[str] = []
        for _, row in care.head(MAX_CARE_PLANS).iterrows():
            lines.append(
                f"- {row['instruction_date']} — {row['diagnosis']}; "
                f"medications: {row['medications']} ({row['dosage']}); "
                f"next visit {row['next_visit']}."
            )
        return "\n".join(lines)
