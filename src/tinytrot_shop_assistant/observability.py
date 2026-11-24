"""Per-turn metrics written as JSON lines. Message text is never logged (privacy)."""

from dataclasses import asdict, dataclass, field
import json
import logging
from pathlib import Path

LOG_PATH = Path("logs") / "turns.jsonl"
logger = logging.getLogger("tinytrot")


@dataclass
class TurnStats:
    session_id: str
    outcome: str = "ok"
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls: list[str] = field(default_factory=list)
    latency_ms: int = 0


def setup_logging() -> None:
    if logger.handlers:
        # Already configured; Streamlit re-runs would otherwise add duplicate handlers.
        return
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def log_turn(stats: TurnStats) -> None:
    logger.info(json.dumps(asdict(stats)))
