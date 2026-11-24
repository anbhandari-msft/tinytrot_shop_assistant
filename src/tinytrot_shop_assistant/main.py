from tinytrot_shop_assistant.chat import ChatSession
from tinytrot_shop_assistant.client import build_client
from tinytrot_shop_assistant.config import load_settings


def main() -> None:
    settings = load_settings()
    session = ChatSession(build_client(settings), settings.deployment)
    print("Tinytrot Wardrobe assistant. Type 'exit' to quit.")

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
        for call in session.last_tool_calls:
            print(f"  [tool] {call}")
        print(f"  [prompt tokens: {session.last_prompt_tokens}]")


if __name__ == "__main__":
    main()
