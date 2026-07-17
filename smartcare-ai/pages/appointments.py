"""Appointment Management.

View, book, reschedule and cancel appointments, plus a full history.
All changes persist to appointments.csv via AppointmentRepository.
"""
from __future__ import annotations

from datetime import date, datetime

import streamlit as st

from backend.repositories.appointment_repository import AppointmentRepository
from backend.repositories.healthcare_repository import HealthcareRepository
from utils.ui import page_header, require_member, status_badge

member_id = require_member()
appts_repo = AppointmentRepository()
hc = HealthcareRepository()

page_header("Appointments", "View, book and manage your visits.", "📅")

# --- Shared lookups --------------------------------------------------------
providers = hc.get_all_providers()
provider_label_by_id = {
    p["provider_id"]: f"Dr. {p['first_name']} {p['last_name']} · {p['specialty']}"
    for _, p in providers.iterrows()
}
# Booking picker: label -> provider row (for id + clinic location)
booking_options = {
    f"Dr. {p['first_name']} {p['last_name']} — {p['specialty']} ({p['clinic_name']}, {p['city']})": p
    for _, p in providers.iterrows()
}

TIME_SLOTS = [f"{h:02d}:{m:02d}" for h in range(8, 17) for m in (0, 30)]
APPT_TYPES = ["Office Visit", "Follow-up", "Consultation", "Telehealth"]
TODAY = date.today()


def provider_name(pid: str) -> str:
    return provider_label_by_id.get(pid, pid)


def split_appointments():
    df = appts_repo.list_for_member(member_id)
    if df.empty:
        return df, df
    today_iso = TODAY.isoformat()
    is_upcoming = (df["status"] == "Scheduled") & (df["appointment_date"] >= today_iso)
    upcoming = df[is_upcoming].sort_values(["appointment_date", "appointment_time"])
    history = df[~is_upcoming].sort_values(
        ["appointment_date", "appointment_time"], ascending=False
    )
    return upcoming, history


upcoming, history = split_appointments()

# --- Summary metrics -------------------------------------------------------
all_df = appts_repo.list_for_member(member_id)
m1, m2, m3 = st.columns(3)
with m1:
    with st.container(border=True):
        st.metric("Upcoming", len(upcoming))
with m2:
    with st.container(border=True):
        st.metric("Completed", int((all_df["status"] == "Completed").sum()) if not all_df.empty else 0)
with m3:
    with st.container(border=True):
        st.metric("Cancelled", int((all_df["status"] == "Cancelled").sum()) if not all_df.empty else 0)

tab_view, tab_book, tab_history = st.tabs(
    [f"📋 My Appointments ({len(upcoming)})", "➕ Book", f"🕓 History ({len(history)})"]
)

# ==========================================================================
# VIEW + RESCHEDULE + CANCEL
# ==========================================================================
with tab_view:
    if upcoming.empty:
        st.info("You have no upcoming appointments. Use **Book** to schedule one.", icon="📅")
    else:
        for _, row in upcoming.iterrows():
            aid = row["appointment_id"]
            with st.container(border=True):
                head = st.columns([3, 1])
                head[0].markdown(f"**{row['appointment_type']}** — {row['reason']}")
                head[1].markdown(status_badge(row["status"]), unsafe_allow_html=True)
                st.caption(
                    f"🗓️ {row['appointment_date']} at {row['appointment_time']}  ·  "
                    f"🩺 {provider_name(row['provider_id'])}  ·  📍 {row['location']}"
                )

                actions = st.columns([1, 1, 4])
                # --- Reschedule (popover with a form) ---
                with actions[0].popover("Reschedule"):
                    with st.form(f"resched_{aid}"):
                        try:
                            cur_date = datetime.strptime(
                                row["appointment_date"], "%Y-%m-%d"
                            ).date()
                        except ValueError:
                            cur_date = TODAY
                        new_date = st.date_input(
                            "New date", value=max(cur_date, TODAY), min_value=TODAY
                        )
                        default_slot = (
                            TIME_SLOTS.index(row["appointment_time"])
                            if row["appointment_time"] in TIME_SLOTS
                            else 0
                        )
                        new_time = st.selectbox("New time", TIME_SLOTS, index=default_slot)
                        if st.form_submit_button("Confirm reschedule"):
                            appts_repo.reschedule(aid, new_date.isoformat(), new_time)
                            st.toast(f"{aid} rescheduled.", icon="✅")
                            st.rerun()
                # --- Cancel ---
                if actions[1].button("Cancel", key=f"cancel_{aid}"):
                    appts_repo.cancel(aid)
                    st.toast(f"{aid} cancelled.", icon="🗑️")
                    st.rerun()

# ==========================================================================
# BOOK
# ==========================================================================
with tab_book:
    st.subheader("Book a new appointment")
    if not booking_options:
        st.warning("No providers available to book with.")
    else:
        with st.form("book_form", clear_on_submit=True):
            provider_choice = st.selectbox("Provider", list(booking_options.keys()))
            c1, c2 = st.columns(2)
            appt_type = c1.selectbox("Appointment type", APPT_TYPES)
            appt_time = c2.selectbox("Time", TIME_SLOTS)
            appt_date = st.date_input("Date", value=TODAY, min_value=TODAY)
            reason = st.text_input("Reason for visit", placeholder="e.g. Annual check-up")
            submitted = st.form_submit_button("Book appointment")

        if submitted:
            if not reason.strip():
                st.error("Please provide a reason for the visit.")
            else:
                provider = booking_options[provider_choice]
                new_id = appts_repo.add(
                    member_id=member_id,
                    provider_id=provider["provider_id"],
                    appointment_date=appt_date.isoformat(),
                    appointment_time=appt_time,
                    appointment_type=appt_type,
                    reason=reason.strip(),
                    location=provider["clinic_name"],
                )
                st.success(
                    f"Appointment **{new_id}** booked with "
                    f"Dr. {provider['last_name']} on {appt_date.isoformat()} at {appt_time}."
                )
                st.toast("Appointment booked.", icon="✅")

# ==========================================================================
# HISTORY
# ==========================================================================
with tab_history:
    if history.empty:
        st.info("No past or cancelled appointments yet.", icon="🕓")
    else:
        display = history.copy()
        display["Provider"] = display["provider_id"].map(provider_name)
        display = display[
            [
                "appointment_date",
                "appointment_time",
                "appointment_type",
                "Provider",
                "reason",
                "status",
            ]
        ].rename(
            columns={
                "appointment_date": "Date",
                "appointment_time": "Time",
                "appointment_type": "Type",
                "reason": "Reason",
                "status": "Status",
            }
        )
        st.dataframe(display, hide_index=True, width="stretch")
