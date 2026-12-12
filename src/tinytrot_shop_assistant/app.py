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
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
session: ChatSession = st.session_state.session

with st.sidebar:
    if st.button("New conversation", use_container_width=True):
        session.reset()
        st.session_state.chat_history = []
    st.markdown(f"**Session:** `{session.session_id}`")
    st.markdown("**Last turn**")
    st.caption(format_stats(session.last_turn))
    for call in session.last_turn.tool_calls:
        st.code(call, language="text")

for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("filtered"):
            st.caption("This request was blocked and was not added to the conversation context.")

if prompt := st.chat_input("Ask about clothes, sizes, stock, or returns..."):
    with st.spinner("Checking the store..."):
        reply = session.send(prompt)
    st.session_state.chat_history.extend(
        [
            {"role": "user", "content": prompt},
            {
                "role": "assistant",
                "content": reply,
                "filtered": session.last_turn.outcome == "filtered",
            },
        ]
    )
    st.rerun()
