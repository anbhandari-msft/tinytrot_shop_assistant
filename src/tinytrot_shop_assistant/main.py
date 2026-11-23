import sys

from tinytrot_shop_assistant.client import build_client
from tinytrot_shop_assistant.config import load_settings
from tinytrot_shop_assistant.prompts import build_system_prompt
from openai import BadRequestError

def ask(question: str) -> str:
    settings = load_settings()
    client = build_client(settings)
    try:
        response = client.chat.completions.create(
        model=settings.deployment,
        # TODO 1: build the messages list with two dicts:
        #         a "system" message (build_system_prompt()) and a "user" message (question).
        messages=[
            {"role": "system", "content": build_system_prompt()},
            {"role": "user", "content": question},
        ],
        temperature=0.2,
        )
    except BadRequestError as e:
        if e.code == "content_filter":
            return "Sorry, I can't help with that request. I'm happy to help you find kids' clothing!"
        raise    

    # TODO 2: return the assistant's text from the first choice.
    #         Hint: response.choices[...].message.content can be None — return "" in that case.
    return response.choices[0].message.content or ""


def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or input("You: ").strip()
    if not question:
        print("Please ask a question.")
        return
    print(f"Assistant: {ask(question)}")


if __name__ == "__main__":
    main()
