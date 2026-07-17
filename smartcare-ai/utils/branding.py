"""Reusable branding for SmartCare AI — single source of truth.

Owns the company logo, product name/tagline, and the composed header,
sidebar brand, and footer. Pages and app.py call these helpers so branding
is maintained from one place. To use a different company logo, replace
`assets/<logo>` and update `COMPANY_LOGO_FILE`.

Styling for the classes used here lives in `utils.ui.apply_base_style`.
"""
from __future__ import annotations

import base64
import functools
from pathlib import Path

import streamlit as st

from backend.config import BASE_DIR

# --- Brand constants (edit here only) --------------------------------------
COMPANY_NAME = "CitiusTech"
COMPANY_LOGO_FILE = "citiustech_logo.svg"
APP_NAME = "SmartCare AI"
APP_TAGLINE = "Intelligent Insurance & Patient Assistant"
POWERED_BY = "Powered by Claude AI"
APP_VERSION = "1.0"

_ASSETS_DIR = BASE_DIR / "assets"


@functools.lru_cache(maxsize=4)
def _logo_data_uri(filename: str = COMPANY_LOGO_FILE) -> str:
    """Return a base64 data URI for the company logo (cached).

    Supports .svg / .png / .jpg so the official logo can be dropped in.
    Returns an empty string if the file is missing (branding degrades to
    text only rather than erroring).
    """
    path = _ASSETS_DIR / filename
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return ""
    ext = path.suffix.lower()
    mime = {
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
    }.get(ext, "image/svg+xml")
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def company_logo_img(height: str = "34px", alt: str = COMPANY_NAME) -> str:
    """Return an <img> tag for the company logo (empty string if missing)."""
    uri = _logo_data_uri()
    if not uri:
        return f'<span class="sc-logo-fallback">{COMPANY_NAME}</span>'
    return f'<img src="{uri}" alt="{alt}" style="height:{height};width:auto;display:block;" />'


def render_app_header() -> None:
    """Render the composed application header banner (company + product)."""
    st.markdown(
        f"""
        <div class="sc-apphdr">
          <div class="sc-apphdr-logo">{company_logo_img(height="30px")}</div>
          <div class="sc-apphdr-divider"></div>
          <div class="sc-apphdr-text">
            <div class="sc-apphdr-title">{APP_NAME} <span>🏥</span></div>
            <div class="sc-apphdr-tag">{APP_TAGLINE}</div>
            <div class="sc-apphdr-powered">{POWERED_BY}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    """Render company logo + product name at the top of the sidebar."""
    st.markdown(
        f"""
        <div class="sc-sidebrand">
          <div class="sc-sidebrand-logo">{company_logo_img(height="26px")}</div>
          <div class="sc-sidebrand-name">{APP_NAME} <span>🏥</span></div>
          <div class="sc-sidebrand-tag">{APP_TAGLINE}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Render the reusable application footer."""
    st.markdown(
        f"""
        <div class="sc-footer">
          <hr/>
          <div class="sc-footer-title">{APP_NAME}</div>
          <div>{POWERED_BY}</div>
          <div>Developed for {COMPANY_NAME}</div>
          <div>Version {APP_VERSION} · Hackathon Project</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
