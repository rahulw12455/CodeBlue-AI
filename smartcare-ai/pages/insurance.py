"""Insurance Management — member coverage overview as dashboard cards.

Data sources: members.csv (member-specific policy details) and
insurance_plans.csv (plan-level cost sharing). The primary care provider
name is resolved from providers.csv for display.
"""
from __future__ import annotations

import streamlit as st

from backend.repositories.healthcare_repository import HealthcareRepository
from utils.ui import PRIMARY, page_header, require_member, status_badge

member_id = require_member()
repo = HealthcareRepository()

page_header("Insurance", "Your coverage, benefits and cost sharing.", "🛡️")

member = repo.get_member(member_id)
if member is None:
    st.warning("Member record not found.")
    st.stop()

plan = repo.get_plan(member["plan_id"])
if plan is None:
    st.warning("No insurance plan is linked to this account.")
    st.stop()

provider = repo.get_provider(member["primary_provider_id"])
provider_name = (
    f"Dr. {provider['first_name']} {provider['last_name']}"
    if provider is not None
    else str(member["primary_provider_id"])
)
provider_specialty = provider["specialty"] if provider is not None else ""

member_name = f"{member['first_name']} {member['last_name']}"


def field(label: str, value: str) -> str:
    """Return HTML for a labelled field inside a card."""
    return (
        f'<div style="margin-bottom:0.6rem;">'
        f'<div style="font-size:0.75rem;color:#647380;text-transform:uppercase;'
        f'letter-spacing:0.04em;">{label}</div>'
        f'<div style="font-size:1.02rem;color:#1F2933;font-weight:600;">{value}</div>'
        f"</div>"
    )


# --- Identity + plan header card ------------------------------------------
with st.container(border=True):
    top = st.columns([3, 1])
    with top[0]:
        st.markdown(f"### {member_name}")
        st.caption(
            f"{plan['plan_name']}  ·  {plan['payer']}  ·  {plan['plan_type']} "
            f"({plan['metal_tier']} tier)"
        )
    with top[1]:
        st.markdown(
            f'<div style="text-align:right;">{status_badge(member["member_status"])}</div>',
            unsafe_allow_html=True,
        )

# --- Policy details card ---------------------------------------------------
with st.container(border=True):
    st.markdown("#### Policy details")
    cols = st.columns(3)
    cols[0].markdown(field("Member Name", member_name), unsafe_allow_html=True)
    cols[0].markdown(field("Insurance Plan", plan["plan_name"]), unsafe_allow_html=True)
    cols[1].markdown(field("Plan Type", plan["plan_type"]), unsafe_allow_html=True)
    cols[1].markdown(
        field("Policy Number", member["policy_number"]), unsafe_allow_html=True
    )
    cols[2].markdown(
        field("Coverage Start", member["coverage_start"]), unsafe_allow_html=True
    )
    cols[2].markdown(
        field("Coverage End", member["coverage_end"]), unsafe_allow_html=True
    )
    st.divider()
    bottom = st.columns(3)
    bottom[0].markdown(
        field("Primary Care Provider", f"{provider_name}"), unsafe_allow_html=True
    )
    if provider_specialty:
        bottom[0].caption(provider_specialty)
    bottom[1].markdown(field("Member ID", member["member_id"]), unsafe_allow_html=True)
    bottom[2].markdown(
        field("Status", member["member_status"]), unsafe_allow_html=True
    )

# --- Cost-sharing metric cards --------------------------------------------
st.markdown("#### Benefits & cost sharing")

deductible = float(plan["annual_deductible"])
remaining = float(member["deductible_remaining"])
met = max(deductible - remaining, 0.0)
progress = (met / deductible) if deductible > 0 else 0.0

r1 = st.columns(3)
with r1[0]:
    with st.container(border=True):
        st.metric("Annual Deductible", f"${deductible:,.0f}")
with r1[1]:
    with st.container(border=True):
        st.metric(
            "Remaining Deductible",
            f"${remaining:,.0f}",
            delta=f"-${met:,.0f} met",
            delta_color="inverse",
        )
        st.progress(min(progress, 1.0), text=f"{progress * 100:.0f}% of deductible met")
with r1[2]:
    with st.container(border=True):
        st.metric("Out-of-Pocket Maximum", f"${float(plan['out_of_pocket_max']):,.0f}")

r2 = st.columns(3)
with r2[0]:
    with st.container(border=True):
        st.metric("Coinsurance", f"{float(plan['coinsurance_rate']) * 100:.0f}%")
with r2[1]:
    with st.container(border=True):
        st.metric("Primary Care Copay", f"${float(plan['copay_primary']):,.0f}")
with r2[2]:
    with st.container(border=True):
        st.metric("Specialist Copay", f"${float(plan['copay_specialist']):,.0f}")

st.caption(
    "Deductible progress is based on your recorded remaining balance. "
    "Use the **Coverage Checker** to estimate the cost of a specific service."
)
