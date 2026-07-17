"""Reusable input-validation helpers.

Small, dependency-free validators used across the UI layer to keep user
input sane before it reaches services or the Claude API.
"""
from __future__ import annotations

import re

# Max length for a single chat message sent to the assistant (guards against
# accidental huge pastes inflating token usage).
MAX_MESSAGE_CHARS = 4000

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_non_empty(value: str | None) -> bool:
    """True if `value` is a non-blank string."""
    return bool(value and value.strip())


def is_valid_email(value: str | None) -> bool:
    """Lightweight email format check."""
    return bool(value and _EMAIL_RE.match(value.strip()))


def clean_message(value: str | None) -> str:
    """Trim a chat message and enforce a maximum length.

    Returns an empty string for blank input; truncates overly long input.
    """
    if not value:
        return ""
    text = value.strip()
    if len(text) > MAX_MESSAGE_CHARS:
        text = text[:MAX_MESSAGE_CHARS]
    return text
