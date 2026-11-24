# Milestone 3 — Catalog Grounding & Tool Calling

## Goal

Move product data out of the prompt and let the model **request** it through tools, so prices and stock come from
code, the catalog can scale, and missing or out-of-stock items are reported as data instead of guessed.

## Core idea

```
User: "Velvet blazer for my 3 year old?"
  -> model: call search_products(query="velvet blazer")        (a request, not an answer)
  -> our code runs it, returns sku TT-PB-01 + stock per age range
  -> model: call check_stock(sku="TT-PB-01", age_range="2-3Y")
  -> our code returns {"status": "out of stock", ...}
  -> model writes the final answer from those results
```

The model never executes code or touches data — it emits a tool name + JSON arguments, and **our code decides
whether and how to run it**.

## What was built

| Module | Responsibility |
|---|---|
| `catalog.py` | Typed `Product` (frozen dataclass, `sku`, `stock_by_age_range`), catalog data, and plain-Python lookups: `search_products`, `check_stock`, `get_return_policy`. No AI code. |
| `tools.py` | JSON Schemas the model sees (`strict: true`, `enum` filters) and `run_tool()` dispatcher that returns results — and errors — as JSON. |
| `chat.py` | `ChatSession` tool loop (max 5 rounds); whole-turn rollback on content filter or loop exhaustion. `ResponsesSession` removed to keep one tool loop. |
| `prompts.py` | Catalog removed; 9 rules now reference *tool results* and require `search_products` before `check_stock`. |
| `main.py` | Prints each `[tool] name(args)` call per turn. |

### Key design decisions
- **Age range, not size:** the store serves children ≤ 12, and labels like `2-3Y` are what parents and tags use.
- **SKUs as keys:** names are fuzzy, ids are exact. The model searches first, then uses the sku.
- **Three `check_stock` outcomes:** not found · age range **not offered** (returns `offered_age_ranges`) ·
  offered with status. "Not made for that age" ≠ "out of stock".
- **Exact counts never leave `catalog.py`** — only `in stock` / `only a few left` / `out of stock`.
- **Strict mode** guarantees arguments match the schema; optional fields are `["string", "null"]`.
- **Whole-turn rollback:** a turn can contain user + assistant tool requests + tool results, so rollback is
  `del messages[turn_start:]`, not `pop()`.

## Observations

| Finding | Evidence / fix |
|---|---|
| Two sources of truth conflict | With the catalog still in the prompt, the model passed a product *name* as sku, got `found=false`, then ignored it and answered from the prompt. Fixed by removing the catalog from the prompt. |
| Smaller prompt despite tool schemas | Base prompt ~955 → ~832 tokens; tool schemas cost ~330 tokens per call |
| False "not found" | "velvet blazer" didn't match "Velvet Party Blazer" (substring search) and the model guessed `category="Formal"`. Fixed with word-by-word matching and a description telling the model not to infer filters. |
| Multi-turn + tools combine | Follow-up "for my 1 year old?" reused sku `TT-PB-01` without re-searching |
| Age → label mapping works | "2 year old" → `2-3Y`; "1 year old" → `12-18M` → correctly reported as not offered |
| Tool turns cost more | 2–3 model calls per turn; displayed tokens are for the last call only |

---

## Interview Q&A

**Q1. Does the model execute your functions?**
No. It returns a tool name and JSON arguments. Your code validates, executes, and returns results. That is the
security and control boundary.

**Q2. Why does tool calling beat putting the catalog in the prompt?**
Scales to any catalog size, data is current at call time, facts come from code, and the prompt shrinks. Costs:
extra model calls per turn (latency), tool schema tokens on every call, and the risk the model skips the tool —
so rules must require tool use.

**Q3. Why must the prompt and tools not both contain product data?**
Two sources of truth: the model picks one unpredictably. We observed it ignore a tool's `found=false` and answer from
the prompt copy. Keep a single source of truth.

**Q4. Should `check_stock` raise an exception or return `{"found": false}` for an unknown sku?**
Return it. Not-found is an expected business outcome, not a program error. The model can only react to data it
receives — it can then say "we don't carry that" or search again. An exception would crash the turn (our
dispatcher only catches bad JSON/arguments). Reserve exceptions for real failures, and even then convert them to
`{"error": ...}` at the tool boundary.

**Q5. Why return `offered_age_ranges` when an age range isn't offered?**
So the model can say what *is* possible ("made for ages 2-3Y to 8-9Y") and suggest alternatives, instead of a dead
end. It also distinguishes "never made for that age" from "temporarily out of stock".

**Q6. What does `strict: true` give you, and what does it cost?**
The model's arguments are guaranteed to match the schema (types, required fields, enums, no extras). Cost: every
property must be required, so optional ones are modelled as nullable (`["string", "null"]`).

**Q7. Why is the tool description so important?**
It is the only thing the model reads to decide when to call a tool and with what arguments. Vague descriptions cause
wrong or missing calls — e.g. it inferred "blazer → Formal" until the description said not to infer filters.

**Q8. Grounding failed without any hallucination. How?**
A false "not found": the search was too strict and the model trusted it. Grounding fails in two directions —
inventing facts and missing real ones. The model is only as correct as its tools.

**Q9. Why cap the tool loop (`MAX_TOOL_ROUNDS`)?**
A model can keep requesting tools; each round is a paid call and adds latency. On the cap, roll back the turn and
return a polite fallback.

**Q10. Why roll back the whole turn instead of `pop()`?**
One turn may contain the user message, assistant tool requests, and tool results. If the filter blocks a later call,
`pop()` leaves a half-turn — e.g. a tool request without its results — which corrupts the transcript. Undo all or nothing.

**Q11. The catalog grows to 50,000 products. What changes?**
`search_products`: a database or search index (e.g. Azure AI Search), fuzzy or semantic (vector) matching, and a cap on
returned results to protect tokens. Enum filters may need generating from data. What stays the same: tool schema
contract, tool loop, session, and prompts — the model only sees the tool interface.
