"""Streamlit web UI. A thin layer over ChatSession; all logic stays in the shared engine."""

import streamlit as st
from openai import OpenAI

from tinytrot_shop_assistant.chat import ChatSession
from tinytrot_shop_assistant.client import build_client
from tinytrot_shop_assistant.config import load_settings
from tinytrot_shop_assistant.observability import TurnStats, setup_logging


@st.cache_resource
def get_client_and_deployment() -> tuple[OpenAI, str]:
    """Built once per server process and shared across all browser sessions."""
    settings = load_settings()
    setup_logging()
    return build_client(settings), settings.deployment


def format_stats(stats: TurnStats) -> str:
    return (
        f"{stats.outcome} · llm calls: {stats.llm_calls} · tokens in/out: "
        f"{stats.prompt_tokens}/{stats.completion_tokens} · {stats.latency_ms} ms"
    )


st.set_page_config(page_title="Tinytrot Wardrobe", page_icon="👕")
st.title("👕 Tinytrot Wardrobe assistant")
st.caption("Kids' casual, formal, and party wear for ages 12 and under.")

if "session" not in st.session_state:
    client, deployment = get_client_and_deployment()
    st.session_state.session = ChatSession(client, deployment)
session: ChatSession = st.session_state.session

with st.sidebar:
    if st.button("New conversation", use_container_width=True):
        session.reset()
    st.markdown(f"**Session:** `{session.session_id}`")
    st.markdown("**Last turn**")
    st.caption(format_stats(session.last_turn))
    for call in session.last_turn.tool_calls:
        st.code(call, language="text")

# Rebuild the chat from the transcript; skip system, tool results, and tool-call-only messages.
for message in session.messages:
    if message["role"] in ("user", "assistant") and message.get("content"):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

if prompt := st.chat_input("Ask about clothes, sizes, stock, or returns..."):
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Checking the store..."):
            reply = session.send(prompt)
        st.markdown(reply)
    # Rerun so the sidebar shows this turn's stats and the transcript is the single source for display.
    st.rerun()
