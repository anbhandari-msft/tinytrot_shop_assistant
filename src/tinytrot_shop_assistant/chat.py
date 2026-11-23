from openai import BadRequestError, OpenAI
from openai.types.chat import ChatCompletionMessageParam

from tinytrot_shop_assistant.prompts import build_system_prompt

FILTERED_REPLY = "Sorry, I can't help with that request. I'm happy to help you find kids' clothing!"


class ChatSession:
    """Keeps the full transcript and resends it every turn, because Chat Completions is stateless."""

    def __init__(self, client: OpenAI, deployment: str) -> None:
        self._client = client
        self._deployment = deployment
        self.messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": build_system_prompt()}
        ]
        self.last_prompt_tokens = 0

    def send(self, user_text: str) -> str:
        self.messages.append({"role": "user", "content": user_text})
        try:
            response = self._client.chat.completions.create(
                model=self._deployment,
                messages=self.messages,
                temperature=0.2,
            )
        except BadRequestError as e:
            if e.code == "content_filter":
                # Drop the blocked message; otherwise every later request re-sends it and is blocked too.
                self.messages.pop()
                return FILTERED_REPLY
            raise

        reply = response.choices[0].message.content or ""

        self.messages.append({"role": "assistant", "content": reply})
        self.last_prompt_tokens = response.usage.prompt_tokens if response.usage else 0
        return reply


class ResponsesSession:
    """Lets Azure store the transcript; we only keep the id of the last response."""

    def __init__(self, client: OpenAI, deployment: str) -> None:
        self._client = client
        self._deployment = deployment
        self._instructions = build_system_prompt()
        self._previous_response_id: str | None = None
        self.last_prompt_tokens = 0

    def send(self, user_text: str) -> str:
        try:
            response = self._client.responses.create(
                model=self._deployment,
                instructions=self._instructions,
                input=user_text,
                previous_response_id=self._previous_response_id,
                temperature=0.2,
            )
        except BadRequestError as e:
            if e.code == "content_filter":
                # Nothing was stored and the id is unchanged, so no rollback is needed.
                return FILTERED_REPLY
            raise

        self._previous_response_id = response.id
        self.last_prompt_tokens = response.usage.input_tokens if response.usage else 0
        return response.output_text
