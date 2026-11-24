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
- ✅ Session commands (`/help`, `/reset`)
- ✅ Guardrails — input length limit; output price check against the catalog
- ✅ Structured per-turn JSON logs (outcome, summed tokens, tool calls, latency; no message text)
- ✅ Streamlit web UI alongside the CLI
- ⬜ Automated evaluation *(Milestone 5)*

## Architecture

```
CLI (main.py) ─┐                        ┌─ check_input / check_output (guardrails.py)
               ├─> ChatSession (chat.py)┼─ tool loop <-> Azure OpenAI
Web (app.py) ──┘                        │    └─ run_tool (tools.py) -> catalog.py
                                        └─ log_turn (observability.py) -> logs/turns.jsonl
```

| Module | Responsibility |
|--------|----------------|
| `config.py` | Load and validate settings from `.env` (fail fast) |
| `client.py` | Build an Entra-authenticated OpenAI client on the `/openai/v1/` endpoint |
| `prompts.py` | Grounding rules and system prompt (no product data) |
| `catalog.py` | Typed `Product` catalog and plain-Python lookups — no AI code |
| `tools.py` | Tool JSON schemas (strict mode) and the `run_tool` dispatcher |
| `chat.py` | `ChatSession`: transcript, tool-calling loop (max 5 rounds), guardrails, whole-turn rollback, per-turn stats |
| `guardrails.py` | Input length check; output check that every price is a real catalog price |
| `observability.py` | `TurnStats` and JSON-lines logging to `logs/turns.jsonl` |
| `main.py` | Interactive CLI with `/help` and `/reset` |
| `app.py` | Streamlit web UI (thin layer over `ChatSession`) |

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
python -m tinytrot_shop_assistant.main          # CLI
streamlit run src\tinytrot_shop_assistant\app.py # web UI
```

CLI commands: `/help`, `/reset`, `exit`. Each reply shows any `[tool]` calls plus the turn's outcome, model calls,
summed tokens, and latency. Every turn is also logged to `logs/turns.jsonl`.

## Progress

| Milestone | Status | Notes |
|-----------|--------|-------|
| 1. Foundations — config, Entra ID auth, grounded single-turn chat | ✅ Done | [docs/MILESTONE_1.md](docs/MILESTONE_1.md) |
| 2. Multi-turn conversations | ✅ Done | [docs/MILESTONE_2.md](docs/MILESTONE_2.md) |
| 3. Catalog grounding & tool calling | ✅ Done | [docs/MILESTONE_3.md](docs/MILESTONE_3.md) |
| 4. Polish — commands, guardrails, logging, UI | ✅ Done | [docs/MILESTONE_4.md](docs/MILESTONE_4.md) |
| 5. Evaluation & documentation | ⏳ Next | |

Full plan: [docs/MILESTONES.md](docs/MILESTONES.md)
