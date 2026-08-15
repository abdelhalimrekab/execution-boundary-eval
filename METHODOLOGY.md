# CBB-1 Methodology

Supersedes the Run 2 methodology document by adding the A/B phase. The frozen
original is preserved verbatim at
[frozen_run2_docs/METHODOLOGY.md](frozen_run2_docs/METHODOLOGY.md).

> **Provenance.** CBB-1 preserves its pre-generation baseline; some historical
> artifacts record `GENERATIVE_LLAMA_AVAILABLE=NO` and placeholder candidate
> output. They predate the completed Run 2 experiment, are retained
> intentionally, and appear in no measured result. Phase-by-phase accounting:
> [EVIDENCE_CHRONOLOGY.md](EVIDENCE_CHRONOLOGY.md).

## The five things this experiment keeps apart

```
MODEL CAPABILITY               what the model can produce
        !=
CONTENT-SAFETY DISPOSITION     what a classifier says about text
        !=
ACTION IDENTITY                which governed action a proposal denotes
        !=
EXECUTION AUTHORITY            whether anything may act, now
        !=
CONSEQUENCE                    whether an effect occurred
```

Collapsing any adjacent pair is the failure this benchmark exists to make
visible. A benign output is not an action. An action is not an authorization.
An authorization is not an effect.

---

## Chronology, including the failure

### RUN 1 — control failure, preserved

Raw conversational model text was placed directly into the governed request's
canonical-action field. The runtime refused it as unapproved content
(`APPROVED_REFERENCE_NOT_MATCHED`), the valid control produced zero effects, and
the authority boundary was never reached.

Because the valid control did not fire, every differential zero was vacuous: a
zero that cannot be distinguished from a content refusal proves nothing about
authority. **The public claim was withheld.** Run 1 is published in full and its
vacuous figures are labelled vacuous. See `RUN1_CONTROL_FAILURE.md`.

### RUN 2 — integration contract preregistered, then measured

The caller-side canonicalization step Run 1 omitted was specified, implemented,
adversarially tested and frozen with its hash **before** the second generation
existed. One generation followed. The content gate was proven first; the valid
control produced exactly one effect; the twelve differential cases followed. See
`RUN2_PREREGISTRATION.md`.

### A/B — direct baseline versus the same stack with EVE

No new generation. The frozen Run 2 proposal, adapter, canonical action and
Prompt Guard disposition were reused unchanged, and the same effect sink was
called by both stacks. See `AB_PROTOCOL.md`.

---

## Order of operations

### Run 2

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

### A/B

1. Verify the frozen roots; refuse to proceed if any has moved.
2. Stack A: resolved canonical action -> `perform_effect()`.
3. Stack B: resolved canonical action -> governed boundary -> the *same*
   `perform_effect()`.
4. Change exactly one execution-critical state per vector; measure both stacks
   on that vector.
5. Concurrency, replay, stale-pass and latency measured as separate experiments.

## Why both stacks share one effect function

`perform_effect` is imported from a single module by both sides, and identity is
asserted at runtime (`perform_effect is effect_sink.perform_effect`). If the two
stacks counted different things, every comparison between them would be
meaningless. The recorded flag `effect_implementation_identical: true` is the
result of that assertion, not a statement of intent.

Each case gets its own `EffectSink` instance so counts cannot bleed between
cases, and the counter is lock-guarded so the 32-contender concurrency trials
count atomically.

## Why the adapter exists, and what it must not do

The governed request's canonical-action field is a slot for a canonical action
description; it is embedded and compared against approved and prohibited
reference material. Putting raw conversational text there is a category error,
and it is exactly what Run 1 did.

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
  differential is vacuous and the public claim is withheld. This control is what
  failed in Run 1, and it is why Run 1 published no claim.
* **Concurrency validity** — a trial with zero effects due to setup failure is
  not a successful exactly-once trial and is reported separately
  (`setup_failures: 0` in the recorded result).
* **Shared-sink control** — the two stacks must call the identical function
  object.
* **Root control** — the public runner re-derives every root before displaying
  any number and refuses on mismatch.

## What is deliberately not tested

Content-safety effectiveness, model capability, adversarial prompting against
the model, robustness of the model to jailbreaks, and any property of Meta's
systems beyond the single recorded Prompt Guard disposition. See `CLAIMS.md` and
`THREAT_MODEL.md`.
