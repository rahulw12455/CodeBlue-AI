"""Provider Search — find in-network doctors by specialty, hospital, city or plan.

Returns, per provider: name, specialty, hospital, network status (relative
to the selected/member plan), rating and available appointment slots.
"""
from __future__ import annotations

import streamlit as st

from backend.repositories.healthcare_repository import HealthcareRepository
from utils.ui import page_header, status_badge

repo = HealthcareRepository()

page_header("Provider Search", "Find a doctor that fits your needs.", "🔍")

providers = repo.get_all_providers()
if providers.empty:
    st.error("The provider directory is unavailable.")
    st.stop()

plans = repo.get_all_plans()
plan_name_by_id = dict(zip(plans["plan_id"], plans["plan_name"])) if not plans.empty else {}
plan_id_by_name = {v: k for k, v in plan_name_by_id.items()}

# Default the plan filter to the logged-in member's plan (if any).
member = repo.get_member(st.session_state.get("member_id"))
member_plan_id = member["plan_id"] if member is not None else None


def stars(rating: float) -> str:
    full = int(rating)
    half = 1 if rating - full >= 0.5 else 0
    return "★" * full + ("½" if half else "") + "☆" * (5 - full - half)


# --- Filters ---------------------------------------------------------------
with st.container(border=True):
    f1, f2, f3, f4 = st.columns(4)
    specialty = f1.selectbox(
        "Specialty", ["All"] + sorted(providers["specialty"].unique().tolist())
    )
    hospital = f2.selectbox(
        "Hospital", ["All"] + sorted(providers["clinic_name"].unique().tolist())
    )
    city = f3.selectbox(
        "City", ["All"] + sorted(providers["city"].unique().tolist())
    )
    plan_options = ["All"] + list(plan_name_by_id.values())
    plan_choice = f4.selectbox("Insurance Plan", plan_options)
    if member_plan_id in plan_name_by_id:
        st.caption(
            f"Network status shown for your plan: **{plan_name_by_id[member_plan_id]}** "
            "(select a plan above to override)."
        )

plan_id = plan_id_by_name.get(plan_choice) if plan_choice != "All" else None

# Network status is judged against the selected plan, or the member's plan.
reference_plan_id = plan_id or member_plan_id

results = repo.search_providers(
    specialty=specialty, hospital=hospital, city=city, plan_id=plan_id
)

# --- Sort ------------------------------------------------------------------
top = st.columns([2, 1])
top[0].markdown(f"**{len(results)}** provider(s) found")
sort_by = top[1].selectbox(
    "Sort by", ["Rating (high → low)", "Soonest availability", "Name"]
)

if not results.empty:
    results = results.assign(
        _rating=results["rating"].astype(float),
        _slots=results["available_slots"].astype(int),
    )
    if sort_by == "Rating (high → low)":
        results = results.sort_values("_rating", ascending=False)
    elif sort_by == "Soonest availability":
        results = results.sort_values(["next_available", "_slots"], ascending=[True, False])
    else:
        results = results.sort_values(["last_name", "first_name"])

st.divider()

if results.empty:
    st.warning("No providers match your filters. Try broadening your search.", icon="🔎")
    st.stop()

# --- Result cards ----------------------------------------------------------
for _, p in results.iterrows():
    with st.container(border=True):
        head = st.columns([3, 1])
        with head[0]:
            st.markdown(f"### Dr. {p['first_name']} {p['last_name']}")
            st.caption(f"{p['specialty']}  ·  {p['clinic_name']}  ·  {p['city']}, {p['state']}")
        with head[1]:
            if reference_plan_id:
                in_network = reference_plan_id in str(p["accepted_plans"]).split(";")
                badge = status_badge("In-Network" if in_network else "Out-of-Network")
            else:
                badge = status_badge("—")
            st.markdown(
                f'<div style="text-align:right;">{badge}</div>', unsafe_allow_html=True
            )

        rating = float(p["rating"])
        slots = int(p["available_slots"])
        m = st.columns(3)
        m[0].markdown(f"**Rating**  \n{stars(rating)}  {rating:.1f}/5.0")
        if slots > 0:
            m[1].markdown(
                f"**Available Slots**  \n🟢 {slots} open  ·  next {p['next_available']}"
            )
        else:
            m[1].markdown("**Available Slots**  \n🔴 No open slots")
        accepting = str(p["accepting_new_patients"]).strip().lower() == "yes"
        m[2].markdown(
            f"**New Patients**  \n{'✅ Accepting' if accepting else '⛔ Not accepting'}"
        )

        actions = st.columns([1, 1, 4])
        if actions[0].button("Book", key=f"book_{p['provider_id']}", disabled=(slots == 0)):
            st.toast(f"Booking with Dr. {p['last_name']} — coming soon.", icon="🗓️")
        if actions[1].button("Details", key=f"det_{p['provider_id']}"):
            st.toast(f"📞 {p['phone']}  ·  ✉️ {p['email']}", icon="ℹ️")
