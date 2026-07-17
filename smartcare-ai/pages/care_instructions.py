"""Care Instructions — structured care plan from care_instructions.csv.

Displays, per care plan: diagnosis, medications, dosage, precautions,
diet, exercise, next visit and doctor's notes.
"""
from __future__ import annotations

import streamlit as st

from backend.repositories.healthcare_repository import HealthcareRepository
from utils.ui import page_header, require_member

member_id = require_member()
hc = HealthcareRepository()

page_header("Care Instructions", "Your personalized care plan.", "📝")

plans = hc.get_care_instructions(member_id)
if plans.empty:
    st.info("No care instructions have been assigned yet.", icon="📝")
    st.stop()

# --- Choose a care plan (most recent first) --------------------------------
labels = {
    f"{row['instruction_date']} — {row['diagnosis']}": idx
    for idx, row in plans.iterrows()
}
if len(labels) > 1:
    chosen = st.selectbox(f"Select a care plan ({len(labels)} on file)", list(labels.keys()))
    plan = plans.loc[labels[chosen]]
else:
    plan = plans.iloc[0]

provider = hc.get_provider(plan["provider_id"])
provider_name = (
    f"Dr. {provider['first_name']} {provider['last_name']} · {provider['specialty']}"
    if provider is not None
    else str(plan["provider_id"])
)


def info_card(icon: str, label: str, value: str) -> None:
    """Render a labelled care-plan field inside a bordered card."""
    with st.container(border=True):
        st.markdown(
            f'<div style="font-size:0.75rem;color:#647380;text-transform:uppercase;'
            f'letter-spacing:0.04em;">{icon} {label}</div>'
            f'<div style="font-size:1.02rem;color:#1F2933;margin-top:2px;">{value}</div>',
            unsafe_allow_html=True,
        )


# --- Diagnosis header ------------------------------------------------------
with st.container(border=True):
    head = st.columns([3, 1])
    with head[0]:
        st.markdown("###### 🩺 DIAGNOSIS")
        st.markdown(f"### {plan['diagnosis']}")
        st.caption(f"{provider_name}  ·  Issued {plan['instruction_date']}")
    with head[1]:
        st.markdown(
            f'<div style="text-align:right;font-size:0.75rem;color:#647380;'
            f'text-transform:uppercase;">📅 Next Visit</div>'
            f'<div style="text-align:right;font-size:1.1rem;font-weight:700;'
            f'color:#2E7DAF;">{plan["next_visit"]}</div>',
            unsafe_allow_html=True,
        )

# --- Medications + Dosage --------------------------------------------------
c1, c2 = st.columns(2)
with c1:
    info_card("💊", "Medications", plan["medications"])
with c2:
    info_card("🧪", "Dosage", plan["dosage"])

# --- Precautions -----------------------------------------------------------
info_card("⚠️", "Precautions", plan["precautions"])

# --- Diet + Exercise -------------------------------------------------------
d1, d2 = st.columns(2)
with d1:
    info_card("🥗", "Diet", plan["diet"])
with d2:
    info_card("🏃", "Exercise", plan["exercise"])

# --- Next Visit + Doctor Notes --------------------------------------------
info_card("📅", "Next Visit", plan["next_visit"])
info_card("📝", "Doctor's Notes", plan["doctor_notes"])
