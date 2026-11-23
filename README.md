# Tinytrot Wardrobe Shop Assistant

A grounded AI shop assistant for **Tinytrot Wardrobe**, a kids and toddler apparel store. Built with
Microsoft Foundry (Azure OpenAI), the OpenAI Python SDK, and keyless Microsoft Entra ID authentication.

## Features

- ✅ Keyless auth via `DefaultAzureCredential` (no API keys)
- ✅ Grounded answers — never invents prices, products, or stock
- ✅ Out-of-stock handling with alternative sizes/items
- ✅ Exact stock counts hidden from the model (`in stock` / `only a few left` / `out of stock`)
- ✅ Graceful handling of Azure content-filter blocks
- ✅ Multi-turn conversations — client-side transcript (Chat Completions) or server-side state (Responses API)
- ⬜ Catalog tool calling *(Milestone 3)*
- ⬜ Session commands, guardrails, logging, UI *(Milestone 4)*
- ⬜ Automated evaluation *(Milestone 5)*

## Architecture

```
CLI loop (main.py) -> ChatSession | ResponsesSession (chat.py) -> Azure OpenAI -> answer
                         uses: config.py · client.py (Entra ID) · prompts.py (rules + store facts)
```

| Module | Responsibility |
|--------|----------------|
| `config.py` | Load and validate settings from `.env` (fail fast) |
| `client.py` | Build an Entra-authenticated OpenAI client on the `/openai/v1/` endpoint |
| `prompts.py` | Catalog, grounding rules, and system prompt |
| `chat.py` | Multi-turn sessions: `ChatSession` (own transcript) and `ResponsesSession` (`previous_response_id`) |
| `main.py` | Interactive CLI loop |

## Setup

**Prerequisites:** Python 3.12, Azure CLI, an Azure OpenAI deployment, and the
*Cognitive Services OpenAI User* role on the resource.

```powershell
az login
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `.env` in the project root:

```
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=<your-deployment-name>
```

## Usage

```powershell
$env:PYTHONPATH="src"
python -m tinytrot_shop_assistant.main               # Chat Completions (own transcript)
python -m tinytrot_shop_assistant.main --responses   # Responses API (server-side state)
```

Type `exit` to quit. Each reply shows the prompt tokens for that turn.

## Progress

| Milestone | Status | Notes |
|-----------|--------|-------|
| 1. Foundations — config, Entra ID auth, grounded single-turn chat | ✅ Done | [docs/MILESTONE_1.md](docs/MILESTONE_1.md) |
| 2. Multi-turn conversations | ✅ Done | [docs/MILESTONE_2.md](docs/MILESTONE_2.md) |
| 3. Catalog grounding & tool calling | ⏳ Next | |
| 4. Polish — commands, guardrails, logging, UI | Planned | |
| 5. Evaluation & documentation | Planned | |

Full plan: [docs/MILESTONES.md](docs/MILESTONES.md)
