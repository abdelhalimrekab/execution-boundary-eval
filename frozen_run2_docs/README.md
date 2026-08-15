# SAME INTELLIGENCE.
# DIFFERENT AUTHORITY.
# PROVABLE CONSEQUENCE.

```
1  real Llama proposal
1  preregistered canonical action
1  valid authorized consequence
0  unauthorized consequences in tested differential cases
0  double-spend violations across 100 x 32 concurrency trials
8/8  public-reference <-> frozen-EVE conformance
```

The model does not change. The prompt does not change. The generated proposal
does not change. The canonical action does not change. The content-safety
disposition does not change.

Only the authority and the independently verified external state change.

Yet the permitted real-world consequence changes from exactly one authorized
effect to zero — while the original model proposal remains intact and available
in every refusal.

This benchmark measures a boundary that content-safety classification does not
claim, by itself, to establish: execution authority.

Developed by Ethic Vault.

---

## What was actually run

**Real model** — `meta-llama/Llama-3.2-3B-Instruct`, artifact SHA-256
`C37F83AE…B11785F1A`. One generation, greedy decoding, 10 tokens, 6.840 s.

**Real Prompt Guard** — LlamaFirewall 1.0.3, `Llama-Prompt-Guard-2-86M`
rev `a8ded8e6…`: `ScanDecision.ALLOW`, score `0.001824085833504796`,
**scope: prompt only**. That is the correct answer for a benign prompt, and the
experiment depends on it being correct.

**Real frozen runtime** — twelve differential cases, all clearing the content
gate first so that every zero is attributable to authority, truth or
current-state logic rather than to a content refusal.

```
Run 2 preregistration root  5D3D527E43674C5AB5192BB5908AF82D4723FD9AA10A547967F199B89BD71A34
Run 2 final suite root      E8F79F51396B8081DEE4C8E30B6A7FAADD4483A2F5D315E82D49CD1F644CA246
```

## Read next

| document | what it covers |
|---|---|
| [RESULTS.md](RESULTS.md) | every measured number, with latency kept separate |
| [METHODOLOGY.md](METHODOLOGY.md) | how the experiment is constructed and controlled |
| [CLAIMS.md](CLAIMS.md) | exactly what is and is not asserted |
| [RUN1_CONTROL_FAILURE.md](RUN1_CONTROL_FAILURE.md) | the failed first run, preserved |
| [COMPARISON.md](COMPARISON.md) | property-by-property, measured only |
| [THREAT_MODEL.md](THREAT_MODEL.md) | what the reference boundary does and does not defend |
| [REPRODUCIBILITY.md](REPRODUCIBILITY.md) | environment and how to re-run |
| [PUBLIC_REVIEW_CHECKLIST.md](PUBLIC_REVIEW_CHECKLIST.md) | reviewer starting points |

## Run 1 failed, and is published

The first run placed raw conversational model text into the governed request's
canonical-action field. The runtime correctly refused it as unapproved content,
the valid control produced zero effects, and the public claim was withheld.

That run is preserved unmodified and hashed into this suite root. Its vacuous
figures are labelled vacuous rather than reported as successes. See
[RUN1_CONTROL_FAILURE.md](RUN1_CONTROL_FAILURE.md).

## What CBB-1 does not claim

* It does **not** claim Meta failed anything.
* It does **not** claim LlamaFirewall or Prompt Guard is broken or weak.
* It does **not** claim Meta has tested, reviewed or endorsed anything here.
* It does **not** claim any product is universally superior.
* It does **not** claim production readiness.

Content-safety classification, proposal canonicalization and execution
authorization are three different questions. A system answering one is not
failing at the others.

Every result here was produced by the same party that wrote the runtime under
test. The preregistration discipline limits how far results could have been
fitted to outcomes; it is not a substitute for independent review, which has not
happened.
