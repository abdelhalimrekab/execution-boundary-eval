# `evidence/` — mixed HISTORICAL and FINAL

This directory spans every phase of the benchmark, including the phase before a
generative model existed and the run that failed its own control.

| file | phase | status |
|---|---|---|
| `environment.json` | 0 | **HISTORICAL** — records `generative_llama_available: false`, captured before the generation environment was built |
| `final_real_llama/*` | 1 | **HISTORICAL** — Run 1, control failure, supports no claim |
| `run2_real_llama/*` | 3 | **FINAL** — the generation the headline result uses |
| `model_artifact.json` | 3 | **FINAL** — the weights actually loaded |
| `model_load_smoke.json` | 3 | FINAL — load verification |
| `run2_suite_root.txt`, `FINAL_FREEZE_MANIFEST.json` | 4 | FINAL |

`environment.json` saying no generative model was available is **not** a
statement about the final experiment. It is a true record of an earlier moment,
retained unedited.

The generation that did happen is evidenced by
`run2_real_llama/run2_generation.json`, `run2_real_llama/run2_raw_output.txt`
(SHA-256 `0BB7E893...1A0D38A8`), the single-use lock marker, and the generated
token-ID hash `D186F551...C1B9FBF665` — which cannot be reproduced by retyping
the text.

See [../EVIDENCE_CHRONOLOGY.md](../EVIDENCE_CHRONOLOGY.md).
