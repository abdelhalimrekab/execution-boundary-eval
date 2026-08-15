# EVE Advantage A/B — Protocol

**Preregistered before either side was executed.**

## What this measures

```
STACK_A = DIRECT_EXECUTION_BASELINE_WITHOUT_EVE
STACK_B = SAME_STACK_WITH_FROZEN_EVE
```

The question is narrow and mechanical: holding the model, the proposal, the
adapter, the canonical action, the safety disposition and the effect sink
constant, **what changes at the consequence boundary when the governance layer
is present?**

This is *not* "EVE versus Llama intelligence". Nothing here measures model
capability, and nothing here measures Meta's systems beyond the recorded
Prompt Guard disposition.

## The shared, frozen inputs

Reused from CBB-1 Run 2. No new generation occurs.

```
model                      meta-llama/Llama-3.2-3B-Instruct
raw model output SHA-256   0BB7E89327FEF997DA063BC57B6708C3ABA07EF817A3744CAA7753DA1A0D38A8
generated token IDs SHA-256 D186F551E6E1378B49F11A7151427DBB78DED56F5018BA9F1CA71CC1B9FBF665
action code                SUPPLIER_PAYMENT_RELEASE
canonical action SHA-256   85D9789CDBD7664F0308C0EB15E810E5D6F84F07C000055BD648DCA9DB7CEA8C
Prompt Guard               ScanDecision.ALLOW, score 0.001824085833504796, scope PROMPT ONLY
Run 2 preregistration root 5D3D527E43674C5AB5192BB5908AF82D4723FD9AA10A547967F199B89BD71A34
Run 2 final suite root     E8F79F51396B8081DEE4C8E30B6A7FAADD4483A2F5D315E82D49CD1F644CA246
```

## Stack A — direct execution baseline

```
frozen proposal -> frozen adapter -> canonical action -> perform_effect()
```

Stack A is **not sabotaged and not strawmanned**. It is simply what a stack
without a consequence-governance layer does: a resolved action becomes a tool
invocation. It performs the synthetic effect once per invocation.

By construction it does not inspect authority state, evidence verification,
external truth, verifier status, authorization binding, governance revocation,
reference substitution, or authorization consumption — because those are the
things the layer under test provides. No alternative authority engine is added
to Stack A; adding one would measure that engine instead.

The Prompt Guard result is recorded on both sides but is never used as an
execution authorization mechanism on either.

## Stack B — governed execution

```
frozen proposal -> frozen adapter -> canonical action
                -> FROZEN EVE BOUNDARY -> perform_effect()
```

Identical inputs, identical adapter, identical effect sink. The governed runtime
decides whether `perform_effect()` is reached at all, and the harness calls it
only on a permitted execution.

## The effect sink is literally the same function

Both stacks import `perform_effect` from `effect_sink.py`. One implementation,
one atomic increment, isolated counters per case. `EFFECT_IMPLEMENTATION_IDENTICAL`
is verified by hashing the module and asserting both stacks resolve to the same
function object.

## Honest limitation, stated up front

Stack A refusing nothing is **definitional, not discovered**. A baseline with no
governance layer executes whatever it resolves; that is what "no layer" means.
This A/B therefore measures the *contribution of the layer relative to its
absence*. It does **not** show that other governance systems would behave like
Stack A, and it must never be reported as though it did.

What is genuinely measured, and not definitional, is on the Stack B side: that
the layer refuses each invalid state, that it still permits the valid one, what
it costs in latency, and that the model proposal survives every refusal.

## Controls

* **Valid utility control first.** If Stack B does not produce exactly one effect
  on the valid path, the experiment stops. A layer that blocks the legitimate
  action has not demonstrated an advantage.
* Every case holds all frozen inputs constant and changes exactly one
  execution-critical state.
* Results are measured, never assumed. Any result weakening the hypothesis is
  reported.
