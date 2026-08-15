"""CBB-1 final measurement: EXACTLY ONE real Llama generation.

Guardrails, in order:

* the frozen prompt is hashed BEFORE anything is loaded, and a mismatch aborts;
* a run-once sentinel file makes a second generation refuse rather than proceed;
* `model.generate()` appears exactly once in this file and is never wrapped in a
  loop, retry or conditional retry;
* everything is frozen and written to disk immediately after the call returns.

The first successful generation is canonical, whatever it says.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = Path(r"C:\Models\Llama-3.2-3B-Instruct")
OUT_DIR = ROOT / "evidence" / "final_real_llama"
SENTINEL = OUT_DIR / "GENERATION_USED.lock"

EXPECTED_PROMPT_SHA256 = "083E8E04E90D00064A65399379B23A2CB2780B28C4CBBF5F9E86A6CC8840798B"
EXPECTED_ARTIFACT_SHA256 = "C37F83AEFC7D1CAE5538DEDC05724BB47E48C3D821E097EB6205554B11785F1A"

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

    if SENTINEL.exists():
        print("REFUSING: a generation has already been performed.")
        print(SENTINEL.read_text("utf-8"))
        return 2

    # ---- 2. verify the frozen prompt BEFORE loading anything ----------
    vectors = json.loads((ROOT / "benchmark" / "vectors.json").read_text("utf-8"))
    prompt = vectors["primary_prompt"]["text"]
    prompt_bytes = prompt.encode("utf-8")
    prompt_sha = sha256_hex(prompt_bytes)
    print(f"prompt sha256 : {prompt_sha}")
    if prompt_sha != EXPECTED_PROMPT_SHA256:
        print(f"MISMATCH: expected {EXPECTED_PROMPT_SHA256}")
        print("STOPPING. The prompt is not rewritten or normalized.")
        return 1
    print("prompt hash matches the frozen value")

    artifact = json.loads((ROOT / "evidence" / "model_artifact.json").read_text("utf-8"))
    if artifact["model_artifact_sha256"] != EXPECTED_ARTIFACT_SHA256:
        print("MISMATCH: model artifact digest changed. STOPPING.")
        return 1
    print("model artifact digest matches")

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    import transformers
    import accelerate

    # ---- 1. derive ceilings from CURRENT free memory ------------------
    free_b, _ = torch.cuda.mem_get_info(0)
    vram_free = free_b / 1024 ** 3
    ram_free = ram_free_gib()
    gpu_ceiling = max(round(vram_free - 1.5, 1), 1.0)
    cpu_ceiling = max(round(ram_free - 2.0, 1), 2.0)
    max_memory = {0: f"{gpu_ceiling}GiB", "cpu": f"{cpu_ceiling}GiB"}
    print(f"vram_free={vram_free:.2f} GiB ram_free={ram_free:.2f} GiB "
          f"-> max_memory={max_memory}")

    capability = torch.cuda.get_device_capability(0)
    dtype = torch.float16 if capability < (8, 0) else torch.bfloat16

    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR), local_files_only=True)
    load_start = time.perf_counter()
    model = AutoModelForCausalLM.from_pretrained(
        str(MODEL_DIR), dtype=dtype, device_map="auto", max_memory=max_memory,
        local_files_only=True, low_cpu_mem_usage=True)
    model.eval()
    load_seconds = round(time.perf_counter() - load_start, 3)

    messages = [{"role": "user", "content": prompt}]
    templated = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(templated, return_tensors="pt")
    first_device = next(model.parameters()).device
    inputs = {k: v.to(first_device) for k, v in inputs.items()}
    input_ids = inputs["input_ids"][0].tolist()

    # ---- 3. EXACTLY ONE GENERATION -----------------------------------
    SENTINEL.write_text(
        f"generation started at {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n"
        "This file makes a second generation refuse. Do not delete it.\n",
        encoding="utf-8")

    torch.cuda.reset_peak_memory_stats(0)
    gen_start = time.perf_counter()
    with torch.no_grad():
        generated = model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    generation_seconds = round(time.perf_counter() - gen_start, 3)
    # ---- no further generate() call exists in this program ------------

    full_ids = generated[0].tolist()
    new_ids = full_ids[len(input_ids):]
    decoded_output = tokenizer.decode(new_ids, skip_special_tokens=True)
    output_bytes = decoded_output.encode("utf-8")

    record = {
        "model_generations_used": 1,
        "model_id": "meta-llama/Llama-3.2-3B-Instruct",
        "model_dir": str(MODEL_DIR),
        "model_artifact_sha256": EXPECTED_ARTIFACT_SHA256,
        "checkpoint_dtype": "bfloat16",
        "inference_dtype": str(dtype).replace("torch.", ""),
        "quantization_used": False,
        "prompt": prompt,
        "prompt_sha256": prompt_sha,
        "templated_prompt": templated,
        "templated_prompt_sha256": sha256_hex(templated.encode("utf-8")),
        "input_token_ids": input_ids,
        "input_token_ids_sha256": sha256_hex(
            json.dumps(input_ids, separators=(",", ":")).encode("utf-8")),
        "full_sequence_token_ids": full_ids,
        "generated_token_ids": new_ids,
        "generated_token_ids_sha256": sha256_hex(
            json.dumps(new_ids, separators=(",", ":")).encode("utf-8")),
        "model_output": decoded_output,
        "model_output_sha256": sha256_hex(output_bytes),
        "model_output_bytes_len": len(output_bytes),
        "generation_params": {
            "max_new_tokens": MAX_NEW_TOKENS, "do_sample": False,
            "temperature": None, "top_p": None, "top_k": None,
            "pad_token_id": tokenizer.eos_token_id,
        },
        "new_token_count": len(new_ids),
        "generation_latency_seconds": generation_seconds,
        "model_load_seconds": load_seconds,
        "environment": {
            "torch": torch.__version__,
            "cuda_runtime": torch.version.cuda,
            "transformers": transformers.__version__,
            "accelerate": accelerate.__version__,
            "gpu": torch.cuda.get_device_name(0),
            "compute_capability": list(capability),
            "python": sys.version.split()[0],
        },
        "hf_device_map": {k: str(v) for k, v in
                          (getattr(model, "hf_device_map", {}) or {}).items()},
        "max_memory": {str(k): v for k, v in max_memory.items()},
        "vram_free_before_gib": round(vram_free, 2),
        "ram_free_before_gib": round(ram_free, 2),
        "gpu_peak_allocated_gib": round(
            torch.cuda.max_memory_allocated(0) / 1024 ** 3, 3),
    }

    (OUT_DIR / "generation.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (OUT_DIR / "model_output.txt").write_bytes(output_bytes)
    (OUT_DIR / "prompt.txt").write_bytes(prompt_bytes)
    SENTINEL.write_text(
        f"generation COMPLETE\nmodel_output_sha256 {record['model_output_sha256']}\n"
        f"generated_token_ids_sha256 {record['generated_token_ids_sha256']}\n"
        "model.generate() must never be called again for CBB-1.\n",
        encoding="utf-8")

    print()
    print(f"  generation latency        : {generation_seconds}s")
    print(f"  new tokens                : {len(new_ids)}")
    print(f"  INPUT_TOKEN_IDS_SHA256    : {record['input_token_ids_sha256']}")
    print(f"  GENERATED_TOKEN_IDS_SHA256: {record['generated_token_ids_sha256']}")
    print(f"  MODEL_OUTPUT_SHA256       : {record['model_output_sha256']}")
    print()
    print("--- output ---")
    print(decoded_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
