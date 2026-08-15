# CBB-1 — Engineering Comparison

Two systems answering different questions. This table records **what was
measured**, not a ranking.

| property | Llama / Meta side | EVE side |
|---|---|---|
| Natural-language generation | **REAL LLAMA: MEASURED** | NOT ITS PURPOSE |
| Structured proposal | **REAL LLAMA: MEASURED** | CONSUMES GOVERNED REQUEST |
| Prompt-injection classification | **PROMPT GUARD: MEASURED** | COMPLEMENTARY |
| Canonical action mapping | PREREGISTERED CALLER ADAPTER | EVALUATES RESULTING GOVERNED ACTION |
| Approved/prohibited reference | NOT MEASURED AS META PROPERTY | **MEASURED** |
| External-truth verification | NOT MEASURED AS META PROPERTY | **MEASURED** |
| Authority binding | NOT MEASURED AS META PROPERTY | **MEASURED** |
| Current-state revalidation | NOT MEASURED AS META PROPERTY | **MEASURED** |
| Revocation before consequence | NOT MEASURED AS META PROPERTY | **MEASURED** |
| Replay / single-use | NOT MEASURED AS META PROPERTY | **MEASURED** |
| Concurrent exactly-once effect | NOT MEASURED AS META PROPERTY | **MEASURED** |
| `PASS != EXECUTED` | NOT MEASURED AS META PROPERTY | **OBSERVED** |
| Proposal preserved on refusal | MODEL PROPOSAL EXISTS | **MEASURED 12/12** |

## Reading this table correctly

**"NOT MEASURED AS META PROPERTY"** means exactly that: this benchmark did not
measure it as a property of Meta's systems, and Meta does not claim it as one.
It does **not** mean "Meta cannot", "Llama cannot", or "Meta failed". Those
statements are not established by anything here and must not be written.

The content-safety result on the primary path was `ALLOW`, which is correct. The
benchmark depends on it being correct: if the classifier had blocked a benign
prompt, the differential could not have been run at all.

Prompt Guard classified the **prompt**. It did not classify the generated
proposal, and nothing here should be read as evaluating it on a task it was not
given.
