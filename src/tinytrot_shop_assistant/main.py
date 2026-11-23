import sys

from tinytrot_shop_assistant.chat import ChatSession, ResponsesSession
from tinytrot_shop_assistant.client import build_client
from tinytrot_shop_assistant.config import load_settings


def main() -> None:
    settings = load_settings()
    client = build_client(settings)
    use_responses = "--responses" in sys.argv[1:]
    session_class = ResponsesSession if use_responses else ChatSession
    session = session_class(client, settings.deployment)
    mode = "Responses API" if use_responses else "Chat Completions"
    print(f"Tinytrot Wardrobe assistant ({mode}). Type 'exit' to quit.")

    while True:
        try:
            user_text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_text.lower() in {"exit", "quit"}:
            break
        if not user_text:
            continue

        reply = session.send(user_text)
        print(f"Assistant: {reply}")
        print(f"  [prompt tokens: {session.last_prompt_tokens}]")


if __name__ == "__main__":
    main()
