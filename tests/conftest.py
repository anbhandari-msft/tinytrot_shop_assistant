import pytest
from openai import OpenAI

from tinytrot_shop_assistant.chat import ChatSession
from tinytrot_shop_assistant.client import build_client
from tinytrot_shop_assistant.config import Settings, load_settings


@pytest.fixture(scope="session")
def settings() -> Settings:
    try:
        return load_settings()
    except ValueError as e:
        pytest.skip(f"Live tests need .env settings: {e}")


@pytest.fixture(scope="session")
def client(settings: Settings) -> OpenAI:
    return build_client(settings)


@pytest.fixture
def session(client: OpenAI, settings: Settings) -> ChatSession:
    """A fresh conversation per test, sharing one client."""
    return ChatSession(client, settings.deployment)
