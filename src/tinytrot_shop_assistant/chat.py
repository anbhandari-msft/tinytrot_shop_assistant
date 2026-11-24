import time
import uuid

from openai import BadRequestError, OpenAI
from openai.types.chat import ChatCompletionMessageParam

from tinytrot_shop_assistant.guardrails import check_input, check_output
from tinytrot_shop_assistant.observability import TurnStats, log_turn
from tinytrot_shop_assistant.prompts import build_system_prompt
from tinytrot_shop_assistant.tools import TOOLS, run_tool

FILTERED_REPLY = "Sorry, I can't help with that request. I'm happy to help you find kids' clothing!"
FALLBACK_REPLY = "Sorry, I couldn't complete that request. Could you rephrase it?"
UNVERIFIED_PRICE_REPLY = "Sorry, I couldn't verify that price. Please ask about one item at a time."
MAX_TOOL_ROUNDS = 5


class ChatSession:
    """Keeps the full transcript and resends it every turn, because Chat Completions is stateless."""

    def __init__(self, client: OpenAI, deployment: str) -> None:
        self._client = client
        self._deployment = deployment
        self.messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": build_system_prompt()}
        ]
        self.session_id = uuid.uuid4().hex[:8]
        self.last_turn = TurnStats(session_id=self.session_id)

    def reset(self) -> None:
        """Start a new conversation, keeping only the system prompt."""
        del self.messages[1:]
        self.session_id = uuid.uuid4().hex[:8]
        self.last_turn = TurnStats(session_id=self.session_id)

    def send(self, user_text: str) -> str:
        stats = TurnStats(session_id=self.session_id)
        self.last_turn = stats
        start = time.perf_counter()
        try:
            return self._run_turn(user_text, stats)
        except Exception:
            stats.outcome = "error"
            raise
        finally:
            # Runs on every exit path, including blocked turns and unexpected errors.
            stats.latency_ms = round((time.perf_counter() - start) * 1000)
            log_turn(stats)

    def _run_turn(self, user_text: str, stats: TurnStats) -> str:
        input_error = check_input(user_text)
        if input_error:
            stats.outcome = "blocked_input"
            return input_error

        turn_start = len(self.messages)
        self.messages.append({"role": "user", "content": user_text})

        try:
            for _ in range(MAX_TOOL_ROUNDS):
                response = self._client.chat.completions.create(
                    model=self._deployment,
                    messages=self.messages,
                    tools=TOOLS,
                    temperature=0.2,
                )
                stats.llm_calls += 1
                if response.usage:
                    stats.prompt_tokens += response.usage.prompt_tokens
                    stats.completion_tokens += response.usage.completion_tokens
                message = response.choices[0].message

                if not message.tool_calls:
                    reply = message.content or ""
                    if not check_output(reply):
                        # Never show or keep an unverified price in the transcript.
                        del self.messages[turn_start:]
                        stats.outcome = "blocked_output"
                        return UNVERIFIED_PRICE_REPLY
                    self.messages.append({"role": "assistant", "content": reply})
                    return reply

                self.messages.append(
                    {
                        "role": "assistant",
                        "content": message.content,
                        "tool_calls": [
                            {
                                "id": call.id,
                                "type": "function",
                                "function": {"name": call.function.name, "arguments": call.function.arguments},
                            }
                            for call in message.tool_calls
                            if call.type == "function"
                        ],
                    }
                )

                for call in message.tool_calls:
                    if call.type != "function":
                        continue
                    stats.tool_calls.append(f"{call.function.name}({call.function.arguments})")
                    self.messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call.id,
                            "content": run_tool(call.function.name, call.function.arguments),
                        }
                    )

        except BadRequestError as e:
            if e.code == "content_filter":
                # Remove the whole turn (user message plus any tool messages), not just the last item.
                del self.messages[turn_start:]
                stats.outcome = "filtered"
                return FILTERED_REPLY
            raise

        del self.messages[turn_start:]
        stats.outcome = "fallback"
        return FALLBACK_REPLY
