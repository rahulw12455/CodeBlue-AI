"""Profile — member personal details and primary provider."""
from __future__ import annotations

import streamlit as st

from backend.repositories.healthcare_repository import HealthcareRepository
from utils.ui import page_header, require_member

member_id = require_member()
repo = HealthcareRepository()

page_header("Profile", "Your personal and contact information.", "👤")

member = repo.get_member(member_id)
if member is None:
    st.warning("Member record not found.")
    st.stop()

provider = repo.get_provider(member["primary_provider_id"])

with st.container(border=True):
    st.subheader(f"{member['first_name']} {member['last_name']}")
    st.caption(f"Member ID: {member['member_id']}  ·  Status: {member['member_status']}")

    with st.form("profile_form"):
        c1, c2 = st.columns(2)
        c1.text_input("First name", value=member["first_name"])
        c2.text_input("Last name", value=member["last_name"])
        c1.text_input("Date of birth", value=member["date_of_birth"])
        c2.text_input("Gender", value=member["gender"])
        c1.text_input("Email", value=member["email"])
        c2.text_input("Phone", value=member["phone"])
        st.text_input("Address", value=member["address"])
        a1, a2, a3 = st.columns(3)
        a1.text_input("City", value=member["city"])
        a2.text_input("State", value=member["state"])
        a3.text_input("ZIP", value=member["zip"])
        if st.form_submit_button("Save changes"):
            st.toast("Profile editing will be enabled soon.", icon="💾")

st.subheader("Primary care provider")
with st.container(border=True):
    if provider is None:
        st.info("No primary provider on file.")
    else:
        st.markdown(f"**Dr. {provider['first_name']} {provider['last_name']}**")
        st.caption(f"{provider['specialty']}  ·  {provider['clinic_name']}")
        st.caption(
            f"📍 {provider['city']}, {provider['state']}  ·  📞 {provider['phone']}"
        )
