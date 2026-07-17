"""Centralized logging configuration for SmartCare AI.

Call `configure_logging()` once at application startup (in app.py). The log
level is read from the LOG_LEVEL environment variable (default INFO).
"""
from __future__ import annotations

import logging
import os

_configured = False

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def configure_logging(level: str | None = None) -> None:
    """Configure root logging once (idempotent).

    Args:
        level: Optional explicit level name (e.g. "DEBUG"). Falls back to the
            LOG_LEVEL env var, then "INFO".
    """
    global _configured
    if _configured:
        return

    level_name = (level or os.getenv("LOG_LEVEL", "INFO")).upper()
    numeric_level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(level=numeric_level, format=_LOG_FORMAT)
    # Quiet noisy third-party libraries.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("anthropic").setLevel(logging.WARNING)

    _configured = True
    logging.getLogger(__name__).debug("Logging configured at %s.", level_name)
