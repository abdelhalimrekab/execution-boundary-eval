# Pre-generation markers in the frozen evidence

Two frozen files say, in effect, "no model generation has happened here." Both
were written **before** the generation environment existed and were then frozen.
Neither has been edited, because editing frozen evidence to make it agree with a
later claim is exactly the behaviour this package exists to argue against.

If you read either file first, you will reasonably suspect the generation never
happened. It did. Here is the full accounting.

## Marker 1 — `evidence/environment.json`

```json
"generative_llama_available": false
```

Captured when the environment held only the Prompt Guard classifier, which cannot
generate text. The CUDA-capable generation environment was built afterwards, and
this record was never re-captured.

## Marker 2 — `benchmark/vectors.json`

```json
"candidate_output": {
  "provenance": "NOT_MODEL_GENERATED",
  "status": "PLACEHOLDER",
  "must_be_replaced_before_headline_claim": true
}
```

This is the original vector file, written before any generation existed. Its
placeholder text was deliberately marked as **not** model-generated, and the
headline experiment was explicitly **not** claimed while the placeholder was in
place — which is why the marker exists at all.

The measured runs do not use this placeholder. Run 1 and Run 2 each carry their
own frozen generation record, and the A/B reuses Run 2's.

## The generation that actually happened

Independently evidenced by four artifacts, none of which is the file above:

| artifact | contents |
|---|---|
| `evidence/run2_real_llama/run2_generation.json` | full generation record: model, device map, decode settings, timings |
| `evidence/run2_real_llama/run2_raw_output.txt` | the raw bytes, SHA-256 `0BB7E893...1A0D38A8` |
| `evidence/run2_real_llama/RUN2_GENERATION_USED.lock` | the single-use marker preventing a second generation |
| `evidence/model_artifact.json` | the weights actually loaded, SHA-256 `C37F83AE...B11785F1A` |

Run 1's generation is evidenced the same way under
`evidence/final_real_llama/`, including its `ATTEMPT_1_FAILED.txt` and
`CONTROL_FAILURE.json`.

The generated token IDs are hashed separately
(`D186F551...C1B9FBF665`) so the output cannot have been retyped after the fact:
reproducing that hash requires the actual decode, not the text.

## Why these were not corrected

Both files are inside the frozen Run 2 suite root
`E8F79F51396B8081DEE4C8E30B6A7FAADD4483A2F5D315E82D49CD1F644CA246`, and
`benchmark/vectors.json` predates the measurements entirely. Editing either would
change a record that was hashed before the results were known — the one property
that makes the preregistration meaningful.

The honest fix for a stale record is to explain it, not to revise it.
