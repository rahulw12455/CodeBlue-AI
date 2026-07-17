"""Tests for authentication logic (offline)."""
from __future__ import annotations

from backend.services.auth_service import AuthService, hash_password, verify_password


def test_password_hash_and_verify_roundtrip():
    digest = hash_password("Health@123")
    assert verify_password("Health@123", digest)
    assert not verify_password("wrong", digest)


def test_authenticate_valid_member():
    result = AuthService().authenticate("jsmith", "Health@123")
    assert result is not None
    assert result.user.member_id == "MEM001"
    assert result.display_name == "John Smith"


def test_authenticate_wrong_password():
    assert AuthService().authenticate("jsmith", "nope") is None


def test_authenticate_unknown_user():
    assert AuthService().authenticate("ghost", "x") is None


def test_authenticate_blank_inputs():
    assert AuthService().authenticate("", "") is None
