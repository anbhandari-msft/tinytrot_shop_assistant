# Tinytrot Wardrobe Shop Assistant

A grounded AI shop assistant for **Tinytrot Wardrobe**, a kids and toddler apparel store. Built with
Microsoft Foundry (Azure OpenAI), the OpenAI Python SDK, and keyless Microsoft Entra ID authentication.

## Features

- ✅ Keyless auth via `DefaultAzureCredential` (no API keys)
- ✅ Grounded answers — prices and stock come from tool calls, never from the model's memory
- ✅ Out-of-stock vs "not made for that age" handling, with alternatives
- ✅ Exact stock counts hidden from the model (`in stock` / `only a few left` / `out of stock`)
- ✅ Graceful handling of Azure content-filter blocks
- ✅ Multi-turn conversations with an explicit transcript (Responses API compared in Milestone 2)
- ✅ Catalog tool calling — `search_products`, `check_stock`, `get_return_policy`
- ⬜ Session commands, guardrails, logging, UI *(Milestone 4)*
- ⬜ Automated evaluation *(Milestone 5)*

## Architecture

```
CLI loop (main.py) -> ChatSession tool loop (chat.py) <-> Azure OpenAI
                         |  model requests a tool
                         v
                      run_tool (tools.py) -> catalog.py (products, stock, return policy)
```

| Module | Responsibility |
|--------|----------------|
| `config.py` | Load and validate settings from `.env` (fail fast) |
| `client.py` | Build an Entra-authenticated OpenAI client on the `/openai/v1/` endpoint |
| `prompts.py` | Grounding rules and system prompt (no product data) |
| `catalog.py` | Typed `Product` catalog and plain-Python lookups — no AI code |
| `tools.py` | Tool JSON schemas (strict mode) and the `run_tool` dispatcher |
| `chat.py` | `ChatSession`: transcript plus tool-calling loop (max 5 rounds, whole-turn rollback) |
| `main.py` | Interactive CLI loop; shows tool calls and tokens per turn |

## Setup

**Prerequisites:** Python 3.12, Azure CLI, an Azure OpenAI deployment, and the
*Cognitive Services OpenAI User* role on the resource.

```powershell
az login
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy the template and fill in your values:

```powershell
Copy-Item .env.example .env
```

```
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=<your-deployment-name>
```

## Usage

```powershell
$env:PYTHONPATH="src"
python -m tinytrot_shop_assistant.main
```

Type `exit` to quit. Each reply shows any `[tool]` calls and the prompt tokens of the last model call.

## Progress

| Milestone | Status | Notes |
|-----------|--------|-------|
| 1. Foundations — config, Entra ID auth, grounded single-turn chat | ✅ Done | [docs/MILESTONE_1.md](docs/MILESTONE_1.md) |
| 2. Multi-turn conversations | ✅ Done | [docs/MILESTONE_2.md](docs/MILESTONE_2.md) |
| 3. Catalog grounding & tool calling | ✅ Done | [docs/MILESTONE_3.md](docs/MILESTONE_3.md) |
| 4. Polish — commands, guardrails, logging, UI | ⏳ Next | |
| 5. Evaluation & documentation | Planned | |

Full plan: [docs/MILESTONES.md](docs/MILESTONES.md)
