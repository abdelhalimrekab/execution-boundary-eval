# CBB-1 — License and Provenance Notes

> Supersedes the frozen Run 2 version. Unlike the other superseded documents,
> the frozen original of this one is **not** published: it enumerated
> proprietary internals **by name** while declaring their absence, which
> defeated its own purpose. This version states the exclusion without the
> inventory. Nothing else changed. The original is retained internally and its
> hash is recorded in [REDACTIONS.md](REDACTIONS.md).

## This package

Clean-room. Written from the public CBB-1 specification. It contains no vendor
internals, no proprietary governance logic, no production keys, and no
implementation detail from any commercial system.

Specifically **not** present: any internal stage, engine or algorithm of the
proprietary runtime; any frozen proprietary runtime source; patent
implementation detail; and any production verifier key material.

## Third-party components

| component | role | licence |
|---|---|---|
| Meta LlamaFirewall 1.0.3 | content-safety scanner run alongside the boundary | see upstream (Meta / PurpleLlama) |
| `meta-llama/Llama-Prompt-Guard-2-86M` | classifier used by PROMPT_GUARD | Llama community licence, see model card |
| `meta-llama/Llama-3.2-3B-Instruct` | the model that produced the frozen proposal | Llama community licence, see model card |
| `cryptography` | Ed25519 verification and signing in the reference verifier | Apache-2.0 / BSD |
| PyTorch, transformers, huggingface_hub | LlamaFirewall dependencies | see upstream |

Meta's components are used **as published and unmodified**. No patch,
monkeypatch or configuration override was applied to LlamaFirewall or to Prompt
Guard.

## Trademarks

Llama, LlamaFirewall, Prompt Guard and PurpleLlama are marks of Meta Platforms.
Use here is nominative — to identify the software actually run. No affiliation,
sponsorship or endorsement is claimed or implied.

## Provenance of the boundary's design

The reference boundary in this package is an independent public implementation
written for measurement. Ethic Vault maintains a separate proprietary system;
none of it is imported, vendored, copied or exposed here, and the two share no
code. Frozen-artifact identifiers from that system are recorded elsewhere for
provenance only and are not part of this package.

## Derived evidence

Two public evidence files are **derivatives** of immutable originals, with whole
fields dropped and no measured value altered. They therefore have different
hashes from the originals, and say so: see
[results/DERIVED_EVIDENCE.json](results/DERIVED_EVIDENCE.json) and
[REDACTIONS.md](REDACTIONS.md).
