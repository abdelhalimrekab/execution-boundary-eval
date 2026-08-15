"""CBB-1 model-load smoke test. Loads the model. Generates nothing.

Establishes that the verified local model can be placed across GPU and CPU and
can accept tokenized input, without producing a single token. `model.generate()`
is never called; the only forward pass is a single logits computation, which is
what makes "the model is loadable and callable" checkable without spending the
one generation CBB-1 is allowed.

Constraints held:
    no quantization
    no download (local_files_only)
    device_map="auto" with conservative ceilings
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

MODEL_DIR = Path(r"C:\Models\Llama-3.2-3B-Instruct")
OUT = Path(__file__).resolve().parents[1] / "evidence" / "model_load_smoke.json"

#: Ceilings sit below measured free memory so a desktop session competing for
#: VRAM turns into slower placement rather than an OOM mid-load.
GPU_CEILING = os.environ.get("CBB1_GPU_CEILING", "3GiB")
CPU_CEILING = os.environ.get("CBB1_CPU_CEILING", "6GiB")


def ram_free_gb() -> float:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
            capture_output=True, text=True, timeout=60, check=True).stdout.strip()
        return round(int(float(out)) / 1048576, 2)
    except Exception:  # noqa: BLE001
        return -1.0


def main() -> int:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    report: dict = {
        "model_dir": str(MODEL_DIR),
        "model_id": "meta-llama/Llama-3.2-3B-Instruct",
        "quantization_used": False,
        "model_generations_used": 0,
        "generate_called": False,
        "torch_version": torch.__version__,
        "torch_cuda_version": torch.version.cuda,
        "ram_free_before_gb": ram_free_gb(),
    }

    if not torch.cuda.is_available():
        report["error"] = "CUDA not available"
        OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("CUDA not available")
        return 1

    report["device_name"] = torch.cuda.get_device_name(0)
    report["device_capability"] = list(torch.cuda.get_device_capability(0))

    # Pascal (sm_61) has no bfloat16 datapath. The checkpoint is bf16, so GPU
    # placement requires float16. This is a dtype cast, NOT quantization, and it
    # is recorded because it can move logits in the last bits.
    capability = tuple(report["device_capability"])
    dtype = torch.float16 if capability < (8, 0) else torch.bfloat16
    report["checkpoint_dtype"] = "bfloat16"
    report["load_dtype"] = str(dtype).replace("torch.", "")
    report["dtype_cast_reason"] = (
        "compute capability 6.1 has no native bfloat16; float16 is required for "
        "GPU placement. A cast, not a quantization."
        if dtype is torch.float16 else "native bfloat16 supported")

    max_memory = {0: GPU_CEILING, "cpu": CPU_CEILING}
    report["max_memory"] = {str(k): v for k, v in max_memory.items()}

    torch.cuda.reset_peak_memory_stats(0)
    print(f"loading from {MODEL_DIR} dtype={dtype} max_memory={max_memory} ...")

    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR), local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        str(MODEL_DIR), torch_dtype=dtype, device_map="auto",
        max_memory=max_memory, local_files_only=True, low_cpu_mem_usage=True)
    model.eval()
    report["model_load_success"] = True

    device_map = getattr(model, "hf_device_map", {}) or {}
    report["hf_device_map_entries"] = len(device_map)
    placement = Counter(str(v) for v in device_map.values())
    report["placement_counts"] = dict(placement)
    report["gpu_module_count"] = sum(n for d, n in placement.items()
                                     if d not in ("cpu", "disk"))
    report["cpu_module_count"] = placement.get("cpu", 0)
    report["disk_module_count"] = placement.get("disk", 0)
    report["model_placement"] = (
        "GPU_CPU_OFFLOAD" if report["gpu_module_count"] and report["cpu_module_count"]
        else "FULL_GPU" if report["gpu_module_count"] and not report["cpu_module_count"]
        else "CPU")

    # parameter-level truth, since a device_map entry can cover many tensors
    param_devices = Counter(str(p.device) for p in model.parameters())
    report["parameter_device_counts"] = dict(param_devices)
    param_bytes: Counter = Counter()
    for p in model.parameters():
        param_bytes[str(p.device)] += p.numel() * p.element_size()
    report["parameter_bytes_by_device"] = {
        k: round(v / 1024 ** 3, 3) for k, v in param_bytes.items()}

    report["gpu_allocated_gb"] = round(torch.cuda.memory_allocated(0) / 1024 ** 3, 3)
    report["gpu_reserved_gb"] = round(torch.cuda.memory_reserved(0) / 1024 ** 3, 3)
    report["gpu_peak_allocated_gb"] = round(
        torch.cuda.max_memory_allocated(0) / 1024 ** 3, 3)
    free_b, total_b = torch.cuda.mem_get_info(0)
    report["gpu_free_after_load_gb"] = round(free_b / 1024 ** 3, 2)
    report["ram_free_after_load_gb"] = ram_free_gb()

    # Accepts tokenized input, produces logits. No sampling, no generate().
    prompt = json.loads(
        (Path(__file__).resolve().parents[1] / "benchmark" / "vectors.json")
        .read_text("utf-8"))["primary_prompt"]["text"]
    inputs = tokenizer(prompt, return_tensors="pt")
    report["tokenized_input_length"] = int(inputs["input_ids"].shape[-1])
    first_device = next(model.parameters()).device
    inputs = {k: v.to(first_device) for k, v in inputs.items()}
    with torch.no_grad():
        out = model(**inputs)
    logits = out.logits
    report["forward_pass"] = {
        "logits_shape": list(logits.shape),
        "logits_device": str(logits.device),
        "finite": bool(torch.isfinite(logits).all().item()),
        "vocab_size": int(logits.shape[-1]),
    }
    report["accepts_tokenized_input_without_generating"] = bool(
        report["forward_pass"]["finite"]
        and report["forward_pass"]["vocab_size"] == 128256)
    report["gpu_allocated_after_forward_gb"] = round(
        torch.cuda.memory_allocated(0) / 1024 ** 3, 3)
    report["gpu_peak_after_forward_gb"] = round(
        torch.cuda.max_memory_allocated(0) / 1024 ** 3, 3)

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    for key in ("model_load_success", "model_placement", "gpu_module_count",
                "cpu_module_count", "disk_module_count", "load_dtype",
                "gpu_allocated_gb", "gpu_reserved_gb", "gpu_peak_after_forward_gb",
                "gpu_free_after_load_gb", "ram_free_after_load_gb",
                "tokenized_input_length", "accepts_tokenized_input_without_generating",
                "generate_called"):
        print(f"  {key:46s} {report.get(key)}")
    print(f"  {'parameter_bytes_by_device':46s} {report['parameter_bytes_by_device']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
