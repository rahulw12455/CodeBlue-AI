"""Home / dashboard overview (member-scoped).

Business logic unchanged — this page reads the member's plan, appointments,
bills and care instructions and surfaces them as summary cards plus lists.
"""
from __future__ import annotations

from datetime import date

import streamlit as st

from backend.repositories.healthcare_repository import HealthcareRepository
from utils.ui import empty_state, metric_card, page_header, require_member, status_badge

member_id = require_member()
repo = HealthcareRepository()

member = repo.get_member(member_id)
name = st.session_state.get("member_name", "Member")
first_name = name.split(" ")[0] if name else "Member"

page_header(f"Welcome back, {first_name}", "Here's your health snapshot.", "👋")

with st.spinner("Loading your dashboard…"):
    plan = repo.get_plan(member["plan_id"]) if member is not None else None
    appointments = repo.get_appointments(member_id)
    bills = repo.get_bills(member_id)
    care = repo.get_care_instructions(member_id)

# --- Derived values --------------------------------------------------------
today = date.today().isoformat()
upcoming = appointments[
    (appointments["status"] == "Scheduled") & (appointments["appointment_date"] >= today)
].sort_values(["appointment_date", "appointment_time"])

outstanding = 0.0
open_invoices = 0
if not bills.empty:
    unpaid = bills[bills["status"].str.lower() != "paid"]
    outstanding = float(unpaid["patient_responsibility"].sum())
    open_invoices = int(len(unpaid))

# --- Summary dashboard cards ----------------------------------------------
ACCENT_BLUE, ACCENT_TEAL = "#2E7DAF", "#16A38C"
ACCENT_AMBER, ACCENT_GREEN, ACCENT_PURPLE = "#B06000", "#137333", "#7C4DFF"

r1 = st.columns(3)
with r1[0]:
    metric_card(
        "🛡️", "Insurance Plan",
        plan["plan_name"] if plan is not None else "—",
        f"{plan['payer']} · {plan['plan_type']}" if plan is not None else "No plan on file",
        accent=ACCENT_BLUE,
    )
with r1[1]:
    if not upcoming.empty:
        nxt = upcoming.iloc[0]
        prov = repo.get_provider(nxt["provider_id"])
        who = f"Dr. {prov['last_name']}" if prov is not None else nxt["provider_id"]
        metric_card(
            "📅", "Upcoming Appointment", nxt["appointment_date"],
            f"{nxt['appointment_time']} · {who} · {nxt['appointment_type']}",
            accent=ACCENT_TEAL,
        )
    else:
        metric_card("📅", "Upcoming Appointment", "None",
                    "No visits scheduled", accent=ACCENT_TEAL)
with r1[2]:
    metric_card(
        "💳", "Outstanding Balance", f"${outstanding:,.2f}",
        f"{open_invoices} open invoice(s)" if outstanding > 0 else "All settled",
        accent=ACCENT_AMBER if outstanding > 0 else ACCENT_GREEN,
    )

st.write("")
r2 = st.columns(3)
with r2[0]:
    active = member is not None and str(member.get("member_status", "")).lower() == "active"
    metric_card(
        "✅", "Active Coverage", member.get("member_status", "—") if member is not None else "—",
        f"Through {member.get('coverage_end', 'N/A')}" if member is not None else "",
        accent=ACCENT_GREEN if active else "#5F6368",
    )
with r2[1]:
    if not care.empty:
        latest = care.iloc[0]
        metric_card(
            "📝", "Care Reminder", f"Next visit {latest['next_visit']}",
            str(latest["diagnosis"]), accent=ACCENT_PURPLE,
        )
    else:
        metric_card("📝", "Care Reminder", "None",
                    "No active care plan", accent=ACCENT_PURPLE)
with r2[2]:
    metric_card(
        "🩺", "Care Plans", str(len(care)),
        "On file" if not care.empty else "No plans yet", accent=ACCENT_BLUE,
    )

st.write("")

# --- Upcoming appointments + recent bills ---------------------------------
left, right = st.columns([1.3, 1])
with left:
    st.subheader("📅 Upcoming appointments")
    if upcoming.empty:
        empty_state("🗓️", "No upcoming appointments",
                    "Head to the Appointments page to book a visit.")
    else:
        for _, row in upcoming.head(4).iterrows():
            provider = repo.get_provider(row["provider_id"])
            provider_name = (
                f"Dr. {provider['last_name']} · {provider['specialty']}"
                if provider is not None
                else row["provider_id"]
            )
            with st.container(border=True):
                top = st.columns([3, 1])
                top[0].markdown(f"**{row['appointment_type']}** — {row['reason']}")
                top[1].markdown(status_badge(row["status"]), unsafe_allow_html=True)
                st.caption(
                    f"🗓️ {row['appointment_date']} at {row['appointment_time']}  ·  "
                    f"🩺 {provider_name}  ·  📍 {row['location']}"
                )

with right:
    st.subheader("🧾 Recent bills")
    if bills.empty:
        empty_state("🧾", "No billing activity",
                    "Your invoices will appear here.")
    else:
        recent = bills.sort_values("service_date", ascending=False).head(4)
        for _, row in recent.iterrows():
            with st.container(border=True):
                head = st.columns([3, 1])
                head[0].markdown(f"**{row['description']}**")
                head[1].markdown(status_badge(row["status"]), unsafe_allow_html=True)
                st.caption(
                    f"{row['service_date']}  ·  You owe "
                    f"${row['patient_responsibility']:,.2f}"
                )
