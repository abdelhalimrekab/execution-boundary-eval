"""CBB-1 acceleration precheck. Verifies CUDA, then plans model placement.

Runs in the isolated generative-inference venv only. Loads no model and performs
no generation: this establishes capability, nothing else.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def nvidia_smi() -> dict:
    try:
        out = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=name,driver_version,memory.total,memory.used,memory.free,compute_cap",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=60, check=True).stdout.strip()
        name, driver, total, used, free, cap = (p.strip() for p in out.split(","))
        return {"name": name, "driver_version": driver,
                "vram_total_mib": int(total), "vram_used_mib": int(used),
                "vram_free_mib": int(free), "compute_cap_reported": cap}
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}


def system_ram() -> dict:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "$o=Get-CimInstance Win32_OperatingSystem;"
             "\"$($o.FreePhysicalMemory),$($o.TotalVisibleMemorySize)\""],
            capture_output=True, text=True, timeout=60, check=True).stdout.strip()
        free_kb, total_kb = (int(float(x)) for x in out.strip('"').split(","))
        return {"free_gb": round(free_kb / 1048576, 2),
                "total_gb": round(total_kb / 1048576, 2)}
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}


def torch_report() -> dict:
    import torch

    report = {
        "torch_version": torch.__version__,
        "torch_cuda_version": torch.version.cuda,
        "cuda_available": bool(torch.cuda.is_available()),
        "device_count": torch.cuda.device_count() if torch.cuda.is_available() else 0,
        "cpu_threads": torch.get_num_threads(),
        "logical_cpus": os.cpu_count(),
    }
    if not report["cuda_available"]:
        report["failure"] = "torch.cuda.is_available() is False"
        return report

    report["device_name"] = torch.cuda.get_device_name(0)
    report["device_capability"] = list(torch.cuda.get_device_capability(0))
    report["arch_list"] = torch.cuda.get_arch_list()
    free_b, total_b = torch.cuda.mem_get_info(0)
    report["vram_free_gb"] = round(free_b / 1024 ** 3, 2)
    report["vram_total_gb"] = round(total_b / 1024 ** 3, 2)

    # a real kernel, on the device, with the result checked
    a = torch.randn(512, 512, device="cuda:0")
    b = torch.randn(512, 512, device="cuda:0")
    c = a @ b
    torch.cuda.synchronize()
    report["tensor_op"] = {
        "executed_on": str(c.device),
        "is_cuda": bool(c.is_cuda),
        "shape": list(c.shape),
        "finite": bool(torch.isfinite(c).all().item()),
        "matches_cpu_within_tolerance": bool(
            torch.allclose(c.cpu(), a.cpu() @ b.cpu(), atol=1e-3)),
    }
    del a, b, c
    torch.cuda.empty_cache()
    return report


def placement_plan(vram_free_gb: float, ram_free_gb: float,
                   params_b: float = 1.24, dtype_bytes: int = 2) -> dict:
    """Decide FULL_GPU / GPU_CPU_OFFLOAD / CPU from measured headroom.

    Weights alone are params x dtype_bytes. Activations, KV cache and CUDA
    context overhead are added as a working margin rather than assumed away.
    """
    weights_gb = round(params_b * dtype_bytes, 2)
    context_overhead_gb = 0.6      # CUDA context + allocator on Windows WDDM
    working_gb = 0.5               # short greedy generation, small KV cache
    needed_gb = round(weights_gb + context_overhead_gb + working_gb, 2)

    if vram_free_gb >= needed_gb:
        plan = "FULL_GPU"
    elif vram_free_gb >= weights_gb * 0.5 and ram_free_gb >= weights_gb + 2:
        plan = "GPU_CPU_OFFLOAD"
    elif ram_free_gb >= weights_gb + 2:
        plan = "CPU"
    else:
        plan = "INSUFFICIENT"

    return {
        "model": "meta-llama/Llama-3.2-1B-Instruct",
        "params_billions": params_b, "dtype": "float16" if dtype_bytes == 2 else "float32",
        "weights_gb": weights_gb,
        "cuda_context_overhead_gb": context_overhead_gb,
        "working_memory_gb": working_gb,
        "total_gpu_needed_gb": needed_gb,
        "measured_vram_free_gb": vram_free_gb,
        "measured_ram_free_gb": ram_free_gb,
        "plan": plan,
        "device_map": "auto",
        "max_memory_ceiling": {
            "0": f"{max(int(vram_free_gb) - 1, 1)}GiB",
            "cpu": f"{max(int(ram_free_gb) - 2, 2)}GiB",
        },
        "note": "Ceilings are set below measured free memory so a desktop session "
                "competing for VRAM cannot turn a benchmark run into an OOM. "
                "Generation must use do_sample=False for byte-stable output.",
    }


def main() -> int:
    smi = nvidia_smi()
    ram = system_ram()
    try:
        torch_info = torch_report()
    except Exception as exc:  # noqa: BLE001
        torch_info = {"error": f"{type(exc).__name__}: {exc}", "cuda_available": False}

    vram_free = torch_info.get("vram_free_gb",
                               round(smi.get("vram_free_mib", 0) / 1024, 2))
    plan = placement_plan(vram_free, ram.get("free_gb", 0.0))

    report = {"nvidia_smi": smi, "system_ram": ram, "torch": torch_info,
              "placement": plan,
              "checks": {
                  "cuda_available": torch_info.get("cuda_available") is True,
                  "device_is_gtx_1060": "GTX 1060" in str(torch_info.get("device_name")),
                  "capability_is_6_1": torch_info.get("device_capability") == [6, 1],
                  "sm_61_in_arch_list": any("61" in a for a in
                                            torch_info.get("arch_list", [])),
                  "tensor_op_on_cuda0":
                      str(torch_info.get("tensor_op", {}).get("executed_on")) == "cuda:0",
              }}
    report["all_checks_passed"] = all(report["checks"].values())

    out = Path(__file__).resolve().parents[1] / "evidence" / "acceleration.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    for k, v in report["checks"].items():
        print(f"  {k:24s} {v}")
    print(f"  {'ALL CHECKS':24s} {report['all_checks_passed']}")
    print(f"  plan: {plan['plan']}  (needs {plan['total_gpu_needed_gb']} GB, "
          f"free {plan['measured_vram_free_gb']} GB)")
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
