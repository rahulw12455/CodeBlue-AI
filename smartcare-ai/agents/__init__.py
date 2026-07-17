"""SmartCare AI multi-agent package.

Public surface for the intent-routing assistant. Import the manager and drive
it with `AgentManager().handle(message, history)`.
"""
from agents.agent_manager import AgentManager, AgentResponse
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

__all__ = [
    "AgentManager",
    "AgentResponse",
    "BaseAgent",
    "BillingAgent",
    "CareAgent",
    "CoverageAgent",
    "DocumentAgent",
    "EscalationAgent",
    "InsuranceAgent",
    "IntentClassifier",
    "IntentRouter",
    "Intent",
    "SchedulingAgent",
]
