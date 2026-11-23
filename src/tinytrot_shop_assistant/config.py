from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    endpoint: str
    deployment: str


def load_settings() -> Settings:
    load_dotenv()

    # TODO 1: read AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_DEPLOYMENT from the environment.
    #         Use os.getenv(...) and strip whitespace.
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "").strip()
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "").strip()

    # TODO 2: if either is missing/empty, raise a ValueError naming exactly
    #         which variable(s) are missing.
    missing = [
        name
        for name, value in (
            ("AZURE_OPENAI_ENDPOINT", endpoint),
            ("AZURE_OPENAI_DEPLOYMENT", deployment),
        )
        if not value
    ]
    if missing:
        raise ValueError(f"Missing required environment variable(s): {', '.join(missing)}")

    return Settings(endpoint=endpoint, deployment=deployment)