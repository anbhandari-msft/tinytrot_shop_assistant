# Milestone 4 — Shop Assistant Polish

## Goal

Make the assistant usable, safe, and observable without changing what it can do: session commands, input/output
guardrails, structured per-turn logging, and a Streamlit web UI alongside the CLI — all sharing one `ChatSession`.

## Core idea

```
CLI (main.py) ─┐                         ┌─ check_input  (guardrails.py)
               ├─> ChatSession.send() ───┤  tool loop    (chat.py, tools.py, catalog.py)
Streamlit UI ──┘   (one shared engine)   ├─ check_output (guardrails.py)
  (app.py)                               └─ log_turn     (observability.py -> logs/turns.jsonl)
```

The UIs only render. Guardrails, tools, and logging live in the engine, so both front ends behave identically.

## What was built

| Step | Module | What |
|---|---|---|
| 4.1 | `chat.py`, `main.py` | `ChatSession.reset()` keeps only the system message; CLI commands `/help`, `/reset`, unknown `/x` handled locally (never sent to the model) |
| 4.2 | `guardrails.py` | `check_input`: reject > 500 chars before any model call. `check_output`: every price (`₹`, `Rs`, `INR … / … INR`, `rupees`) must be a real catalog price, otherwise roll back the turn and return a safe reply |
| 4.3 | `observability.py` | `TurnStats` → one JSON line per turn: `session_id`, `outcome`, `llm_calls`, summed `prompt_tokens`/`completion_tokens`, `tool_calls`, `latency_ms`. Message text is never logged |
| 4.4 | `app.py` | Streamlit chat UI: client via `@st.cache_resource`, `ChatSession` per tab in `st.session_state`, sidebar with *New conversation* and last-turn stats |

### Key design decisions
- **Commands start with `/`** so "can I reset my order?" isn't mistaken for a command.
- **Defence in depth:** prompt rules lower the violation rate, code guardrails cap the damage, Azure content filter
  blocks harmful input. Rule 1 now forbids calculating totals and fit/sizing advice.
- **Output check against all catalog prices**, not just this turn's tool results — the model may correctly repeat
  a price from an earlier turn.
- **`send()` = timing + logging wrapper** (`try/except/finally`) around `_run_turn()`, so every exit path —
  ok, `blocked_input`, `blocked_output`, `filtered`, `fallback`, `error` — is logged.
- **Outcomes, not text, are logged** (privacy). Tool arguments are still logged — see the backlog in
  [MILESTONES.md](MILESTONES.md).
- **`setup_logging()` is idempotent** — Streamlit reruns the script, which would otherwise add duplicate handlers.
- **Catalog extended to `10-11Y` and `12Y`** (non-overlapping labels) with mixed stock, and the tool description now
  says *never round to a nearby label*.

## Observations

| Finding | Evidence / fix |
|---|---|
| Reset really clears context | After `/reset`, "is it in stock?" asked *which item* — 0 tools, 1047 → 817 prompt tokens |
| Fixed per-call overhead | ~817 tokens with no history: system prompt (~490) + tool schemas (~330), paid on **every** call |
| Prompt alone isn't enough | With the "no totals" rule the model answered correctly, then caved to "add them up" → ₹4498 → blocked by `check_output` |
| Old token display under-reported | A 3-call tool turn cost 2,922 input tokens; the previous display showed only the last call (~1,000) |
| Tool rounds add latency | 3-call turn ≈ 6 s vs ≈ 1 s for a plain reply |
| Silent age rounding | "10 year old" was mapped to `8-9Y` (no containing label existed). Fixed with new age ranges + "never round" in the tool description |
| Invented fit advice | "might be a bit small depending on his build" — fixed by adding fit/sizing advice to Rule 1 |
| Guardrail regex gap | Model wrote "899 INR" (currency after number), which the pattern missed. Pattern extended |

---

## Interview Q&A

**Q1. The PM says "the prompt rule fixed totals — delete the output guardrail." Your answer?**
No. Prompts are probabilistic, code is deterministic — we saw the model obey the rule, then compute ₹4498 when pushed.
The guardrail is a regex (≈0 cost) and an invented price is a high-impact failure. Evidence from logs: the rate of
`outcome == "blocked_output"` per 1,000 turns, before vs after the prompt rule. Non-zero means both layers are needed.

**Q2. Why is the OpenAI client in `@st.cache_resource` but `ChatSession` in `st.session_state`?**
The client is shared, stateless, expensive, and thread-safe → one per server. `ChatSession` holds one customer's
transcript → one per tab. Swapped: a cached `ChatSession` leaks one customer's conversation to all users (privacy bug,
race conditions, one reset clears everyone); a per-tab client rebuilds credentials, tokens, and connection pools
(performance bug).

**Q3. Why handle `/reset` and `/help` locally instead of letting the model handle them?**
Deterministic, instant, and free — no tokens. The model can't reliably "forget" history; only removing messages from
the transcript does.

**Q4. A turn with no history still costs ~817 input tokens. Why, and how would you reduce it?**
The system prompt and tool schemas are sent on every call (and every tool round). Reduce by trimming rules and
descriptions, sending only relevant tools, and relying on prompt caching — keep static content first and unchanged
so the prefix (≥ 1,024 tokens on Azure) can be cached.

**Q5. Why sum tokens across all calls in a turn?**
Billing and latency are per call. A tool turn can be 3 calls; reporting only the last one under-states cost ~3×.

**Q6. Why not log the user's messages?**
Parents may type names, phone numbers, or addresses. Logging only metadata (outcome, tokens, tool names, latency)
keeps logs free of personal data while still answering cost, quality, and reliability questions. For masking, prefer
redaction or keyed hashing over reversible encryption.

**Q7. Why log in `finally`?**
Blocked, filtered, and failed turns are the ones you most need to see. `finally` guarantees one record per turn on
every exit path, including exceptions.

**Q8. What are the limits of a regex output guardrail?**
It's blunt (blocks a correct "₹4498 for both"), format-dependent (missed "899 INR" until extended), and checks only
prices. Trade-off accepted: a rare false block is cheaper than an invented price. Stronger options: structured output,
or a second verification call — at extra cost and latency.

**Q9. The tool was correct, yet the answer was wrong for a 10-year-old. How?**
The model never asked the tool the honest question — it rounded 10 to `8-9Y` itself. Grounding also fails at tool
*inputs*. Fix: tell the model to pass the true label and let the tool report "not offered".
