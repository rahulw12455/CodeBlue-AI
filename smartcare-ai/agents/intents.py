"""Intent taxonomy for the SmartCare AI multi-agent assistant.

A single source of truth for the supported intents, their human-readable
labels, and the descriptions used to prompt the intent classifier.
"""
from __future__ import annotations

from enum import Enum


class Intent(Enum):
    """User intents the assistant can route to a specialist agent."""

    INSURANCE_MANAGEMENT = "Insurance Management"
    COVERAGE_CHECKER = "Insurance Coverage Checker"
    PROVIDER_SEARCH = "Provider Search"
    APPOINTMENT_MANAGEMENT = "Appointment Management"
    BILLING_PAYMENTS = "Billing & Payments"
    CARE_INSTRUCTIONS = "Care Instructions"
    DOCUMENT_UNDERSTANDING = "Document Understanding"
    GENERAL_QUESTIONS = "General Questions"

    @property
    def label(self) -> str:
        return self.value

    @classmethod
    def from_text(cls, text: str) -> "Intent":
        """Best-effort parse of a classifier response into an Intent.

        Falls back to GENERAL_QUESTIONS when the text can't be matched, so
        the router always has a valid target.
        """
        if not text:
            return cls.GENERAL_QUESTIONS
        needle = text.strip().lower()

        # Exact label or enum-name match.
        for intent in cls:
            if needle == intent.value.lower() or needle == intent.name.lower():
                return intent
        # Substring match in either direction (handles trailing punctuation).
        for intent in cls:
            label = intent.value.lower()
            if label in needle or needle in label:
                return intent
        return cls.GENERAL_QUESTIONS


# Descriptions guide the classifier. Keep them concise and distinct.
INTENT_DESCRIPTIONS: dict[Intent, str] = {
    Intent.INSURANCE_MANAGEMENT: (
        "The member's insurance plan details: plan name/type, premiums, "
        "deductibles, out-of-pocket maximum, copays, coinsurance, policy "
        "number, coverage dates, or plan/member status."
    ),
    Intent.COVERAGE_CHECKER: (
        "Whether a specific procedure, service, or CPT code is covered; "
        "coverage percentage, prior authorization, estimated cost, required "
        "documents, or coverage limitations."
    ),
    Intent.PROVIDER_SEARCH: (
        "Finding a doctor or provider by specialty, hospital, city, or "
        "accepted insurance plan; network status, ratings, or availability."
    ),
    Intent.APPOINTMENT_MANAGEMENT: (
        "Viewing, booking, rescheduling, or cancelling appointments, or "
        "appointment history."
    ),
    Intent.BILLING_PAYMENTS: (
        "Invoices, bills, amounts owed, insurance-paid amounts, outstanding "
        "balance, making a payment, or payment plans."
    ),
    Intent.CARE_INSTRUCTIONS: (
        "Post-visit care plans: diagnosis, medications, dosage, precautions, "
        "diet, exercise, next-visit date, or doctor's notes."
    ),
    Intent.DOCUMENT_UNDERSTANDING: (
        "Uploading or interpreting documents such as medical bills, discharge "
        "summaries, insurance cards, or prescriptions."
    ),
    Intent.GENERAL_QUESTIONS: (
        "Greetings, general questions, help navigating the app, requests for "
        "a human agent, or anything not covered by the other categories."
    ),
}
