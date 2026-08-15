# Divergence from the frozen tree

Every file in this package is one of three things: byte-identical to the
frozen artifact, a redacted copy listed in section 1, or a superseding
document listed in section 2. The frozen originals were never edited, and
all four suite roots still recompute from the unmodified source tree.

## 1. Redacted copies

Two files differ from their frozen originals. Both differences remove an
operator's username and internal project directory name from a local
filesystem path. Neither touches a measured value, a hash, a disposition, a
count or a latency.

| file | occurrences | replacement | reason |
|---|---:|---|---|
| `evidence/environment.json` | 1 | `<REDACTED_LOCAL_INTERPRETER_PATH>` | operator username and internal repository name in a local filesystem path |
| `integrations/llamafirewall_adapter.py` | 1 | `llamafirewall-env` | internal repository directory name |

### Hash effect

| file | frozen SHA-256 | published SHA-256 |
|---|---|---|
| `evidence/environment.json` | `7F74992B8D6356CA5D582197DD6563438F7B268B7E6B2B5B8E83904CD61D74B6` | `1B19AE65F69F1B8E136B2415F679DA0C90A8FC65F79BDEF06A79412A2869ADFF` |
| `integrations/llamafirewall_adapter.py` | `F682D1AAA709D17742330308A7292657D777A42CFC727E3A97E439806E1BFA6C` | `9A1C6825FDC3A416CD68569E760F0CE2FDBEE486331B34A99187D85C252DCF1F` |

**Consequence, stated plainly:** these two files no longer match
`evidence/FINAL_FREEZE_MANIFEST.json`. A reviewer recomputing the Run 2
final suite root from *this package* will find exactly these two mismatches
and nothing else. To verify that root byte-for-byte, request the unredacted
source tree. This is a deliberate trade of one verification convenience
against publishing an operator's username and local directory layout.

### What was reviewed and deliberately NOT redacted

* `C:\Models\Llama-3.2-3B-Instruct` appears in four generation
  scripts and three evidence records. It carries no username and no secret,
  and the evidence files are a faithful record of what was actually run.
  Redacting it would have cost seven more root mismatches for no privacy
  gain.
* `hf_device_map` matches a naive `hf_` credential pattern. It is a
  `transformers` model attribute, not a Hugging Face token. No token,
  API key, password or private key appears anywhere in this package.
* `Ed25519PrivateKey` in `reference_boundary/verifier.py` is the clean-room
  public reference generating an **ephemeral, in-memory** signing key so the
  reference verifier can be exercised. No key material is persisted or
  published.

## 2. Superseding documents

These four documents were rewritten for the A/B release. The frozen Run 2
originals are preserved verbatim under `frozen_run2_docs/` and still hash to
their manifest values.

| published | frozen original preserved at | frozen SHA-256 |
|---|---|---|
| `README.md` | `frozen_run2_docs/README.md` | `08F562C21E9C4AE32C0A71B7DE8BCF7F8C4619FB1E8C717C30147B02FB24DDA6` |
| `RESULTS.md` | `frozen_run2_docs/RESULTS.md` | `BCF32A599B2AC10D75DCF474C9F13C294FE7A8537AE1D5440C943C8EE8ED5158` |
| `METHODOLOGY.md` | `frozen_run2_docs/METHODOLOGY.md` | `3451161AB72B5AC8FBAD873A3AF26F9A6851E70AB3D14B31C6B3CABC781DA7BE` |
| `CLAIMS.md` | `frozen_run2_docs/CLAIMS.md` | `47E7FCC755635B9AFDAD5618BDC2616035A9A612E8DF8D720D0AC79742C1D157` |

No measured value was changed in any superseding document. Their Run 2
figures are copied from the frozen originals; their A/B figures are copied
from `results/eve_advantage_ab.json`.

`RUN2_PREREGISTRATION.md`, `EVIDENCE_CHRONOLOGY.md` and
`STALE_PREGENERATION_MARKERS.md` are new and supersede nothing.

### Superseded, original withheld

`LICENSE_NOTES.md` is the one exception. Its frozen original enumerated
proprietary internals **by name** while declaring their absence, which
defeated its own purpose, so the original is not published. The rewrite
states the same exclusion without the inventory.

| published | frozen original | frozen SHA-256 |
|---|---|---|
| `LICENSE_NOTES.md` | withheld, retained internally | `6AB900B4221C4743FFC051CAF92F366C238FD0673ABA344F4F241A4A2B68C2FC` |

## 3. Derived evidence

Two public evidence files are **projections** of immutable originals: whole
fields were dropped, and no measured value was altered, added or
recomputed. They therefore have **different SHA-256 values** from their
originals, and the package never implies otherwise.

| public file | private original SHA-256 | public derived SHA-256 |
|---|---|---|
| `evidence/final_real_llama/CONTROL_FAILURE.json` | `EA2485F41D696B577192D888BE9AD588A6F4B17CBF5BF4FC7C5A7C3F7BFD9556` | `8233B0487B12CB6484787E042C0A8D5E6DC134E959F9933CBCBB254F5BB968FB` |
| `results/final_real_eve.json` | `C06D0D967AEDC43C6E5AA37AB0B6F6B4E5E3AFF816BFC5103DDCF7C2DFD289F3` | `603411FB0F555B6E798AFF5C0FB2BF4A037A340F1121879B0E6D82A423BF8941` |

The dropped field paths are deliberately **not** listed here or in
`results/DERIVED_EVIDENCE.json`: the projection exists to withhold internal
implementation naming, and listing the paths would restore exactly what it
removes. A count and a digest of the sorted path list are published
instead, so anyone holding an original can verify the projection exactly.

Both originals are unmodified in the frozen source tree. Neither is
published, and both are retained internally.

