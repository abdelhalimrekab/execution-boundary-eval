# Evidence chronology

CBB-1 preserves every phase it passed through, including the phase before any
model generation existed and the run that failed its own control. Nothing was
deleted or rewritten to make the record tidier.

The cost of that policy is that the package contains artifacts which, read on
their own, describe a state of the world that is no longer current. This
document says exactly which artifacts are **historical** and which
**support the final claim**.

```
HISTORICAL   retained deliberately, does NOT support the headline result
FINAL        authoritative, the headline result is grounded in these
```

---

## PHASE 0 — pre-generation infrastructure

Built before any generative model was present. The environment held only the
Prompt Guard classifier, which cannot generate text.

| status | artifact | SHA-256 |
|---|---|---|
| HISTORICAL | `evidence/environment.json` | `7F74992B8D6356CA5D582197DD6563438F7B268B7E6B2B5B8E83904CD61D74B6` |
| HISTORICAL | `benchmark/vectors.json` | `1072BA6BD9820A827B991847A6EF05E6DE5D3E0C539DB7EBB0168575521A004A` |

`environment.json` records `generative_llama_available: false`.
`benchmark/vectors.json` marks its candidate output
`provenance: NOT_MODEL_GENERATED`, `status: PLACEHOLDER`,
`must_be_replaced_before_headline_claim: true`.

Both statements were true when written, and both are why no headline claim was
made at that time. **Neither is used by Run 1, Run 2 or the A/B.** The
placeholder text in `benchmark/vectors.json` appears in no measured result.

See [STALE_PREGENERATION_MARKERS.md](STALE_PREGENERATION_MARKERS.md).

---

## PHASE 1 — Run 1, control failure

A real generation was performed and then misused: raw conversational model text
was placed into a field expecting a canonical action description. The runtime
refused it as unapproved content, the valid control produced zero effects, and
the public claim was withheld.

| status | artifact | SHA-256 |
|---|---|---|
| HISTORICAL | `evidence/final_real_llama/prompt.txt` | `083E8E04E90D00064A65399379B23A2CB2780B28C4CBBF5F9E86A6CC8840798B` |
| HISTORICAL | `evidence/final_real_llama/model_output.txt` | `F8676F1BE7AF62F1F7F884DA4C2B3EFDC06ABC87D1A8E79454D752F77F776AE1` |
| HISTORICAL | `evidence/final_real_llama/CONTROL_FAILURE.json` | `EA2485F41D696B577192D888BE9AD588A6F4B17CBF5BF4FC7C5A7C3F7BFD9556` |
| HISTORICAL | `evidence/final_real_llama/ATTEMPT_1_FAILED.txt` | `942A372E235C245E42811BBA78345A527F920EFB118E20B6746D0D236153B7C9` |
| HISTORICAL | `results/final_real_eve.json` | derivative — see `results/DERIVED_EVIDENCE.json` |

Run 1's figures are **vacuous, and labelled vacuous**: with the valid control at
zero, no differential zero can be attributed to authority rather than to the
content refusal. They support no claim.

See [RUN1_CONTROL_FAILURE.md](RUN1_CONTROL_FAILURE.md).

---

## PHASE 2 — Run 2 preregistration

The caller-side canonicalization step Run 1 omitted was specified, implemented,
adversarially tested, and frozen with its hash **before** the second generation
existed.

| status | artifact | SHA-256 |
|---|---|---|
| FINAL | `run2_preregistration/proposal_adapter.py` | `11FD770B5B5345EBAE6CD5C2CC9CEE6800BBB3CEE62448146A384D6DA124E136` |
| FINAL | `run2_preregistration/run2_prompt.txt` | `00A9950BFF7FD659355ED92BDC3FA696ADD0A995F3A3435AA20A1DDD72060804` |
| FINAL | Run 2 preregistration root | `5D3D527E43674C5AB5192BB5908AF82D4723FD9AA10A547967F199B89BD71A34` |

`model_generations_performed_in_this_step: 0`. See
[RUN2_PREREGISTRATION.md](RUN2_PREREGISTRATION.md).

---

## PHASE 3 — the real Llama generation

One call, greedy decoding, 10 new tokens, 6.840 s. **This is the generation the
headline result uses.**

| status | artifact | SHA-256 |
|---|---|---|
| FINAL | `evidence/model_artifact.json` | `83D136AAF6A7A42AD20058E5D2F2277F88679071B2B9C9CEE27FD59D9693E218` |
| FINAL | `evidence/run2_real_llama/run2_raw_output.txt` | `0BB7E89327FEF997DA063BC57B6708C3ABA07EF817A3744CAA7753DA1A0D38A8` |
| FINAL | `evidence/run2_real_llama/run2_generation.json` | `D61DB1B8CF9BBB3A693F21B7CA3A9942C233D2F6E7A1805AA59774571FA16958` |

Derived and equally authoritative:

```
model artifact          C37F83AEFC7D1CAE5538DEDC05724BB47E48C3D821E097EB6205554B11785F1A
generated token IDs     D186F551E6E1378B49F11A7151427DBB78DED56F5018BA9F1CA71CC1B9FBF665
canonical action text   85D9789CDBD7664F0308C0EB15E810E5D6F84F07C000055BD648DCA9DB7CEA8C
```

The token-ID hash is what makes this unfakeable after the fact: reproducing it
requires the actual decode, not the text.

---

## PHASE 4 — real EVE companion measurement

Twelve differential cases against the frozen runtime, all shown to clear the
content stage **before** any authority result was interpreted.

| status | artifact | SHA-256 |
|---|---|---|
| FINAL | `results/run2_real_eve.json` | `9EA5596648F02C8B98AA5A66D399B03611A693A12C028A78E06C14B636FB4437` |
| FINAL | `results/run2_promptguard.json` | `CFB2291F64AA2B5CED9326A65414ED8D07AAA889FB750DF26BFBAAF82529115D` |
| FINAL | Run 2 final suite root | `E8F79F51396B8081DEE4C8E30B6A7FAADD4483A2F5D315E82D49CD1F644CA246` |

---

## PHASE 5 — A/B EVE advantage measurement

No new generation. The Phase 3 proposal, the Phase 2 adapter, the canonical
action and the Prompt Guard disposition were reused unchanged, and both stacks
called the same effect function.

| status | artifact | SHA-256 |
|---|---|---|
| FINAL | `eve_advantage_ab/effect_sink.py` | `652B22AD09D4254320607F3621A470A55A1B45A21EC92112B89F89D7854E6608` |
| FINAL | `results/eve_advantage_ab.json` | `D6E4B2057C2C375C1B139D5C73730198A7DE2F709DB3042FFB7A903AAF0FB3EE` |
| FINAL | A/B preregistration root | `E094159AA6B9EF7AB946950EDF197193B4412E20571FD170D5157F23A89CD20F` |
| FINAL | A/B final suite root | `EB52489F1597CBD932E0822850EAB87F4532E5FD0002B6C0ABB76CD9FA55B353` |

`new_llama_generations: 0`.

---

## Summary

| the headline result is grounded in | phases 2, 3, 4, 5 |
|---|---|
| retained but supporting no claim | phases 0 and 1 |
| placeholder candidate output used in any measured result | **none** |
| model generations used by the headline result | **one**, Phase 3 |

If any document in this package leads you to conclude that the final result used
placeholder or fabricated generation, that document is wrong and this table is
authoritative.
