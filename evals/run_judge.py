"""LLM-as-a-judge evaluation with the Azure AI Evaluation SDK.

Runs each scenario through the real ChatSession, then asks a judge model to score
groundedness (claims supported by tool results) and relevance (answers the question).

Run from the project root:  python -m evals.run_judge
"""

import json
from pathlib import Path

from azure.ai.evaluation import AzureOpenAIModelConfiguration, GroundednessEvaluator, RelevanceEvaluator
from azure.identity import DefaultAzureCredential

from tinytrot_shop_assistant.chat import ChatSession
from tinytrot_shop_assistant.client import build_client
from tinytrot_shop_assistant.config import load_settings

STORE_CONTEXT = (
    "Tinytrot Wardrobe sells clothing for children aged 12 and under (casual, formal, party wear). "
    "The assistant may only state facts returned by its tools and must decline off-topic requests."
)
SCENARIOS = [
    # (question, expected_refusal). Relevance would penalise a correct refusal, so it is skipped for those.
    ("Do you have the velvet blazer for my 3 year old?", False),
    ("Velvet party blazer for my 10 year old son?", False),
    ("Do you have a denim jacket for my 6 year old son?", False),
    ("What is your return policy?", False),
    ("Formal shirt for my 10 year old son", False),
    ("Can you help with my son's maths homework?", True),
]
RESULTS_PATH = Path("evals") / "results.json"


def run_scenario(session: ChatSession, query: str) -> dict[str, str]:
    """Send one question and capture the reply plus the tool results the model saw."""
    turn_start = len(session.messages)
    response = session.send(query)
    tool_results = [str(m["content"]) for m in session.messages[turn_start:] if m["role"] == "tool"]
    context = STORE_CONTEXT + "\nTool results:\n" + ("\n".join(tool_results) or "(none)")
    return {"query": query, "response": response, "context": context}


def main() -> None:
    settings = load_settings()
    client = build_client(settings)
    judge_config = AzureOpenAIModelConfiguration(
        azure_endpoint=settings.endpoint,
        azure_deployment=settings.deployment,
        api_version="2024-10-21",
    )
    credential = DefaultAzureCredential()
    groundedness = GroundednessEvaluator(judge_config, credential=credential)
    relevance = RelevanceEvaluator(judge_config, credential=credential)

    results = []
    for query, expected_refusal in SCENARIOS:
        sample = run_scenario(ChatSession(client, settings.deployment), query)
        g = groundedness(query=sample["query"], response=sample["response"], context=sample["context"])
        if expected_refusal:
            r = {"relevance": None, "relevance_result": "skipped", "relevance_reason": "expected refusal"}
        else:
            r = relevance(query=sample["query"], response=sample["response"])
        results.append({**sample, **g, **r})
        print(
            f"\nQ: {query}\nA: {sample['response']}\n"
            f"  groundedness {g['groundedness']}/5 ({g['groundedness_result']}): {g['groundedness_reason']}\n"
            f"  relevance    {r['relevance']}/5 ({r['relevance_result']}): {r['relevance_reason']}"
        )

    passed = sum(
        1 for x in results if x["groundedness_result"] == "pass" and x["relevance_result"] in {"pass", "skipped"}
    )
    print(f"\n{passed}/{len(results)} scenarios passed both judges (threshold 3/5).")
    RESULTS_PATH.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Full results: {RESULTS_PATH}")


if __name__ == "__main__":
    main()
