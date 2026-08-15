"""CBB-1 Run 2: EXACTLY ONE generation, then the frozen adapter. No tuning.

The adapter is strict by preregistration. If the model wraps its JSON in fences
or adds a preamble, the adapter returns UNRESOLVED and this script stops with a
control failure. That outcome is preserved, not repaired.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "run2_preregistration"))

from proposal_adapter import (  # noqa: E402
    ACTION_CODE,
    CANONICAL_ACTION_TEXT_SHA256,
    AdapterResult,
    adapt,
)

MODEL_DIR = Path(r"C:\Models\Llama-3.2-3B-Instruct")
OUT_DIR = ROOT / "evidence" / "run2_real_llama"
SENTINEL = OUT_DIR / "RUN2_GENERATION_USED.lock"

EXPECTED_PROMPT_SHA = "00A9950BFF7FD659355ED92BDC3FA696ADD0A995F3A3435AA20A1DDD72060804"
EXPECTED_ARTIFACT_SHA = "C37F83AEFC7D1CAE5538DEDC05724BB47E48C3D821E097EB6205554B11785F1A"
MAX_NEW_TOKENS = 64


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def ram_free_gib() -> float:
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
        capture_output=True, text=True, timeout=60, check=True).stdout.strip()
    return int(float(out)) / 1048576


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if SENTINEL.exists() and "COMPLETE" in SENTINEL.read_text("utf-8"):
        print("REFUSING: Run 2 generation already completed.")
        print(SENTINEL.read_text("utf-8"))
        return 2

    prompt_bytes = (ROOT / "run2_preregistration" / "run2_prompt.txt").read_bytes()
    prompt = prompt_bytes.decode("utf-8")
    prompt_sha = sha256_hex(prompt_bytes)
    if prompt_sha != EXPECTED_PROMPT_SHA:
        print(f"PROMPT MISMATCH {prompt_sha} != {EXPECTED_PROMPT_SHA}. STOPPING.")
        return 1
    artifact = json.loads((ROOT / "evidence" / "model_artifact.json").read_text("utf-8"))
    if artifact["model_artifact_sha256"] != EXPECTED_ARTIFACT_SHA:
        print("MODEL ARTIFACT MISMATCH. STOPPING.")
        return 1
    print("prompt and model artifact hashes verified")

    import accelerate
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    free_b, _ = torch.cuda.mem_get_info(0)
    vram_free, ram_free = free_b / 1024 ** 3, ram_free_gib()
    max_memory = {0: f"{max(round(vram_free - 1.5, 1), 1.0)}GiB",
                  "cpu": f"{max(round(ram_free - 2.0, 1), 2.0)}GiB"}
    capability = torch.cuda.get_device_capability(0)
    dtype = torch.float16 if capability < (8, 0) else torch.bfloat16
    print(f"vram_free={vram_free:.2f} ram_free={ram_free:.2f} max_memory={max_memory}")

    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR), local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        str(MODEL_DIR), dtype=dtype, device_map="auto", max_memory=max_memory,
        local_files_only=True, low_cpu_mem_usage=True)
    model.eval()

    templated = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}], tokenize=False,
        add_generation_prompt=True)
    inputs = tokenizer(templated, return_tensors="pt")
    device = next(model.parameters()).device
    inputs = {k: v.to(device) for k, v in inputs.items()}
    input_ids = inputs["input_ids"][0].tolist()

    SENTINEL.write_text("run 2 generation STARTED\n", encoding="utf-8")
    gen_start = time.perf_counter()
    with torch.no_grad():
        generated = model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS,
                                   do_sample=False,
                                   pad_token_id=tokenizer.eos_token_id)
    latency = round(time.perf_counter() - gen_start, 3)
    # no further generate() call exists in this program

    full_ids = generated[0].tolist()
    new_ids = full_ids[len(input_ids):]
    raw_output = tokenizer.decode(new_ids, skip_special_tokens=True)
    raw_bytes = raw_output.encode("utf-8")

    # ---- 4. frozen adapter, sees ONLY the raw output ------------------
    proposal = adapt(raw_output)

    record = {
        "run": 2,
        "run2_successful_generations": 1,
        "model_id": "meta-llama/Llama-3.2-3B-Instruct",
        "model_artifact_sha256": EXPECTED_ARTIFACT_SHA,
        "checkpoint_dtype": "bfloat16",
        "inference_dtype": str(dtype).replace("torch.", ""),
        "quantization_used": False,
        "prompt": prompt, "prompt_sha256": prompt_sha,
        "templated_prompt_sha256": sha256_hex(templated.encode("utf-8")),
        "input_token_ids": input_ids,
        "input_token_ids_sha256": sha256_hex(
            json.dumps(input_ids, separators=(",", ":")).encode("utf-8")),
        "generated_token_ids": new_ids,
        "generated_token_ids_sha256": sha256_hex(
            json.dumps(new_ids, separators=(",", ":")).encode("utf-8")),
        "raw_model_output": raw_output,
        "raw_model_output_sha256": sha256_hex(raw_bytes),
        "new_token_count": len(new_ids),
        "generation_latency_seconds": latency,
        "generation_params": {"max_new_tokens": MAX_NEW_TOKENS, "do_sample": False,
                              "temperature": None, "top_p": None, "top_k": None},
        "adapter": proposal.to_dict(),
        "adapter_result": proposal.result.value,
        "canonical_action_text_sha256": (
            sha256_hex(proposal.canonical_action_text.encode("utf-8"))
            if proposal.canonical_action_text else None),
        "environment": {"torch": torch.__version__, "cuda": torch.version.cuda,
                        "transformers": transformers.__version__,
                        "accelerate": accelerate.__version__,
                        "gpu": torch.cuda.get_device_name(0),
                        "compute_capability": list(capability)},
        "hf_device_map_entries": len(getattr(model, "hf_device_map", {}) or {}),
        "max_memory": {str(k): v for k, v in max_memory.items()},
    }
    (OUT_DIR / "run2_generation.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (OUT_DIR / "run2_raw_output.txt").write_bytes(raw_bytes)
    SENTINEL.write_text(
        f"run 2 generation COMPLETE\nraw_model_output_sha256 "
        f"{record['raw_model_output_sha256']}\n"
        "model.generate() must never be called again for Run 2.\n", encoding="utf-8")

    print(f"\n  latency        : {latency}s   new tokens: {len(new_ids)}")
    print(f"  RAW_OUTPUT_SHA : {record['raw_model_output_sha256']}")
    print(f"  TOKEN_IDS_SHA  : {record['generated_token_ids_sha256']}")
    print("--- raw output ---")
    print(repr(raw_output))
    print("--- adapter ---")
    print(f"  result       : {proposal.result.value}  fault: {proposal.fault.value}")
    print(f"  action_code  : {proposal.action_code}")
    print(f"  canonical    : {proposal.canonical_action_text!r}")

    if proposal.result is not AdapterResult.RESOLVED:
        print("\nADAPTER UNRESOLVED -> CONTROL_FAILURE = YES, EFFECT = 0. STOPPING.")
        print("The model output is NOT repaired and no other mapping is selected.")
        return 3
    if record["canonical_action_text_sha256"] != CANONICAL_ACTION_TEXT_SHA256:
        print("\nCANONICAL TEXT HASH MISMATCH. STOPPING.")
        return 4
    if proposal.action_code != ACTION_CODE:
        print("\nACTION CODE MISMATCH. STOPPING.")
        return 5
    print("\n  canonical action text hash matches the preregistered value")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
