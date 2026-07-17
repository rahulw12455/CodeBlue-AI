"""Reusable Anthropic Claude client for SmartCare AI.

Responsibilities:
  * Initialize the official Anthropic SDK client exactly once (singleton).
  * Read configuration from `backend.config` (which loads it from .env).
    The API key is NEVER hardcoded.
  * Expose reusable methods for generating chat responses.
  * Translate SDK errors into a single friendly `ClaudeError`, logging the
    underlying exception for diagnostics.
"""
from __future__ import annotations

import logging
from typing import Callable, List, Optional

import anthropic

from backend import config

logger = logging.getLogger(__name__)

# System prompt that defines the assistant's persona and safety boundaries.
DEFAULT_SYSTEM_PROMPT = (
    "You are SmartCare Assistant, a helpful and empathetic virtual assistant "
    "for the SmartCare AI health platform. You help members understand their "
    "insurance coverage, appointments, billing, and general wellness topics, "
    "and you help them navigate the app.\n\n"
    "Guidelines:\n"
    "- Be clear, concise, and supportive.\n"
    "- You are NOT a doctor. Do not diagnose conditions or prescribe "
    "treatment. For medical concerns, advise the member to consult a licensed "
    "healthcare professional, and in emergencies to call their local "
    "emergency number.\n"
    "- Do not fabricate specific policy numbers, claim amounts, or personal "
    "records; if you don't have the data, tell the member where in the app to "
    "find it (Insurance, Billing, Appointments, Care Instructions).\n"
    "- Never ask for or store sensitive data such as full payment card numbers."
)

# Type alias for a chat message: {"role": "user"|"assistant", "content": str}
Message = dict

# A responder turns (messages, system=..., max_tokens=...) into reply text.
# Injected into agents/classifier so they reuse this client without importing
# the SDK themselves (and can be faked in tests).
Responder = Callable[..., str]


class ClaudeError(Exception):
    """User-facing error raised when a Claude request cannot be completed."""


# Module-level singleton — the SDK client is created only once.
_client: Optional[anthropic.Anthropic] = None


def get_client() -> anthropic.Anthropic:
    """Return the shared Anthropic client, initializing it on first use.

    Raises ClaudeError if required configuration is missing.
    """
    global _client
    if _client is None:
        try:
            config.validate_anthropic_config()
        except config.ConfigError as exc:
            logger.error("Claude client not configured: %s", exc)
            raise ClaudeError(str(exc)) from exc
        _client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        logger.info("Anthropic client initialized (model=%s).", config.MODEL_NAME)
    return _client


def generate_response(
    messages: List[Message],
    system: str = DEFAULT_SYSTEM_PROMPT,
    max_tokens: Optional[int] = None,
) -> str:
    """Generate an assistant reply for a conversation.

    Args:
        messages: Full conversation so far as [{"role", "content"}]. The first
            message must have role "user".
        system: System prompt controlling the assistant's behavior.
        max_tokens: Optional override for the response length cap.

    Returns:
        The assistant's reply text.

    Raises:
        ClaudeError: on any configuration or API failure (already logged).
    """
    client = get_client()
    try:
        response = client.messages.create(
            model=config.MODEL_NAME,
            max_tokens=max_tokens or config.MAX_TOKENS,
            system=system,
            messages=messages,
        )
    except anthropic.AuthenticationError as exc:
        logger.exception("Anthropic authentication failed")
        raise ClaudeError(
            "Authentication failed. Please check your ANTHROPIC_API_KEY."
        ) from exc
    except anthropic.PermissionDeniedError as exc:
        logger.exception("Anthropic permission denied")
        raise ClaudeError(
            "This API key does not have access to the requested model."
        ) from exc
    except anthropic.RateLimitError as exc:
        logger.exception("Anthropic rate limit hit")
        raise ClaudeError(
            "The assistant is receiving a lot of requests right now. "
            "Please wait a moment and try again."
        ) from exc
    except anthropic.APIConnectionError as exc:
        logger.exception("Could not connect to the Anthropic API")
        raise ClaudeError(
            "Could not reach the AI service. Please check your connection "
            "and try again."
        ) from exc
    except anthropic.APIStatusError as exc:
        logger.exception("Anthropic API returned an error status")
        raise ClaudeError(
            f"The AI service returned an error (status {exc.status_code}). "
            "Please try again later."
        ) from exc
    except Exception as exc:  # noqa: BLE001 - last-resort safety net
        logger.exception("Unexpected error while contacting Claude")
        raise ClaudeError(
            "An unexpected error occurred while contacting the assistant."
        ) from exc

    if response.stop_reason == "refusal":
        logger.warning("Claude declined the request (refusal).")
        raise ClaudeError(
            "I'm sorry, but I can't help with that request."
        )

    return "".join(
        block.text for block in response.content if block.type == "text"
    ).strip()
