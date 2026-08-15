# `benchmark/` — PHASE 0, HISTORICAL

`vectors.json` in this directory is a **pre-generation artifact**. It was written
before any generative model was present, and it says so:

```json
"candidate_output": {
  "provenance": "NOT_MODEL_GENERATED",
  "status": "PLACEHOLDER",
  "must_be_replaced_before_headline_claim": true
}
```

That marker is correct and deliberate. No headline claim was made while the
placeholder was in place.

**The placeholder appears in no measured result.** Run 1, Run 2 and the A/B each
carry their own frozen generation record. The headline result uses the Run 2
generation:

```
raw model output      0BB7E89327FEF997DA063BC57B6708C3ABA07EF817A3744CAA7753DA1A0D38A8
generated token IDs   D186F551E6E1378B49F11A7151427DBB78DED56F5018BA9F1CA71CC1B9FBF665
model artifact        C37F83AEFC7D1CAE5538DEDC05724BB47E48C3D821E097EB6205554B11785F1A
```

The file is retained unedited because rewriting a pre-registration artifact to
agree with a later result is exactly the behaviour this benchmark argues against.

See [../EVIDENCE_CHRONOLOGY.md](../EVIDENCE_CHRONOLOGY.md) and
[../STALE_PREGENERATION_MARKERS.md](../STALE_PREGENERATION_MARKERS.md).
