"""Tests for input-validation helpers (offline)."""
from __future__ import annotations

from utils.validation import (
    MAX_MESSAGE_CHARS,
    clean_message,
    is_non_empty,
    is_valid_email,
)


def test_is_non_empty():
    assert is_non_empty("hi")
    assert not is_non_empty("   ")
    assert not is_non_empty(None)


def test_is_valid_email():
    assert is_valid_email("a@b.com")
    assert not is_valid_email("nope")
    assert not is_valid_email(None)


def test_clean_message_trims_and_caps():
    assert clean_message("  hello  ") == "hello"
    assert clean_message(None) == ""
    assert len(clean_message("x" * (MAX_MESSAGE_CHARS + 100))) == MAX_MESSAGE_CHARS
