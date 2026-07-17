"""Shared UI helpers for SmartCare AI: theming, styling, and components.

Keeps look-and-feel consistent across pages. Streamlit-specific layer.
Theme (Light/Dark) is stored in st.session_state["theme"] and applied via
CSS variables so it persists across page navigation.
"""
from __future__ import annotations

from typing import Dict, Optional

import streamlit as st

# --- Theme palettes --------------------------------------------------------
THEMES: Dict[str, Dict[str, str]] = {
    "Light": {
        "bg": "#EEF2F6",
        "surface": "#FFFFFF",
        "ink": "#1F2933",
        "muted": "#647380",
        "primary": "#2E7DAF",
        "accent": "#16A38C",
        "border": "#E3E8EE",
        "sidebar": "#F7F9FC",
        "input_bg": "#FFFFFF",
        "shadow": "0 1px 3px rgba(16,24,40,0.06), 0 1px 2px rgba(16,24,40,0.10)",
    },
    "Dark": {
        "bg": "#0F1720",
        "surface": "#17212B",
        "ink": "#E6EDF3",
        "muted": "#9AA7B4",
        "primary": "#4BA3D3",
        "accent": "#2BC0A6",
        "border": "#243441",
        "sidebar": "#131C25",
        "input_bg": "#1B2735",
        "shadow": "0 1px 3px rgba(0,0,0,0.40), 0 1px 2px rgba(0,0,0,0.30)",
    },
}

# Convenience constants (light primary/accent) for callers that pass colors.
PRIMARY = THEMES["Light"]["primary"]
ACCENT = THEMES["Light"]["accent"]
INK = THEMES["Light"]["ink"]
MUTED = THEMES["Light"]["muted"]

# Status/priority pill colors (bg, fg) — tuned to read on light or dark.
_STATUS_COLORS = {
    "active": ("#E6F4EA", "#137333"),
    "completed": ("#E6F4EA", "#137333"),
    "paid": ("#E6F4EA", "#137333"),
    "covered": ("#E6F4EA", "#137333"),
    "not covered": ("#FDE8E8", "#B3261E"),
    "in-network": ("#E6F4EA", "#137333"),
    "out-of-network": ("#FDE8E8", "#B3261E"),
    "scheduled": ("#E3F0FA", "#1A5F8B"),
    "pending": ("#FEF3E0", "#B06000"),
    "denied": ("#FDE8E8", "#B3261E"),
    "cancelled": ("#F1F3F4", "#5F6368"),
    "inactive": ("#F1F3F4", "#5F6368"),
    "high": ("#FDE8E8", "#B3261E"),
    "medium": ("#FEF3E0", "#B06000"),
    "low": ("#E6F4EA", "#137333"),
}

THEME_KEY = "theme"


def get_theme() -> str:
    """Return the active theme name ('Light' or 'Dark')."""
    theme = st.session_state.get(THEME_KEY, "Light")
    return theme if theme in THEMES else "Light"


def apply_base_style() -> None:
    """Inject global, theme-aware CSS for a clean, modern healthcare look."""
    t = THEMES[get_theme()]
    st.markdown(
        f"""
        <style>
        :root {{
            --sc-bg: {t['bg']}; --sc-surface: {t['surface']}; --sc-ink: {t['ink']};
            --sc-muted: {t['muted']}; --sc-primary: {t['primary']};
            --sc-accent: {t['accent']}; --sc-border: {t['border']};
            --sc-shadow: {t['shadow']};
        }}

        /* App surface + typography */
        .stApp {{ background-color: {t['bg']}; color: {t['ink']}; }}
        .block-container {{ padding-top: 1.4rem; padding-bottom: 1rem; max-width: 1200px; }}
        html, body, [class*="st-"], .stMarkdown, p, span, label, li {{ color: {t['ink']}; }}
        h1, h2, h3, h4 {{ color: {t['ink']}; font-weight: 700; letter-spacing: -0.01em; }}
        a {{ color: {t['primary']}; }}

        /* Hide default Streamlit chrome */
        #MainMenu {{ visibility: hidden; }}
        footer {{ visibility: hidden; }}

        /* Sidebar */
        section[data-testid="stSidebar"] {{
            background-color: {t['sidebar']}; border-right: 1px solid {t['border']};
        }}
        section[data-testid="stSidebar"] .stButton button {{
            width: 100%; border-radius: 10px; font-weight: 600;
        }}

        /* Inputs adapt to theme */
        [data-baseweb="input"] input, [data-baseweb="textarea"] textarea,
        [data-baseweb="select"] div {{ color: {t['ink']}; }}
        [data-baseweb="input"], [data-baseweb="textarea"] {{
            background-color: {t['input_bg']};
        }}

        /* Bordered containers → soft cards */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background: {t['surface']}; border: 1px solid {t['border']} !important;
            border-radius: 14px; box-shadow: {t['shadow']};
        }}

        /* Native metrics */
        div[data-testid="stMetricValue"] {{ color: {t['primary']}; font-weight: 700; }}
        div[data-testid="stMetricLabel"] {{ color: {t['muted']}; }}

        /* Status badge */
        .sc-badge {{
            display: inline-block; padding: 2px 12px; border-radius: 999px;
            font-size: 0.78rem; font-weight: 600; line-height: 1.7;
        }}

        /* Breadcrumb + page header */
        .sc-crumb {{ color: {t['muted']}; font-size: 0.8rem; margin-bottom: 2px; }}
        .sc-header {{ margin-bottom: 0.3rem; }}
        .sc-header .sc-title {{ font-size: 1.7rem; font-weight: 800; color: {t['ink']}; margin: 0; }}
        .sc-header .sc-subtitle {{ color: {t['muted']}; font-size: 0.95rem; margin-top: 2px; }}

        /* Application header banner (company + product) */
        .sc-apphdr {{
            display: flex; align-items: center; gap: 18px;
            background: linear-gradient(120deg, {t['primary']} 0%, {t['accent']} 100%);
            color: #fff; padding: 16px 22px; border-radius: 16px;
            box-shadow: 0 6px 18px rgba(16,24,40,0.18); margin-bottom: 1.1rem;
        }}
        .sc-apphdr-logo {{ background:#fff; padding:8px 12px; border-radius:10px; display:flex; }}
        .sc-apphdr-divider {{ width:1px; align-self:stretch; background:rgba(255,255,255,0.35); }}
        .sc-apphdr-title {{ font-size: 1.5rem; font-weight: 800; color:#fff; line-height:1.1; }}
        .sc-apphdr-title span {{ filter: grayscale(0); }}
        .sc-apphdr-tag {{ font-size: 0.92rem; color: rgba(255,255,255,0.92); margin-top:2px; }}
        .sc-apphdr-powered {{ font-size: 0.74rem; color: rgba(255,255,255,0.78); margin-top:3px;
            text-transform: uppercase; letter-spacing: 0.06em; }}

        /* Sidebar brand */
        .sc-sidebrand {{ padding: 0.2rem 0 0.6rem 0; }}
        .sc-sidebrand-logo {{ background:#fff; padding:6px 10px; border-radius:8px;
            display:inline-flex; box-shadow: {t['shadow']}; }}
        .sc-sidebrand-name {{ font-size: 1.2rem; font-weight: 800; color: {t['primary']}; margin-top:8px; }}
        .sc-sidebrand-tag {{ font-size: 0.72rem; color: {t['muted']}; }}

        /* Sidebar user card */
        .sc-usercard {{
            display:flex; align-items:center; gap:10px; background:{t['surface']};
            border:1px solid {t['border']}; border-radius:12px; padding:10px 12px;
            box-shadow: {t['shadow']}; margin: 6px 0 4px 0;
        }}
        .sc-avatar {{ width:38px; height:38px; border-radius:50%; flex:0 0 38px;
            background: linear-gradient(135deg, {t['primary']}, {t['accent']});
            color:#fff; font-weight:700; display:flex; align-items:center; justify-content:center; }}
        .sc-usercard-name {{ font-weight:700; color:{t['ink']}; font-size:0.95rem; line-height:1.1; }}
        .sc-usercard-role {{ font-size:0.75rem; color:{t['muted']}; }}
        .sc-planchip {{ display:inline-block; margin-top:2px; font-size:0.72rem; font-weight:600;
            color:{t['primary']}; background:rgba(46,125,175,0.12); padding:2px 8px; border-radius:999px; }}

        /* Metric / dashboard card */
        .sc-card {{
            background:{t['surface']}; border:1px solid {t['border']}; border-radius:14px;
            padding:16px 16px 14px 16px; box-shadow: {t['shadow']}; height:100%;
            border-top: 3px solid var(--sc-card-accent, {t['primary']});
        }}
        .sc-card-icon {{ font-size:1.4rem; }}
        .sc-card-title {{ font-size:0.78rem; color:{t['muted']}; text-transform:uppercase;
            letter-spacing:0.04em; margin-top:6px; }}
        .sc-card-value {{ font-size:1.35rem; font-weight:800; color:{t['ink']}; margin-top:2px; line-height:1.2; }}
        .sc-card-desc {{ font-size:0.8rem; color:{t['muted']}; margin-top:4px; }}

        /* Empty state */
        .sc-empty {{ text-align:center; padding:32px 16px; color:{t['muted']}; }}
        .sc-empty-icon {{ font-size:2.6rem; }}
        .sc-empty-title {{ font-weight:700; color:{t['ink']}; margin-top:6px; }}

        /* Footer */
        .sc-footer {{ text-align:center; color:{t['muted']}; font-size:0.8rem; margin-top:1.4rem; }}
        .sc-footer hr {{ border:none; border-top:1px solid {t['border']}; margin:0 0 10px 0; }}
        .sc-footer-title {{ font-weight:800; color:{t['primary']}; font-size:0.95rem; }}
        .sc-logo-fallback {{ font-weight:800; color:{t['primary']}; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def hide_sidebar() -> None:
    """Hide the sidebar entirely (used before login)."""
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"] { display: none !important; }
        div[data-testid="stSidebarCollapsedControl"] { display: none !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def theme_toggle() -> None:
    """Render the Light/Dark theme switcher in the sidebar."""
    st.radio(
        "Theme",
        options=["Light", "Dark"],
        index=0 if get_theme() == "Light" else 1,
        horizontal=True,
        key=THEME_KEY,
        help="Switch between light and dark appearance.",
    )


def page_header(
    title: str,
    subtitle: Optional[str] = None,
    icon: str = "",
    breadcrumb: str = "Home",
) -> None:
    """Render a consistent page header with breadcrumb and title."""
    prefix = f"{icon} " if icon else ""
    crumb = (
        f'<div class="sc-crumb">🏠 {breadcrumb} › {title}</div>'
        if breadcrumb
        else ""
    )
    sub = f'<div class="sc-subtitle">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="sc-header">{crumb}'
        f'<p class="sc-title">{prefix}{title}</p>{sub}</div>',
        unsafe_allow_html=True,
    )
    st.divider()


def status_badge(value: Optional[str]) -> str:
    """Return an HTML pill for a status/priority value."""
    text = str(value or "—").strip()
    bg, fg = _STATUS_COLORS.get(text.lower(), ("#F1F3F4", "#5F6368"))
    return f'<span class="sc-badge" style="background:{bg};color:{fg};">{text}</span>'


def metric_card(
    icon: str,
    title: str,
    value: str,
    description: str = "",
    accent: Optional[str] = None,
) -> None:
    """Render a dashboard summary card (icon, title, value, description)."""
    accent = accent or THEMES[get_theme()]["primary"]
    desc = f'<div class="sc-card-desc">{description}</div>' if description else ""
    st.markdown(
        f'<div class="sc-card" style="--sc-card-accent:{accent};">'
        f'<div class="sc-card-icon">{icon}</div>'
        f'<div class="sc-card-title">{title}</div>'
        f'<div class="sc-card-value">{value}</div>'
        f"{desc}</div>",
        unsafe_allow_html=True,
    )


def empty_state(icon: str, title: str, message: str) -> None:
    """Render a friendly empty-state block instead of a blank area."""
    st.markdown(
        f'<div class="sc-empty"><div class="sc-empty-icon">{icon}</div>'
        f'<div class="sc-empty-title">{title}</div>'
        f'<div>{message}</div></div>',
        unsafe_allow_html=True,
    )


def require_member() -> str:
    """Return the session member_id, or show a notice and halt the page.

    Data pages are member-centric; provider/admin accounts have no member
    record, so we stop gracefully instead of erroring.
    """
    member_id = st.session_state.get("member_id")
    if not member_id:
        st.info(
            "This section is available for member accounts. "
            "Sign in as a member (e.g. `jsmith`) to view personal health data.",
            icon="ℹ️",
        )
        st.stop()
    return member_id
