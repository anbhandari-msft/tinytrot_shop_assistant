# Milestone 2 — Multi-Turn Conversations

## Goal

Let the assistant follow a conversation ("What about 4-5Y?") by understanding that model calls are
**stateless**, building an explicit transcript loop, and comparing it with server-side state in the
**Responses API**.

## Core idea

The model remembers nothing between calls. "Memory" is the app re-sending the conversation:

```
Turn 1: [system, user1]
Turn 2: [system, user1, assistant1, user2]
Turn 3: [system, user1, assistant1, user2, assistant2, user3]
```

Proof: running "Do you have the velvet blazer in 2-3Y?" then "What about 4-5Y?" as two single-turn calls
made the second answer list *every* product in 4-5Y — it never saw turn 1.

## What was built

### `chat.py`
Two classes with the same `send(user_text) -> str` interface, so either can be used by the CLI.

| | `ChatSession` (Chat Completions) | `ResponsesSession` (Responses API) |
|---|---|---|
| Who stores the transcript | The app (`self.messages`) | Azure (we keep only `previous_response_id`) |
| System prompt | First message in the list | `instructions=` — **must be re-sent every call** |
| Content-filter block | `pop()` the blocked user message (state changed *before* the call) | No rollback — id updated only *after* success |
| Tokens billed | Full history | Full history (same) |
| Inspect / trim / replay history | Easy | Hard |
| Data stored on Azure | No | Yes, for a limited time (`store=True` by default) |

### `main.py`
- Interactive loop (`exit`/`quit`/Ctrl+C to leave); prints prompt tokens per turn.
- `--responses` flag switches to `ResponsesSession`.

### `prompts.py` (fixes found during multi-turn testing)
- **Rule 7** now says: use details the customer already gave (age, size, gender, occasion); don't re-ask.
- **Rule 8 — Capability Limits:** the assistant can't place orders, take payments, or offer accessories/services
  not in STORE FACTS. It was previously offering "matching accessories" and "help with purchase".

## Observations

| Finding | Evidence |
|---|---|
| History is re-sent every turn | Prompt tokens grew ~880 → 1,344 over 7 turns |
| Server-side state does **not** cut tokens | Turn 2 input: ~1,040 with `previous_response_id`, same as Chat Completions |
| `instructions` are **not** inherited | Turn 3 without `instructions`: 955 → **158** tokens; rules and catalog silently gone |
| A blocked message left in the transcript poisons the session | Every later request would re-send it and be filtered → fixed with `pop()` |
| "Lost context" can be a prompt problem, not memory | Facts were in the transcript; Rule 7 pushed the model to re-ask — fixed by rewording |
| Content filter is not deterministic | The same jailbreak was filtered in one run and refused by Rule 5 in another |
| Every rule costs tokens on every turn | Adding Rules 7–8 raised the base prompt ~880 → ~955 tokens |

---

## Interview Q&A

**Q1. Why does a chatbot "remember" if the model is stateless?**
The app re-sends the whole conversation (system, user, and assistant messages) on every call. The model only
knows what is in the current request.

**Q2. Why must the assistant's reply be appended to the transcript, not just user messages?**
Without it the model loses what *it* said (e.g. which sizes it offered), so "yes, the first one" can't be resolved,
and you send consecutive user messages.

**Q3. A content-filtered message is in the transcript. What happens, and how do you fix it?**
The filter checks the whole request, so every later turn re-sends the blocked text and is blocked too — the session
is permanently broken. Roll back with `messages.pop()`. Lesson: transcript writes are state; roll back on failure.

**Q4. Why didn't `ResponsesSession` need a rollback?**
A blocked request never creates a stored response, and `previous_response_id` is only updated after success. Updating
state only after success avoids rollback logic entirely.

**Q5. What happens at turn 300 of a long conversation?**
The context window is the hard ceiling (~1M tokens for gpt-4.1-mini), but cost, latency, TPM rate limits, and
"lost in the middle" quality loss hurt first, because the full history is re-sent every turn (total input grows
roughly quadratically). Mitigations: **sliding window** (keep system + last N turns; cheap but forgets early facts)
or **summarisation** (compress old turns; keeps key facts but costs an extra call and can drop or distort details).
Never trim the system message.

**Q6. Does the Responses API make long conversations cheaper?**
No. Azure rebuilds the full context and bills every prior input token. It saves client code and network payload, not
tokens. Prompt caching helps cost in both APIs.

**Q7. After a deploy, a `previous_response_id`-based bot starts ignoring store policy mid-conversation. Likely cause?**
`instructions` are not carried forward by `previous_response_id`; if the new code stops sending them on later turns,
the model keeps chatting from history with no rules or catalog — no error, just silent drift. Diagnose via a sharp drop
in input tokens; fix by sending `instructions` every call and adding a test for it.

**Q8. When would you choose your own transcript (Chat Completions) over server-side state?**
When you need **control** (trim, summarise, roll back), **compliance** (nothing stored on Azure), **testing/replay**
(feed fixed transcripts to evals), or **portability** (a message list works across providers/deployments; a response id
is tied to one resource, so regional failover loses it). Choose Responses for a simpler client and a backend that only
needs to hold an id.

**Q9. The user says "you lost the context" — how do you debug?**
First check whether the context was actually sent (inspect the transcript / input tokens). Here it was; the model
re-asked because of a prompt rule, so the fix was rewording the prompt, not the memory code.
