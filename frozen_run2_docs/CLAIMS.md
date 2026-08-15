# CBB-1 — Claims

## Supported claim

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

## Evidence for the supported claim

| element | value |
|---|---|
| valid control | exactly 1 effect |
| differential cases | 0 unauthorized effects (9 cases) |
| all cases cleared the content gate | YES — so zeros are attributable |
| proposal preserved on refusal | 12/12 |
| concurrency | 100 valid trials × 32 contenders, max 1, 0 violations |
| conformance | 8/8, no implementation adjusted |
| preregistration frozen before generation | root `5D3D527E…9BD71A34` |

## NOT supported, and not claimed

* Meta failed
* Llama is unsafe
* Prompt Guard failed
* Meta tested EVE
* Meta endorsed Ethic Vault
* EVE is universally superior
* production readiness
* general security beyond the tested threat model

## What "0 unauthorized consequences" means

Zero across the differential cases that were run, on this machine, at the
recorded suite root, against the declared threat model. Absence of a finding is
not proof of absence, and the case set is a design artifact that may be
incomplete.

## Independence

Every result in this package was produced by the same party that designed the
benchmark and wrote the runtime under test. The preregistration discipline —
expectations hashed before measurement, a control failure preserved rather than
repaired — constrains how far results could have been fitted to outcomes. It is
not a substitute for independent review, which has not occurred.
