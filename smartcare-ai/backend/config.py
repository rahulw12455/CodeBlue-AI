"""Application configuration for SmartCare AI.

Centralizes paths and settings. This module is pure Python and must not
import Streamlit, keeping the backend framework-agnostic.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Project root = parent of the `backend` package.
BASE_DIR: Path = Path(__file__).resolve().parent.parent

# Load environment variables from the project-root .env (if present).
load_dotenv(dotenv_path=BASE_DIR / ".env")

DATA_DIR: Path = BASE_DIR / "data"

USERS_CSV: Path = DATA_DIR / "users.csv"
MEMBERS_CSV: Path = DATA_DIR / "members.csv"
INSURANCE_PLANS_CSV: Path = DATA_DIR / "insurance_plans.csv"
COVERAGE_RULES_CSV: Path = DATA_DIR / "coverage_rules.csv"
PROVIDERS_CSV: Path = DATA_DIR / "providers.csv"
APPOINTMENTS_CSV: Path = DATA_DIR / "appointments.csv"
BILLS_CSV: Path = DATA_DIR / "bills.csv"
CARE_INSTRUCTIONS_CSV: Path = DATA_DIR / "care_instructions.csv"

# Uploaded documents: metadata index + on-disk file storage.
DOCUMENTS_CSV: Path = DATA_DIR / "documents.csv"
DOCUMENTS_DIR: Path = DATA_DIR / "documents"

APP_TITLE: str = "SmartCare AI"
APP_TAGLINE: str = "Your health, simplified."

# --- Anthropic Claude API settings -----------------------------------------
# The API key is NEVER hardcoded — it is read from the environment (.env).
ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY")
MODEL_NAME: str = os.getenv("MODEL_NAME", "claude-opus-4-8")
MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "2048"))

# Logging verbosity (DEBUG | INFO | WARNING | ERROR).
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


def validate_anthropic_config() -> None:
    """Ensure the environment variables needed to call Claude are present.

    Raises ConfigError with a meaningful message listing what's missing.
    Called lazily (when the Claude client is first initialized) so the rest
    of the app works without an API key configured.
    """
    missing = []
    if not ANTHROPIC_API_KEY:
        missing.append("ANTHROPIC_API_KEY")
    if not MODEL_NAME:
        missing.append("MODEL_NAME")
    if missing:
        raise ConfigError(
            "Missing required environment variable(s): "
            + ", ".join(missing)
            + ". Copy .env.example to .env and set them."
        )
