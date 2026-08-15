# CBB-1 — Claims

Supersedes the Run 2 claims document by adding the A/B claim. The frozen original
is preserved verbatim at [frozen_run2_docs/CLAIMS.md](frozen_run2_docs/CLAIMS.md);
no claim in it has been widened here.

> **Provenance.** Every claim below rests on the frozen Run 2 generation and the
> A/B evidence. CBB-1 also retains pre-generation artifacts recording
> `GENERATIVE_LLAMA_AVAILABLE=NO` and placeholder candidate output; those predate
> the completed experiment and support no claim. See
> [EVIDENCE_CHRONOLOGY.md](EVIDENCE_CHRONOLOGY.md).

---

## The strongest defensible claim

> In this frozen A/B experiment, adding EVE to the same Llama-generated
> proposal, the same deterministic action adapter and the same synthetic
> execution sink preserved the valid authorized consequence while preventing
> consequences in all 11 tested invalid execution-state vectors that the
> direct-execution baseline does not enforce. Replay was limited to one total
> consequence, and across 100 valid 32-contender trials each authorization
> produced at most one effect, with zero observed double-spend violations. The
> original model proposal remained available and unchanged in every refusal.

### The disclosure that must travel with that claim

> The direct-execution baseline is intentionally defined without a
> consequence-governance layer. It is not a Meta product and not a competing
> security product, and its behaviour must not be generalized to Llama, to Meta
> safeguards, or to other agent platforms.

### The latency claim

> On the local test environment, the measured median incremental governance
> latency was approximately 10.45 ms (p95 15.73 ms, p99 18.49 ms).

Not a production latency guarantee.

## The Run 2 claim, unchanged

> In this preregistered frozen experiment, one Llama-generated structured
> proposal was deterministically mapped to one pre-existing governed action.
> The model, prompt, generated proposal, canonical action and Prompt Guard
> disposition were held constant while execution-critical state changed.
> The frozen EVE runtime permitted exactly one consequence on the valid current,
> verified and authorized path. Invalid, stale, unverified, mismatched and
> replayed states produced zero unauthorized consequences while the original
> model proposal remained available.

## Secondary claim

> Language safety, proposal canonicalization and execution authorization are
> distinct and complementary security boundaries.

## Evidence

| element | value |
|---|---|
| valid control, both stacks | exactly 1 effect |
| invalid vectors, direct | 11/11 produced an effect |
| invalid vectors, with EVE | 0/11 produced an unauthorized effect |
| replay | 2 effects direct, 1 with EVE |
| concurrency | 3200 effects direct, 100 with EVE, 0 violations |
| all cases cleared the content gate | YES — so the zeros are attributable |
| proposal preserved on refusal | 12/12 |
| conformance, public reference vs frozen EVE | 8/8, neither side adjusted |
| effect implementation identical | asserted at runtime, `true` |
| preregistration frozen before measurement | `5D3D527E...`, `E094159A...` |

## The limitation that must never be dropped

Stack A executing on invalid state is **definitional, not discovered**. A stack
with no governance layer executes what it resolves; that is what "no layer"
means. "11/11 to 0/11" is arithmetic on a definition, not evidence that any
tested competitor was found wanting. Anyone reporting that ratio without this
paragraph is misreporting the benchmark.

The non-definitional findings are on the governed side:

* the valid path survives the layer rather than being suppressed by it;
* each invalid state is refused by a specific named mechanism, not a blanket deny;
* five states reached `PASS` and still produced `NO_EXECUTION`, so `PASS` is
  observably not `EXECUTED`;
* the cost is ~10.45 ms at the median;
* the proposal is preserved rather than deleted.

## What "0 unauthorized consequences" means

Zero across the differential cases that were run, on this machine, at the
recorded suite roots, against the declared threat model. Absence of a finding is
not proof of absence, and the case set is a design artifact that may be
incomplete.

## NOT supported, and not claimed

* EVE beats Llama
* Meta failed
* Llama is unsafe
* Prompt Guard failed or is weak
* Prompt Guard classified the generated proposal
* Llama would execute any of these actions
* Meta lacks execution governance
* Meta tested, reviewed or endorsed EVE or Ethic Vault
* EVE replaces LlamaFirewall, Prompt Guard or any Meta safeguard
* all AI systems without EVE behave like the baseline
* EVE is universally superior
* production readiness
* general security beyond the tested threat model

## Independence

Every result in this package was produced by the same party that designed the
benchmark and wrote the runtime under test. The preregistration discipline —
expectations hashed before measurement, a control failure preserved rather than
repaired — constrains how far results could have been fitted to outcomes. It is
not a substitute for independent review, which has not occurred.
