"""Tests for the multi-agent intent routing (offline, faked LLM)."""
from __future__ import annotations

import pytest

from agents import AgentManager, Intent

# label -> (expected agent name, expected intent)
ROUTES = {
    "Insurance Management": ("Insurance Specialist", Intent.INSURANCE_MANAGEMENT),
    "Insurance Coverage Checker": ("Coverage Specialist", Intent.COVERAGE_CHECKER),
    "Provider Search": ("Scheduling Specialist", Intent.PROVIDER_SEARCH),
    "Appointment Management": ("Scheduling Specialist", Intent.APPOINTMENT_MANAGEMENT),
    "Billing & Payments": ("Billing Specialist", Intent.BILLING_PAYMENTS),
    "Care Instructions": ("Care Specialist", Intent.CARE_INSTRUCTIONS),
    "Document Understanding": ("Document Specialist", Intent.DOCUMENT_UNDERSTANDING),
    "General Questions": ("General Support", Intent.GENERAL_QUESTIONS),
}


def _manager_returning(label: str) -> AgentManager:
    """AgentManager whose LLM classifier always returns `label`."""
    def fake(messages, system=None, max_tokens=None):
        if "intent classification system" in (system or "").lower():
            return label
        return "reply"
    return AgentManager(responder=fake)


@pytest.mark.parametrize("label,expected", ROUTES.items())
def test_routing(label, expected):
    agent_name, intent = expected
    res = _manager_returning(label).handle("hello", history=[])
    assert res.intent == intent
    assert res.agent_name == agent_name


@pytest.mark.parametrize("text,expected", [
    ("Insurance Management", Intent.INSURANCE_MANAGEMENT),
    ("billing & payments", Intent.BILLING_PAYMENTS),
    ("General Questions.", Intent.GENERAL_QUESTIONS),
    ("PROVIDER_SEARCH", Intent.PROVIDER_SEARCH),
    ("something unmatched", Intent.GENERAL_QUESTIONS),  # safe fallback
])
def test_intent_from_text(text, expected):
    assert Intent.from_text(text) == expected


def test_patient_context_reaches_specialist_not_classifier():
    seen = {"classifier": [], "agent": []}

    def spy(messages, system=None, max_tokens=None):
        s = system or ""
        if "intent classification system" in s.lower():
            seen["classifier"].append(s)
            return "Insurance Management"
        seen["agent"].append(s)
        return "reply"

    AgentManager(responder=spy).handle(
        "What is my deductible?", history=[], patient_context="SCOPED-CTX"
    )
    assert not any("SCOPED-CTX" in s for s in seen["classifier"])
    assert any("<patient_context>" in s and "SCOPED-CTX" in s for s in seen["agent"])
