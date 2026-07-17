"""Tests for the Patient Context Builder (data isolation + token scoping)."""
from __future__ import annotations

from backend.services.context_builder import PatientContextBuilder

REQUIRED_SECTIONS = {
    "Insurance Details", "Coverage Information", "Provider Information",
    "Upcoming Appointments", "Billing Details", "Care Instructions",
}


def test_builds_all_sections_for_member():
    ctx = PatientContextBuilder().build("MEM001")
    assert REQUIRED_SECTIONS.issubset(set(ctx.sections))
    assert ctx.to_prompt()  # non-empty


def test_no_cross_patient_leakage():
    prompt = PatientContextBuilder().build("MEM001").to_prompt()
    for other in ["MEM002", "MEM003", "MEM004", "MEM009"]:
        assert other not in prompt


def test_empty_for_no_member():
    b = PatientContextBuilder()
    assert b.build(None).is_empty()
    assert b.build(None).to_prompt() == ""


def test_empty_for_unknown_member():
    assert PatientContextBuilder().build("MEM_NOPE").is_empty()


def test_prompt_is_compact():
    # Token efficiency: scoped context should be small (well under ~2k chars).
    assert len(PatientContextBuilder().build("MEM001").to_prompt()) < 2000
