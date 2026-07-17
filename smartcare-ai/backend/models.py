"""Domain models for SmartCare AI."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class User:
    """An authenticated application user.

    A user may be linked to a member (patient), a provider, or neither
    (e.g. admin / billing staff), depending on `role`.
    """

    user_id: str
    username: str
    email: str
    role: str
    member_id: Optional[str]
    provider_id: Optional[str]
    password_hash: str
    status: str

    @property
    def is_active(self) -> bool:
        return self.status.strip().lower() == "active"

    @property
    def is_member(self) -> bool:
        return self.role.strip().lower() == "member" and bool(self.member_id)
