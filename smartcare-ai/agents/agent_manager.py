"""Agent manager — the composition root of the multi-agent assistant.

Wires the classifier, the specialist agents, and the router together, then
exposes a single `handle()` entry point: classify the message, route to the
right agent, and return its reply along with routing metadata.

Dependencies are injectable (classifier, router, responder) so the whole
pipeline can be tested offline with a fake responder.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from agents.base_agent import BaseAgent
from agents.billing_agent import BillingAgent
from agents.care_agent import CareAgent
from agents.coverage_agent import CoverageAgent
from agents.document_agent import DocumentAgent
from agents.escalation_agent import EscalationAgent
from agents.insurance_agent import InsuranceAgent
from agents.intent_classifier import IntentClassifier
from agents.intent_router import IntentRouter
from agents.intents import Intent
from agents.scheduling_agent import SchedulingAgent
from utils.claude_client import Message, Responder, generate_response


@dataclass(frozen=True)
class AgentResponse:
    """Result of handling a message: the reply plus how it was routed."""

    intent: Intent
    agent_name: str
    reply: str


class AgentManager:
    """Detects intent and dispatches to the appropriate specialist agent."""

    def __init__(
        self,
        classifier: Optional[IntentClassifier] = None,
        router: Optional[IntentRouter] = None,
        responder: Optional[Responder] = None,
    ) -> None:
        responder = responder or generate_response
        self._classifier = classifier or IntentClassifier(responder)
        self._router = router or self._build_default_router(responder)

    @staticmethod
    def _build_default_router(responder: Responder) -> IntentRouter:
        """Instantiate the specialist agents and bind them to intents."""
        insurance = InsuranceAgent(responder)
        coverage = CoverageAgent(responder)
        scheduling = SchedulingAgent(responder)
        billing = BillingAgent(responder)
        care = CareAgent(responder)
        document = DocumentAgent(responder)
        escalation = EscalationAgent(responder)

        routes = {
            Intent.INSURANCE_MANAGEMENT: insurance,
            Intent.COVERAGE_CHECKER: coverage,
            # Provider search and appointments are both handled by scheduling.
            Intent.PROVIDER_SEARCH: scheduling,
            Intent.APPOINTMENT_MANAGEMENT: scheduling,
            Intent.BILLING_PAYMENTS: billing,
            Intent.CARE_INSTRUCTIONS: care,
            Intent.DOCUMENT_UNDERSTANDING: document,
            Intent.GENERAL_QUESTIONS: escalation,
        }
        return IntentRouter(routes, fallback=escalation)

    def route_for(self, intent: Intent) -> BaseAgent:
        """Expose the resolved agent for an intent (useful for inspection)."""
        return self._router.route(intent)

    def handle(
        self,
        message: str,
        history: Optional[Sequence[Message]] = None,
        patient_context: Optional[str] = None,
    ) -> AgentResponse:
        """Classify `message`, dispatch to the right agent, return the reply.

        `patient_context` (from the Context Builder) is passed only to the
        specialist agent, not the classifier — classification needs the
        message, not the patient's records, which keeps that call cheap.
        """
        history_list: List[Message] = list(history or [])
        intent = self._classifier.classify(message, history_list)
        agent = self._router.route(intent)
        reply = agent.handle(message, history_list, context=patient_context)
        return AgentResponse(intent=intent, agent_name=agent.name, reply=reply)
