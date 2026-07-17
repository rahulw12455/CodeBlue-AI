"""Billing module.

Displays invoices (invoice number, hospital, service date, insurance paid,
patient paid, outstanding balance), generates a payment summary statement
and recommends an interest-free payment plan for any outstanding balance.
"""
from __future__ import annotations

from datetime import date

import streamlit as st

from backend.repositories.healthcare_repository import HealthcareRepository
from backend.services.billing_service import recommend_payment_plan, summarize_bills
from utils.ui import page_header, require_member

member_id = require_member()
hc = HealthcareRepository()

page_header("Billing", "Invoices, payments and payment plans.", "🧾")

bills = hc.get_bills(member_id)
if bills.empty:
    st.info("No billing activity on record.", icon="🧾")
    st.stop()

member = hc.get_member(member_id)
member_name = f"{member['first_name']} {member['last_name']}" if member is not None else member_id

# --- Resolve Hospital via appointment -> provider clinic -------------------
appts = hc.get_appointments(member_id)
provider_by_appt = dict(zip(appts["appointment_id"], appts["provider_id"])) if not appts.empty else {}
providers = hc.get_all_providers()
clinic_by_provider = dict(zip(providers["provider_id"], providers["clinic_name"]))


def hospital_for(appointment_id: str) -> str:
    pid = provider_by_appt.get(appointment_id)
    return clinic_by_provider.get(pid, "—")


bills = bills.assign(
    hospital=bills["appointment_id"].map(hospital_for),
    outstanding=(bills["patient_responsibility"].astype(float)
                 - bills["patient_paid"].astype(float)).clip(lower=0),
)

summary = summarize_bills(bills)

# --- Payment summary metric cards -----------------------------------------
st.subheader("Payment summary")
c1, c2, c3, c4 = st.columns(4)
with c1:
    with st.container(border=True):
        st.metric("Total Billed", f"${summary.total_billed:,.2f}")
with c2:
    with st.container(border=True):
        st.metric("Insurance Paid", f"${summary.insurance_paid:,.2f}")
with c3:
    with st.container(border=True):
        st.metric("Patient Paid", f"${summary.patient_paid:,.2f}")
with c4:
    with st.container(border=True):
        st.metric("Outstanding Balance", f"${summary.outstanding:,.2f}")

# --- Invoice table ---------------------------------------------------------
st.subheader("Invoices")
display = bills[
    [
        "invoice_number",
        "hospital",
        "service_date",
        "insurance_paid",
        "patient_paid",
        "outstanding",
        "status",
    ]
].rename(
    columns={
        "invoice_number": "Invoice Number",
        "hospital": "Hospital",
        "service_date": "Service Date",
        "insurance_paid": "Insurance Paid",
        "patient_paid": "Patient Paid",
        "outstanding": "Outstanding Balance",
        "status": "Status",
    }
)
st.dataframe(
    display,
    hide_index=True,
    width="stretch",
    column_config={
        "Insurance Paid": st.column_config.NumberColumn(format="$%.2f"),
        "Patient Paid": st.column_config.NumberColumn(format="$%.2f"),
        "Outstanding Balance": st.column_config.NumberColumn(format="$%.2f"),
    },
)

# --- Generate payment summary statement -----------------------------------
if st.button("🧾 Generate payment summary"):
    st.session_state["billing_show_summary"] = True

if st.session_state.get("billing_show_summary"):
    lines = [
        "SMARTCARE AI — PAYMENT SUMMARY STATEMENT",
        "=" * 44,
        f"Member:            {member_name} ({member_id})",
        f"Statement date:    {date.today().isoformat()}",
        f"Invoices:          {summary.invoice_count} "
        f"({summary.open_invoices} with a balance)",
        "-" * 44,
        f"Total billed:      ${summary.total_billed:,.2f}",
        f"Insurance paid:    ${summary.insurance_paid:,.2f}",
        f"Patient paid:      ${summary.patient_paid:,.2f}",
        f"Outstanding:       ${summary.outstanding:,.2f}",
        "-" * 44,
        "INVOICES",
    ]
    for _, b in bills.iterrows():
        lines.append(
            f"  {b['invoice_number']}  {b['service_date']}  "
            f"{b['hospital'][:24]:<24}  bal ${float(b['outstanding']):>8,.2f}  [{b['status']}]"
        )
    statement = "\n".join(lines)

    st.code(statement, language="text")
    st.download_button(
        "⬇️ Download statement",
        data=statement,
        file_name=f"payment_summary_{member_id}.txt",
        mime="text/plain",
    )

# --- Payment plan recommendation ------------------------------------------
st.subheader("Payment plan")
plan = recommend_payment_plan(summary.outstanding)

if not plan["needed"]:
    st.success(plan["message"], icon="✅")
elif plan["pay_in_full"]:
    st.info(plan["message"], icon="💡")
    if st.button(f"💳 Pay ${summary.outstanding:,.2f} now"):
        st.toast("Payment flow coming soon.", icon="💳")
else:
    st.info(plan["message"], icon="💡")
    cols = st.columns(len(plan["options"]))
    for col, opt in zip(cols, plan["options"]):
        with col:
            with st.container(border=True):
                title = f"{opt.months} months"
                if opt.recommended:
                    title += "  ⭐"
                st.markdown(f"**{title}**")
                st.metric("Per month", f"${opt.monthly_payment:,.2f}")
                if st.button(
                    "Choose" + (" (recommended)" if opt.recommended else ""),
                    key=f"plan_{opt.months}",
                    type="primary" if opt.recommended else "secondary",
                ):
                    st.toast(
                        f"{opt.months}-month plan at ${opt.monthly_payment:,.2f}/mo "
                        "selected — setup coming soon.",
                        icon="🗓️",
                    )
    st.caption("All plans are interest-free. Amounts are estimates.")
