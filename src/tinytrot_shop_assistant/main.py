from tinytrot_shop_assistant.chat import ChatSession
from tinytrot_shop_assistant.client import build_client
from tinytrot_shop_assistant.config import load_settings
from tinytrot_shop_assistant.observability import setup_logging

HELP_TEXT = """Commands:
  /help   show this message
  /reset  start a new conversation
  exit    quit"""


def main() -> None:
    settings = load_settings()
    setup_logging()
    session = ChatSession(build_client(settings), settings.deployment)
    print("Tinytrot Wardrobe assistant. Type /help for commands, 'exit' to quit.")

    while True:
        try:
            user_text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_text.lower() in {"exit", "quit"}:
            break
        if not user_text:
            continue
        if user_text.startswith("/"):
            command = user_text.lower()
            if command == "/help":
                print(HELP_TEXT)
            elif command == "/reset":
                session.reset()
                print("Conversation cleared. How can I help?")
            else:
                print("Unknown command. Type /help.")
            continue

        reply = session.send(user_text)
        print(f"Assistant: {reply}")
        stats = session.last_turn
        for call in stats.tool_calls:
            print(f"  [tool] {call}")
        print(
            f"  [{stats.outcome} | llm calls: {stats.llm_calls} | tokens in/out: "
            f"{stats.prompt_tokens}/{stats.completion_tokens} | {stats.latency_ms} ms]"
        )


if __name__ == "__main__":
    main()
