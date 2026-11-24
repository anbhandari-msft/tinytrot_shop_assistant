from openai import BadRequestError, OpenAI
from openai.types.chat import ChatCompletionMessageParam

from tinytrot_shop_assistant.prompts import build_system_prompt
from tinytrot_shop_assistant.tools import TOOLS, run_tool

FILTERED_REPLY = "Sorry, I can't help with that request. I'm happy to help you find kids' clothing!"
FALLBACK_REPLY = "Sorry, I couldn't complete that request. Could you rephrase it?"
MAX_TOOL_ROUNDS = 5


class ChatSession:
    """Keeps the full transcript and resends it every turn, because Chat Completions is stateless."""

    def __init__(self, client: OpenAI, deployment: str) -> None:
        self._client = client
        self._deployment = deployment
        self.messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": build_system_prompt()}
        ]
        self.last_prompt_tokens = 0
        self.last_tool_calls: list[str] = []

    def send(self, user_text: str) -> str:
        turn_start = len(self.messages)
        self.messages.append({"role": "user", "content": user_text})
        self.last_tool_calls = []

        try:
            for _ in range(MAX_TOOL_ROUNDS):
                response = self._client.chat.completions.create(
                    model=self._deployment,
                    messages=self.messages,
                    tools=TOOLS,
                    temperature=0.2,
                )
                self.last_prompt_tokens = response.usage.prompt_tokens if response.usage else 0
                message = response.choices[0].message

                if not message.tool_calls:
                    reply = message.content or ""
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
                    self.last_tool_calls.append(f"{call.function.name}({call.function.arguments})")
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
                return FILTERED_REPLY
            raise

        del self.messages[turn_start:]
        return FALLBACK_REPLY
