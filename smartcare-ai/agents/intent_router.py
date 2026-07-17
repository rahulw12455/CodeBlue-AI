"""Intent router — maps a detected `Intent` to the agent that handles it.

Open/Closed: new intent→agent bindings are added via the constructor mapping
or `register()` without modifying the routing logic. Depends only on the
`BaseAgent` abstraction (LSP/DIP).
"""
from __future__ import annotations

from typing import Dict, Mapping

from agents.base_agent import BaseAgent
from agents.intents import Intent


class IntentRouter:
    """Resolves an `Intent` to a `BaseAgent`, with a fallback agent."""

    def __init__(self, routes: Mapping[Intent, BaseAgent], fallback: BaseAgent) -> None:
        if fallback is None:
            raise ValueError("A fallback agent is required.")
        self._routes: Dict[Intent, BaseAgent] = dict(routes)
        self._fallback = fallback

    def register(self, intent: Intent, agent: BaseAgent) -> None:
        """Bind (or rebind) an intent to an agent at runtime."""
        self._routes[intent] = agent

    def route(self, intent: Intent) -> BaseAgent:
        """Return the agent for `intent`, or the fallback if unmapped."""
        return self._routes.get(intent, self._fallback)

    @property
    def routes(self) -> Dict[Intent, BaseAgent]:
        return dict(self._routes)
