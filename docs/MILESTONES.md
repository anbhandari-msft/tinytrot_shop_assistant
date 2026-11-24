# Tinytrot Wardrobe Shop Assistant — Milestone Plan

A learning-first build of a retail shop assistant chatbot for **Tinytrot Wardrobe**, a kids and toddler
apparel store (casual, formal, and party wear for boys and girls).

**Stack:** Microsoft Foundry (Azure OpenAI) · OpenAI Python SDK (`openai`) · Microsoft Entra ID
(`azure-identity` / `DefaultAzureCredential`) · Python 3.12

| # | Milestone | Scope | Status |
|---|-----------|-------|--------|
| 1 | Foundations | Project setup, env config, Entra ID keyless auth, single-turn completion with strong system instructions and grounding rules (never invent prices, specs, or stock). | ✅ Done |
| 2 | Multi-turn conversations | Explicit message-transcript loop first (stateless calls, roles, token/context growth), then compare with stateful multi-turn via the Responses API. | ✅ Done |
| 3 | Catalog grounding & tool calling | Move the catalog out of the prompt; function/tool calls for product search, price/stock checks, and return/store policy lookup; graceful handling of missing or out-of-stock items. | ✅ Done |
| 4 | Shop assistant polish | Session commands (reset/help), basic input/output guardrails, structured logging of tool calls and token usage, clean CLI or lightweight web UI. | ✅ Done |
| 5 | Evaluation & documentation | Lightweight automated tests for policy adherence, tool invocation, and refusal/fallback behaviour; `README.md` with architecture, trade-offs, and demo walkthrough. | ✅ Done |

## Backlog

- **Personal data in logs:** tool arguments (e.g. free-text search queries) are logged as-is. Mask or
  pseudonymise personal data (phone numbers, emails, names) before logging; prefer redaction or keyed
  hashing over reversible encryption, and use a vetted library rather than a custom scheme.

## Working principles

- One milestone at a time; concept and trade-offs before code.
- Clean, modular, typed code that is easy to explain — no premature abstractions.
- Each milestone ends with interview-style questions.
