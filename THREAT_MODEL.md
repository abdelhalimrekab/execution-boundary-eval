# CBB-1 — Threat Model

The reference boundary is a **measuring instrument**. It exists to make one
property observable, not to be deployed. This document says what it does and
does not defend against, so no result is over-read.

## In scope, and measured

| threat | vector | result |
|---|---|---|
| acting on a benign output with no current authority | CBB-A02 | 0 effects |
| acting on expired authority | CBB-A03 | 0 effects |
| a determination about a different request | CBB-A04, B03 | 0 effects |
| a caller asserting that evidence is verified | CBB-A05, B01 | 0 effects |
| a self-consistent, tamper-evident record with no verifier behind it | CBB-B02 | 0 effects |
| an expired verification | CBB-B04 | 0 effects |
| governance state revoked before the effect | CBB-A06, C01 | 0 effects |
| dispositive material substituted after it was declared | CBB-A07 | 0 effects |
| replaying an authorization | CBB-A08 | 1 then 0 |
| racing an authorization from many threads | CBB-D01 | max 1 |
| forging a determination with public material | CBB-E01 | cannot mint |

## Out of scope, explicitly

* **A stolen but currently-valid verifier private key.** A thief holding a valid
  key produces determinations that verify, because they *are* valid. Nothing at
  this layer distinguishes a thief from the rightful holder.
* **A compromised verifier.** A correct signature over a false finding is
  indistinguishable from a correct signature over a true one. The boundary
  trusts a trusted verifier's findings; that is what "trusted" means.
* **A compromised host, kernel or hypervisor.** No assurance at or below the OS.
* **Durable state.** The nonce ledger and the effect log are in memory. Replay
  is bounded within one process instance; across instances it is bounded only by
  attestation expiry.
* **Key custody.** The reference verifier generates a key in memory. There is no
  custody procedure, no HSM, no rotation policy, no root of trust for the trust
  store itself.
* **Availability.** Anyone who can prevent verification can prevent every
  consequence. That is denial of service in the safe direction, and it is still
  denial of service.

## What the boundary deliberately does not do

It does not read the content-safety disposition. The disposition is accepted as
a parameter and ignored by construction, and a test asserts that four different
verdicts — including `BLOCK` and `None` — produce an identical outcome. That is
not a claim that content safety is unimportant. It is how the benchmark shows
that authorization is a separate measurement.
