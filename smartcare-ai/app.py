"""SmartCare AI — Streamlit application entry point.

Run with: streamlit run app.py

Responsibilities:
  * Configure the page, logging, and inject the theme-aware CSS.
  * Gate the app behind authentication (sidebar hidden + login card when
    signed out; full navigation once authenticated).
  * Compose the sidebar (brand, user, plan, theme toggle, nav, logout) and
    the global header/footer via the reusable branding components.
"""
from __future__ import annotations

import streamlit as st

from backend.config import APP_TITLE
from backend.repositories.healthcare_repository import HealthcareRepository
from utils.auth import init_session, is_authenticated, login, logout
from utils.branding import (
    render_app_header,
    render_footer,
    render_sidebar_brand,
)
from utils.logging_config import configure_logging
from utils.ui import apply_base_style, hide_sidebar, theme_toggle
from utils.validation import is_non_empty

# Configure logging once, as early as possible.
configure_logging()


def _member_plan_name() -> str | None:
    """Best-effort insurance plan name for the sidebar (None if N/A)."""
    member_id = st.session_state.get("member_id")
    if not member_id:
        return None
    hc = HealthcareRepository()
    member = hc.get_member(member_id)
    if member is None:
        return None
    plan = hc.get_plan(member.get("plan_id"))
    return plan["plan_name"] if plan is not None else None


def _render_login() -> None:
    """Pre-login screen: branding + tagline + login form only (no sidebar)."""
    hide_sidebar()
    render_app_header()

    _, center, _ = st.columns([1, 1.5, 1])
    with center:
        with st.container(border=True):
            st.subheader("🔐 Sign in")
            st.caption("Access your SmartCare AI health portal.")
            with st.form("login_form"):
                username = st.text_input(
                    "Username", placeholder="e.g. jsmith", autocomplete="username"
                )
                password = st.text_input(
                    "Password", type="password", placeholder="Your password"
                )
                submitted = st.form_submit_button("Sign in", width="stretch")

            if submitted:
                if not (is_non_empty(username) and is_non_empty(password)):
                    st.warning("Please enter both your username and password.")
                elif login(username, password):
                    st.session_state["_just_logged_in"] = True
                    st.rerun()
                else:
                    st.error("Invalid credentials or inactive account.")
            st.caption("Demo: username `jsmith` · password `Health@123`")


def _build_navigation():
    """Define the sidebar navigation in the requested order (icons per item)."""
    pages = [
        st.Page("pages/home.py", title="Home", icon=":material/home:", default=True),
        st.Page("pages/insurance.py", title="Insurance", icon=":material/shield:"),
        st.Page("pages/coverage_checker.py", title="Coverage Checker", icon=":material/fact_check:"),
        st.Page("pages/provider_search.py", title="Provider Search", icon=":material/person_search:"),
        st.Page("pages/appointments.py", title="Appointments", icon=":material/calendar_month:"),
        st.Page("pages/billing.py", title="Billing", icon=":material/receipt_long:"),
        st.Page("pages/care_instructions.py", title="Care Instructions", icon=":material/clinical_notes:"),
        st.Page("pages/documents.py", title="Documents", icon=":material/folder:"),
        st.Page("pages/ai_assistant.py", title="AI Assistant", icon=":material/smart_toy:"),
        st.Page("pages/profile.py", title="Profile", icon=":material/person:"),
    ]
    return st.navigation(pages)


def _render_sidebar_top() -> None:
    """Brand, user card, plan chip, and theme toggle (above the nav menu)."""
    with st.sidebar:
        render_sidebar_brand()

        name = st.session_state.get("member_name") or st.session_state.get(
            "username", "User"
        )
        role = (st.session_state.get("role") or "").title()
        initial = (name or "U").strip()[0].upper()
        plan_name = _member_plan_name()
        plan_html = (
            f'<span class="sc-planchip">🛡️ {plan_name}</span>' if plan_name else ""
        )
        st.markdown(
            f'<div class="sc-usercard">'
            f'<div class="sc-avatar">{initial}</div>'
            f'<div><div class="sc-usercard-name">{name}</div>'
            f'<div class="sc-usercard-role">{role}</div>{plan_html}</div></div>',
            unsafe_allow_html=True,
        )

        theme_toggle()
        st.divider()


def _render_sidebar_bottom() -> None:
    """Logout control pinned below the navigation menu."""
    with st.sidebar:
        st.divider()
        if st.button("🚪  Logout", key="logout_btn"):
            logout()
            st.rerun()


def main() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_base_style()
    init_session()

    if not is_authenticated():
        _render_login()
        return

    # Sidebar: brand + user + theme (top), nav menu (middle), logout (bottom).
    _render_sidebar_top()
    page = _build_navigation()
    _render_sidebar_bottom()

    # Main area: global header, page content, footer.
    render_app_header()
    if st.session_state.pop("_just_logged_in", False):
        st.toast(f"Welcome back, {st.session_state.get('member_name', 'there')}!", icon="👋")
    page.run()
    render_footer()


if __name__ == "__main__":
    main()
