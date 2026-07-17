"""AI Assistant — a professional healthcare chat backed by a multi-agent system.

Each message is classified into an intent and routed to a specialist agent
(insurance, coverage, scheduling, billing, care, documents, or escalation).
The detected intent and handling agent are shown with each reply. Chat history
lives in st.session_state; a spinner shows while Claude responds; API/config
failures are surfaced gracefully.
"""
from __future__ import annotations

import streamlit as st

from agents import AgentManager
from backend.services.context_builder import PatientContextBuilder
from utils.claude_client import ClaudeError
from utils.ui import page_header
from utils.validation import clean_message

page_header("AI Assistant", "Ask about coverage, appointments, billing and more.", "🤖")

st.caption(
    "⚕️ This assistant provides general information only and is not a "
    "substitute for professional medical advice. In an emergency, call your "
    "local emergency number."
)

STATE_KEY = "assistant_messages"
GREETING = (
    "Hi! I'm your **SmartCare Assistant**. I route your question to the right "
    "specialist — insurance, coverage, scheduling, billing, care, or "
    "documents. How can I help today?"
)
SUGGESTIONS = [
    "Is an MRI covered by my plan?",
    "Find a cardiologist near me",
    "How do I pay my outstanding balance?",
]


@st.cache_resource
def get_manager() -> AgentManager:
    """Build the multi-agent manager once and reuse it across reruns."""
    return AgentManager()


@st.cache_resource
def get_context_builder() -> PatientContextBuilder:
    """Build the patient context builder once and reuse it across reruns."""
    return PatientContextBuilder()


def _patient_context() -> str | None:
    """Assemble the logged-in patient's scoped context for Claude.

    Returns None for accounts with no member record (e.g. admins), so no
    patient data is ever sent for them.
    """
    member_id = st.session_state.get("member_id")
    if not member_id:
        return None
    context = get_context_builder().build(member_id)
    return context.to_prompt() or None


if STATE_KEY not in st.session_state:
    st.session_state[STATE_KEY] = []  # only real user/assistant turns


def _render_message(msg: dict) -> None:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant" and msg.get("intent"):
            st.caption(f"🧭 {msg['intent']} · handled by {msg['agent']}")
        st.markdown(msg["content"])


def _render_history() -> None:
    with st.chat_message("assistant"):
        st.markdown(GREETING)
    for msg in st.session_state[STATE_KEY]:
        _render_message(msg)


def _answer(prompt: str) -> None:
    """Route the prompt through the agent manager and render the reply."""
    history = list(st.session_state[STATE_KEY])  # prior turns, excludes prompt

    st.session_state[STATE_KEY].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Routing to a specialist…"):
            try:
                result = get_manager().handle(
                    prompt, history, patient_context=_patient_context()
                )
            except ClaudeError as exc:
                st.error(str(exc))
                st.session_state[STATE_KEY].pop()  # drop unanswered turn
                return
        st.caption(f"🧭 {result.intent.label} · handled by {result.agent_name}")
        st.markdown(result.reply)
        st.session_state[STATE_KEY].append(
            {
                "role": "assistant",
                "content": result.reply,
                "intent": result.intent.label,
                "agent": result.agent_name,
            }
        )


# --- Toolbar ---------------------------------------------------------------
cols = st.columns([1, 1, 1, 3])
for i, suggestion in enumerate(SUGGESTIONS):
    if cols[i].button(suggestion, key=f"sugg_{i}"):
        st.session_state["_pending_prompt"] = suggestion
if cols[3].button("🗑️ Clear chat", key="clear_chat"):
    st.session_state[STATE_KEY] = []
    st.rerun()

st.divider()

# --- Conversation ----------------------------------------------------------
_render_history()

pending = st.session_state.pop("_pending_prompt", None)
typed = st.chat_input("Type your message…")
prompt = clean_message(typed or pending)

if prompt:
    _answer(prompt)
