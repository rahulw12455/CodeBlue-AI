"""Streamlit authentication layer for SmartCare AI.

Bridges the framework-agnostic `AuthService` with Streamlit's
`st.session_state`, and provides UI helpers (login form, logout button)
plus a route guard for protected pages.
"""
from __future__ import annotations

import streamlit as st

from backend.services.auth_service import AuthService

# Session-state keys (single source of truth).
KEY_LOGGED_IN = "logged_in"
KEY_PATIENT_ID = "patient_id"
KEY_MEMBER_ID = "member_id"
KEY_MEMBER_NAME = "member_name"
KEY_USERNAME = "username"
KEY_ROLE = "role"

_auth_service = AuthService()


def init_session() -> None:
    """Ensure all auth keys exist in session state with safe defaults."""
    defaults = {
        KEY_LOGGED_IN: False,
        KEY_PATIENT_ID: None,
        KEY_MEMBER_ID: None,
        KEY_MEMBER_NAME: None,
        KEY_USERNAME: None,
        KEY_ROLE: None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def is_authenticated() -> bool:
    return bool(st.session_state.get(KEY_LOGGED_IN, False))


def login(username: str, password: str) -> bool:
    """Attempt login; populate session state on success. Returns success."""
    result = _auth_service.authenticate(username, password)
    if result is None:
        return False

    user = result.user
    # For members, patient_id == member_id (our patient identifier).
    st.session_state[KEY_LOGGED_IN] = True
    st.session_state[KEY_MEMBER_ID] = user.member_id
    st.session_state[KEY_PATIENT_ID] = user.member_id
    st.session_state[KEY_MEMBER_NAME] = result.display_name
    st.session_state[KEY_USERNAME] = user.username
    st.session_state[KEY_ROLE] = user.role
    return True


def logout() -> None:
    """Clear the session and return the user to an unauthenticated state."""
    for key in (
        KEY_LOGGED_IN,
        KEY_PATIENT_ID,
        KEY_MEMBER_ID,
        KEY_MEMBER_NAME,
        KEY_USERNAME,
        KEY_ROLE,
    ):
        st.session_state.pop(key, None)
    init_session()


def render_login_form() -> None:
    """Render the login form. On success, reruns into the authenticated app."""
    st.subheader("Sign in")
    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")

    if submitted:
        if login(username, password):
            st.success(f"Welcome, {st.session_state[KEY_MEMBER_NAME]}!")
            st.rerun()
        else:
            st.error("Invalid username or password, or account is inactive.")


def render_logout_button() -> None:
    """Render a sidebar logout control with the current user's identity."""
    with st.sidebar:
        name = st.session_state.get(KEY_MEMBER_NAME) or st.session_state.get(
            KEY_USERNAME
        )
        st.markdown(f"**Signed in as:** {name}")
        if st.button("Logout"):
            logout()
            st.rerun()


def require_login() -> None:
    """Guard for protected pages: stop rendering if not authenticated.

    Call this at the top of every page in `pages/`.
    """
    init_session()
    if not is_authenticated():
        st.warning("Please log in to access this page.")
        st.stop()
    render_logout_button()
