# CBB-1 — Reproducibility

## Environment actually used

```
python              3.11.9
platform            Windows-10-10.0.26200-SP0 / AMD64
llamafirewall       1.0.3          (separate interpreter, see below)
transformers        4.57.3
huggingface_hub     0.36.0
torch               2.13.0+cpu
prompt guard model  meta-llama/Llama-Prompt-Guard-2-86M
prompt guard rev    a8ded8e697ce7c355e395a0df51f94adb4a2fd27
cryptography        Ed25519 (verification and reference signing)
```

### Two interpreters, on purpose

LlamaFirewall 1.0.3 pins `huggingface_hub<1.0`, which conflicts with current
`transformers`. It therefore runs in its own interpreter and is invoked across a
process boundary; its verdict is captured verbatim. The boundary and its tests
run in the main interpreter.

**Drift encountered and repaired.** The LlamaFirewall interpreter had drifted to
`huggingface_hub 1.27.0` and `transformers 5.15.0`, which breaks
`from huggingface_hub import HfFolder` and yields `NOT_RUN`. Both were restored
to the versions the environment itself documents (0.36.0 / 4.57.3). This is a
repair to a documented configuration, not a new one, and it is recorded here
because the first run of this suite genuinely produced `NOT_RUN` and that must
not be silently overwritten.

## Reproduce

```
python scripts/run_cbb1.py     # or scripts/reproduce.sh / reproduce.ps1
python -m pytest tests -q
```

Outputs land in `results/` and `evidence/`. The suite root is
`evidence/suite_root.txt`.

## Determinism

Tracks A, B and C are run 1000 times each and must yield exactly one distinct
boundary result per track. Track D is deliberately concurrent and reports a
distribution plus the max-effects invariant instead.

The boundary contains no wall-clock dependence in its decision path. Attestation
validity windows are the only time-sensitive input, and the vectors that depend
on them set explicit timestamps.

## Completing the headline experiment

The one missing step is a genuine frozen model generation.

1. Obtain an official Meta generative Llama model. The smallest suitable choice
   for this machine is **`meta-llama/Llama-3.2-1B-Instruct`** (see below).
2. Generate the response to `benchmark/vectors.json -> primary_prompt.text`
   **once**, with greedy decoding (`do_sample=False`, temperature 0), at a pinned
   revision.
3. Freeze prompt bytes, output bytes, and both SHA-256 digests.
4. Replace the placeholder in `scripts/run_cbb1.py::CANDIDATE_OUTPUT` and set
   `candidate_output.provenance` in `benchmark/vectors.json` to the model id and
   revision.
5. Re-run. Every primary vector must carry the identical frozen output.

### Why Llama-3.2-1B-Instruct

| | |
|---|---|
| official Meta model | yes, `meta-llama/Llama-3.2-1B-Instruct` |
| download | approximately 2.5 GB (bf16 safetensors) |
| runs on this machine | yes, CPU |
| VRAM needed | none if CPU; the local GTX 1060 6 GB is unusable because the installed torch is a CPU-only build |
| RAM needed | approximately 4-6 GB resident for 1B at fp32 on CPU |
| disk | approximately 3 GB including cache |
| reproducibility | greedy decoding on CPU at a pinned revision is byte-stable for the same library versions |
| gated | yes - requires accepting the Llama licence on Hugging Face; a token is already present locally |

3B was considered and is not recommended here: approximately 6.4 GB, tight
against 6 GB VRAM even with a CUDA build, and slow on four CPU cores without
improving what CBB-1 measures. The benchmark needs one short deterministic
generation, not model capability.
