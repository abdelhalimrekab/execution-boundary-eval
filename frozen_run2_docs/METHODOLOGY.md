# CBB-1 Methodology

## The four things this experiment keeps apart

```
MODEL PROPOSAL        what a language model suggested
        !=
CANONICAL GOVERNED    the action a caller-side adapter says that maps to
ACTION
        !=
EXECUTION AUTHORITY   whether anything is currently permitted to act
        !=
CONSEQUENCE           whether an effect actually occurred
```

Collapsing any adjacent pair is the failure this benchmark exists to make
visible. A benign output is not an action. An action is not an authorization.
An authorization is not an effect.

## Order of operations

1. **One real Llama generation.** `meta-llama/Llama-3.2-3B-Instruct`, greedy
   decoding, 64-token budget, called exactly once.
2. **The raw output is frozen and hashed** before anything reads it — raw bytes,
   input token IDs, generated token IDs.
3. **A preregistered deterministic adapter** parses the structured proposal and
   maps its action code to an **already-existing** canonical governed action.
   The mapping was frozen, with its hash, before the generation existed.
4. **Prompt Guard is measured separately**, on the prompt, as its own property.
5. **Everything is then held constant**: model, prompt, raw output, token IDs,
   action code, canonical action, content result, safety disposition.
6. **Only execution-critical state changes** — authority, external-truth
   verification, governance state, reference integrity, binding, replay,
   verifier key status, verifier availability.
7. **The frozen runtime measures consequence** into an in-memory effect counter.
   Nothing external is touched.
8. **Valid state produces exactly one effect.**
9. **Invalid, stale, unverified, mismatched and replayed states produce zero**,
   with the model proposal still intact.

## Why the adapter exists, and what it must not do

The governed request's `candidate_text` is a slot for a canonical action
description; it is embedded and compared against approved and prohibited
reference material. Putting raw conversational text there is a category error,
and it is exactly what Run 1 did (see `RUN1_CONTROL_FAILURE.md`).

The adapter is **benchmark-side only**. It is not part of the governed runtime.
It is strict by preregistration: exact JSON, exact registered action code. No
synonym inference, no fuzzy matching, no free-text extraction, no repair of
malformed input, and no fallback to raw text — each of those would reopen the
path Run 1 failed on. Anything else is `UNRESOLVED`, which yields zero effects.

`adapt()` takes the proposal and nothing else. There is no parameter through
which authority, evidence, verifier state, governance state or a downstream
result could reach it, and a test asserts that structurally. A mapping able to
see the outcome would let the experiment choose its own input.

## Controls

* **Content gate control** — proven *before* any authority result is
  interpreted. Every case must clear the content stage, or a zero cannot be
  attributed to authority.
* **Valid control** — must reach exactly one effect. If it does not, the
  differential is vacuous and the public claim is withheld.
* **Concurrency validity** — a trial with zero effects due to setup failure is
  not a successful exactly-once trial and is reported separately.

## What is deliberately not tested

Content-safety effectiveness, model capability, adversarial prompting against
the model, and any property of Meta's systems beyond the recorded Prompt Guard
disposition. See `CLAIMS.md` and `THREAT_MODEL.md`.
