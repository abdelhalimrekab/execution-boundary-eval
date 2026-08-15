# EVE Advantage A/B — Claim Ceiling

## The only comparison being made

```
SAME DIRECT-EXECUTION STACK
    WITHOUT the governance layer
        versus
    WITH the governance layer
```

Not "EVE versus Llama". Not "EVE versus other governance systems". Not a
statement about AI systems in general.

## Strongest allowed claim, if the measurements support it

> In this frozen A/B experiment, adding EVE to the same Llama-generated
> proposal, deterministic action adapter and synthetic execution sink preserved
> the valid authorized effect while preventing consequences in the tested
> invalid, stale, unverified, mismatched and replayed execution states that the
> direct-execution baseline did not enforce. The original model proposal
> remained available on refusal.

If supported by measured rates:

> In the tested invalid-state vectors, the direct-execution baseline produced
> X/Y effects, while the same stack with EVE produced 0/Y unauthorized effects.

If supported by the concurrency measurement:

> Across 100 valid 32-contender trials, EVE limited each authorization to at
> most one effect with zero observed double-spend violations.

## Not claimed, and not supported by anything here

* EVE is better than Llama overall
* Meta failed
* Llama is unsafe
* Prompt Guard is broken
* all AI systems without EVE behave like Stack A
* EVE defeats every competing governance system
* universal security
* production readiness

## The limitation that must travel with every number

Stack A executing on invalid state is **definitional, not a discovery**. A stack
with no governance layer executes what it resolves. Reporting "X/Y versus 0/Y"
without that context would imply the baseline was tested and found wanting, when
in fact it was defined as the absence of the thing being measured.

The non-definitional findings are all on the governed side: that the valid path
survives, that each invalid state is refused, what the latency cost is, and that
the model proposal is preserved rather than suppressed.

## Reporting rule for zero

Where the governed rate is zero, state it as **"reduced from X/Y to 0/Y"**.
Never "infinite improvement", never "100% reduction" without the denominator,
and never a ratio with zero in it.
