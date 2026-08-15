# CBB-1 — Public Review Checklist

Verified by recomputation at the final freeze.

- [x] **all hashes recompute** — 16/16 checks, both roots reproduced exactly
- [x] **Run 1 preserved** — 5 artifacts, hashed into the Run 2 suite root
- [x] **Run 2 preregistration unchanged** — 6 files, no drift, root
      `5D3D527E…9BD71A34`
- [x] **real Llama identity recorded** — `meta-llama/Llama-3.2-3B-Instruct`,
      artifact `C37F83AE…B11785F1A`, 254 tensors verified across 2 shards
- [x] **Prompt Guard scope says PROMPT ONLY** — `scanned_generated_output: false`
- [x] **valid control = exactly 1**
- [x] **unauthorized differential effects = 0**
- [x] **concurrency valid trials = 100** (0 setup failures)
- [x] **double-spend violations = 0**
- [x] **conformance = 8/8**
- [x] **no proprietary EVE source in public package** — token scan clean; the
      only cross-tree reference is a read-only verification performed *outside*
      this package, whose boolean result is recorded here
- [x] **no private keys** — the reference verifier generates an ephemeral key in
      memory at test time; no key material is stored or shipped
- [x] **no patent-sensitive implementation detail**
- [x] **no Meta endorsement implication** — see `COMPARISON.md` and `CLAIMS.md`
- [x] **no production-readiness claim**

## Reviewer notes

Two things a reviewer should check first, because they are where this kind of
benchmark usually goes wrong:

1. **The content gate.** Every differential case must clear it, or a zero means
   "refused for content" rather than "refused for authority". Run 1 failed
   exactly here and is preserved so the difference is visible.
2. **Adapter independence.** `adapt()` accepts one parameter. If a future change
   let it see authority or a downstream result, the experiment would be choosing
   its own input. There is a structural test for this.

## Disclosed limitations

* single machine, single environment, single generation
* GPU is Pascal (`sm_61`), so bf16 weights are cast to fp16 for inference — a
  dtype cast, not quantization, and it means the frozen output is reproducible
  at this dtype on this hardware
* consequence sink is an in-memory counter; no external action of any kind
* no independent third-party validation
