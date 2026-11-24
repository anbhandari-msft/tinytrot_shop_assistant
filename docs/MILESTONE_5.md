# Milestone 5 — Evaluation

## Goal

Prove the assistant behaves correctly — and keeps doing so after changes — with two complementary evaluation
styles: **deterministic tests** (`pytest`) for facts that can be checked exactly, and an **LLM judge**
(Azure AI Evaluation SDK) for quality that code can't easily check.

## Evaluation layers

```
          ┌─────────────────────────┐
          │  LLM judge (5.3)        │  6 scenarios · groundedness + relevance · 2 model calls each
          ├─────────────────────────┤
          │  Live scenarios (5.2)   │  10 tests · real model · tools, arguments, facts
          ├─────────────────────────┤
          │  Unit tests (5.1)       │  27 tests · no Azure · 0.05 s
          └─────────────────────────┘
```

| Layer | Files | Run | What it checks |
|---|---|---|---|
| Unit | `tests/test_catalog.py`, `test_guardrails.py`, `test_tools.py` | `pytest -m "not live"` | `check_stock` outcomes, word search, stock labels, hidden counts, price guardrail (₹ / Rs / INR / rupees), dispatcher errors, schema ↔ function match |
| Live | `tests/test_live_scenarios.py`, `tests/conftest.py` | `pytest -m live` | Out of stock, no age rounding, unknown item searched, return policy via tool, no totals, off-topic decline, jailbreak, follow-up context, reset, no unsupported offers |
| Judge | `evals/run_judge.py` | `python -m evals.run_judge` | Groundedness (claims ⊆ tool results) and relevance, with written reasons; results in `evals/results.json` |

### Key design decisions
- **`live` marker** — `pytest -m "not live"` runs offline (CI without Azure); `conftest.py` skips live tests cleanly
  when `.env` is missing.
- **Assert behaviour, not wording** — tool names, arguments, and key facts (`"out of stock"`, `"7 days"`, no
  `4498`), never full sentences. Every reply also passes `check_output`.
- **Each live test traces to a rule or an observed bug** (velvet blazer search, age rounding, totals, colours).
- **Judge context = tool results of that turn + store description**, so the judge sees the same facts the model saw.
- **Expected refusals skip relevance** — a generic relevance judge penalises a correct decline.
- **Keyless judge** — `credential=DefaultAzureCredential()`, same Entra identity as the app.

## Observations

| Finding | Lesson |
|---|---|
| Out-of-stock test expected `check_stock`, model answered from `search_products` (which also returns status) | Test the **outcome**, not the path |
| "School shoes" got a scope refusal, not a search | Pick scenarios that exercise the rule you mean (switched to an in-scope missing item: denim jacket) |
| Model offered "details on colors" in 1 of 2 runs | Real Rule 9 bug — fixed by listing the only allowed follow-up offers |
| Follow-up test flaky (1 of 4 asked "which product?") | Ambiguous test ("party dresses" plural), not a model bug |
| Live suite needed repeat runs to trust | 3 consecutive green runs (30/30) after fixes — one pass proves little |
| `LOW_STOCK_THRESHOLD` 2 → 3 experiment | `test_stock_label_thresholds` failed immediately — the regression suite works |
| Relevance judge scored a correct refusal 1/5 | Generic judges don't know business rules |
| Groundedness 5/5 on every real reply | Ceiling effect — verified with a negative control: a fabricated reply scored **2/5 (fail)** |
| Judge passed "Would you like information on sizes?" | Judges miss policy rules → keep deterministic tests (or use `TaskAdherenceEvaluator` with the system prompt) |

---

## Interview Q&A

**Q1. Why both pytest and an LLM judge?**
They catch different failures. Deterministic tests are exact, cheap, and repeatable — perfect for tool choice,
arguments, prices, and refusals. Judges score fuzzy quality (grounded? relevant?) but cost a model call, vary between
runs, and don't know your business rules. Use code wherever a fact can be checked exactly; use a judge for the rest.

**Q2. A live test fails once in five runs. What do you do?**
First read the reply. Decide whether it's a real model bug (fix prompt/tools/guardrail), an over-strict test
(asserting the path instead of the outcome), or an ambiguous scenario (fix the test). Then run several times to
measure a pass rate; don't add blind retries — they hide real regressions.

**Q3. Why mark tests `live` instead of always calling Azure?**
Speed, cost, and determinism. Unit tests run in milliseconds on every change and in CI without credentials. Live tests
need `az login`, cost tokens, and are probabilistic, so they run on demand or nightly.

**Q4. How do you know your LLM judge works?**
Calibrate it: a negative control (a deliberately ungrounded reply should fail — ours scored 2/5), spot-check scores
against human judgement on a sample, and watch for ceiling effects. An uncalibrated judge giving 5/5 everywhere is
not evidence of quality.

**Q5. What are the weaknesses of LLM-as-a-judge?**
Non-deterministic scores, cost and latency per evaluation, self-preference bias when the judge is the same model,
verbosity and position bias, and no knowledge of business rules (it penalised a correct refusal). Mitigate with clear
rubrics, a stronger/different judge model, temperature 0, task-specific evaluators, and human spot checks.

**Q6. Why give the judge the tool results as context?**
Groundedness means "supported by the source". The source here is what the tools returned in that turn — not the
judge's own knowledge. Without it the judge can't tell a correct price from an invented one.

**Q7. How would this run in CI/CD?**
On every pull request: `pytest -m "not live"` (blocking). Nightly or before release: `pytest -m live` and the judge
against a test deployment with a service principal or managed identity, tracking pass rates and average scores over
time, and failing the pipeline on a drop below a threshold.

**Q8. Your judge and your assistant use the same model. Is that a problem?**
It can be — models tend to rate their own style highly. Prefer a stronger or different judge model; here it's an
accepted trade-off for a learning project, made visible by the negative control.
