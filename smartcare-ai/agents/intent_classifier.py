"""Intent classifier — detects the user's intent using the Claude client.

SRP: this class ONLY maps a conversation to an `Intent`. It reuses the shared
Claude client via an injected responder and never touches the SDK directly.
"""
from __future__ import annotations

from typing import List, Optional, Sequence

from agents.intents import INTENT_DESCRIPTIONS, Intent
from utils.claude_client import Message, Responder, generate_response


def _build_classifier_prompt() -> str:
    lines = [
        "You are an intent classification system for the SmartCare AI health "
        "assistant. Read the conversation and classify the user's most recent "
        "message into exactly ONE of the following intents.",
        "",
        "Intents:",
    ]
    for intent in Intent:
        lines.append(f"- {intent.label}: {INTENT_DESCRIPTIONS[intent]}")
    lines += [
        "",
        "Respond with ONLY the intent label exactly as written above and "
        "nothing else. If you are unsure, respond with 'General Questions'.",
    ]
    return "\n".join(lines)


CLASSIFIER_SYSTEM_PROMPT = _build_classifier_prompt()


class IntentClassifier:
    """Classifies a message (in context) into a supported `Intent`."""

    def __init__(self, responder: Optional[Responder] = None) -> None:
        self._responder: Responder = responder or generate_response

    def classify(
        self,
        message: str,
        history: Optional[Sequence[Message]] = None,
    ) -> Intent:
        conversation: List[Message] = list(history or [])
        conversation.append({"role": "user", "content": message})
        raw = self._responder(
            conversation,
            system=CLASSIFIER_SYSTEM_PROMPT,
            max_tokens=24,
        )
        return Intent.from_text(raw)
