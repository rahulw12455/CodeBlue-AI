"""Authentication service for SmartCare AI.

Encapsulates the login business rules: password hashing/verification and
account-status checks. Framework-agnostic (no Streamlit).

NOTE: Passwords are stored as unsalted SHA-256 hashes for this sample
project. A production system should use a slow, salted KDF such as
bcrypt, scrypt, or Argon2 (e.g. via `passlib`).
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import Optional

from backend.models import User
from backend.repositories.member_repository import MemberRepository
from backend.repositories.user_repository import UserRepository


@dataclass(frozen=True)
class AuthenticatedUser:
    """Result of a successful authentication."""

    user: User
    display_name: str


def hash_password(password: str) -> str:
    """Return the SHA-256 hex digest of a password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    """Constant-time comparison of a candidate password against a hash."""
    return hmac.compare_digest(hash_password(password), password_hash or "")


class AuthService:
    """Authenticates users against the user repository."""

    def __init__(
        self,
        user_repository: Optional[UserRepository] = None,
        member_repository: Optional[MemberRepository] = None,
    ) -> None:
        self._users = user_repository or UserRepository()
        self._members = member_repository or MemberRepository()

    def authenticate(self, username: str, password: str) -> Optional[AuthenticatedUser]:
        """Validate credentials.

        Returns an AuthenticatedUser on success, or None if the username is
        unknown, the account is inactive, or the password is wrong.
        """
        if not username or not password:
            return None

        user = self._users.get_by_username(username)
        if user is None or not user.is_active:
            return None

        if not verify_password(password, user.password_hash):
            return None

        display_name = (
            self._members.get_full_name(user.member_id) or user.username
        )
        return AuthenticatedUser(user=user, display_name=display_name)
