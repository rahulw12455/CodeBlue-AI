"""Tests for the data-access layer (offline)."""
from __future__ import annotations

import pandas as pd

from backend.repositories.appointment_repository import COLUMNS, AppointmentRepository
from backend.repositories.document_repository import DocumentRepository
from backend.repositories.healthcare_repository import HealthcareRepository


def test_healthcare_member_scoped_reads():
    hc = HealthcareRepository()
    member = hc.get_member("MEM001")
    assert member is not None and member["last_name"] == "Smith"
    # ZIP leading zero preserved (dtype=str)
    assert member["zip"] == "02116"

    plan = hc.get_plan(member["plan_id"])
    assert plan is not None and isinstance(float(plan["monthly_premium"]), float)

    assert all(hc.get_appointments("MEM001")["member_id"] == "MEM001")
    assert all(hc.get_bills("MEM001")["member_id"] == "MEM001")
    assert not hc.get_care_instructions("MEM001").empty


def test_provider_search_filters():
    hc = HealthcareRepository()
    assert hc.search_providers(specialty="Cardiology")["provider_id"].tolist() == ["PRV001"]
    assert "PRV002" in hc.search_providers(plan_id="PLN001")["provider_id"].tolist()
    assert hc.search_providers(specialty="Cardiology", city="Denver").empty


def test_coverage_catalog_search():
    hc = HealthcareRepository()
    assert set(hc.find_coverage("MRI", "Procedure Name")["cpt_code"]) == {"73721", "70551"}
    dental = hc.find_coverage("D1110", "CPT Code")
    assert dental.iloc[0]["is_covered"] == "No"
    assert hc.find_coverage("zzz", "Procedure Name").empty


def test_appointment_crud_persists(appointments_copy):
    repo = AppointmentRepository(csv_path=appointments_copy)
    before = len(repo.list_for_member("MEM001"))

    new_id = repo.add(
        member_id="MEM001", provider_id="PRV002",
        appointment_date="2026-09-01", appointment_time="10:30",
        appointment_type="Follow-up", reason="Lab review, fasting",
        location="Bay Area Family Health",
    )
    assert repo.get(new_id) is not None
    assert len(repo.list_for_member("MEM001")) == before + 1

    assert repo.reschedule(new_id, "2026-09-10", "14:00")
    assert repo.get(new_id)["appointment_date"] == "2026-09-10"

    assert repo.cancel(new_id)
    assert repo.get(new_id)["status"] == "Cancelled"

    # Column order + comma-in-reason integrity preserved on disk.
    df = pd.read_csv(appointments_copy, dtype=str, keep_default_na=False)
    assert list(df.columns) == COLUMNS
    assert df.loc[df.appointment_id == new_id, "reason"].iloc[0] == "Lab review, fasting"


def test_document_crud_and_isolation(documents_dir):
    csv_path, storage = documents_dir
    repo = DocumentRepository(csv_path=csv_path, storage_dir=storage)

    rec = repo.save(
        member_id="MEM001", doc_type="Medical Bill", file_name="june bill!.pdf",
        data=b"%PDF fake", content_type="application/pdf", upload_date="2026-07-01 09:00",
    )
    assert rec["stored_filename"].startswith("DOC0001_")  # sanitized + id-prefixed
    assert repo.read_bytes(repo.list_for_member("MEM001").iloc[0]) == b"%PDF fake"

    # Another member's docs are separate.
    repo.save(member_id="MEM002", doc_type="Prescription", file_name="rx.png",
              data=b"png", upload_date="2026-07-02 09:00")
    assert len(repo.list_for_member("MEM001")) == 1
    assert len(repo.list_for_member("MEM002")) == 1

    assert repo.delete(rec["document_id"])
    assert repo.list_for_member("MEM001").empty
