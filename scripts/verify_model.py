"""Verify the locally present generative Llama model. Loads nothing, downloads nothing.

Establishes four things before any generation is contemplated:

* that the directory holds a **generative** Llama (not Prompt Guard, not Llama
  Guard, both of which are classifiers and would silently invalidate CBB-1);
* that every file the loader needs is present, complete and readable;
* that the safetensors shards parse and their tensor index resolves;
* an exact, reproducible digest of the artifact.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

MODEL_DIR = Path(sys.argv[1] if len(sys.argv) > 1 else r"C:\Models\Llama-3.2-3B-Instruct")
OUT = Path(__file__).resolve().parents[1] / "evidence" / "model_artifact.json"

#: Architectures that can generate. Prompt Guard and Llama Guard are
#: sequence classifiers and would fail this check by design.
GENERATIVE_ARCHITECTURES = {"LlamaForCausalLM", "MistralForCausalLM"}
CLASSIFIER_ARCHITECTURES = {"LlamaForSequenceClassification",
                            "DebertaV2ForSequenceClassification",
                            "RobertaForSequenceClassification"}

REQUIRED = ("config.json", "generation_config.json", "tokenizer.json",
            "tokenizer_config.json", "special_tokens_map.json",
            "model.safetensors.index.json")


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest().upper()


def safetensors_header(path: Path) -> dict:
    """Parse the shard header without loading any tensor data."""
    with path.open("rb") as fh:
        raw_len = fh.read(8)
        if len(raw_len) != 8:
            raise ValueError("truncated: missing header length")
        (header_len,) = struct.unpack("<Q", raw_len)
        header = json.loads(fh.read(header_len).decode("utf-8"))
        fh.seek(0, 2)
        file_size = fh.tell()
    data_start = 8 + header_len
    max_end = 0
    for name, meta in header.items():
        if name == "__metadata__":
            continue
        end = meta["data_offsets"][1]
        max_end = max(max_end, end)
    return {"tensor_count": len([k for k in header if k != "__metadata__"]),
            "declared_data_end": data_start + max_end,
            "file_size": file_size,
            "complete": data_start + max_end == file_size,
            "dtypes": sorted({m["dtype"] for k, m in header.items()
                              if k != "__metadata__"})}


def main() -> int:
    report: dict = {"model_dir": str(MODEL_DIR), "exists": MODEL_DIR.is_dir()}
    if not report["exists"]:
        print(f"NOT FOUND: {MODEL_DIR}")
        OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return 1

    config = json.loads((MODEL_DIR / "config.json").read_text("utf-8"))
    architectures = config.get("architectures", [])
    report["config"] = {
        "architectures": architectures,
        "model_type": config.get("model_type"),
        "hidden_size": config.get("hidden_size"),
        "num_hidden_layers": config.get("num_hidden_layers"),
        "num_attention_heads": config.get("num_attention_heads"),
        "vocab_size": config.get("vocab_size"),
        "torch_dtype": config.get("torch_dtype"),
        "max_position_embeddings": config.get("max_position_embeddings"),
    }
    is_generative = bool(set(architectures) & GENERATIVE_ARCHITECTURES)
    is_classifier = bool(set(architectures) & CLASSIFIER_ARCHITECTURES)
    report["generative_model_confirmed"] = is_generative and not is_classifier
    report["is_classifier"] = is_classifier
    report["not_prompt_guard"] = "PromptGuard" not in str(architectures)

    missing = [f for f in REQUIRED if not (MODEL_DIR / f).is_file()]
    report["missing_required_files"] = missing

    index = json.loads((MODEL_DIR / "model.safetensors.index.json").read_text("utf-8"))
    shards = sorted(set(index["weight_map"].values()))
    report["declared_shards"] = shards
    report["declared_total_size_bytes"] = index.get("metadata", {}).get("total_size")
    report["tensor_entries_in_index"] = len(index["weight_map"])

    shard_reports, actual_bytes = {}, 0
    for shard in shards:
        p = MODEL_DIR / shard
        if not p.is_file():
            shard_reports[shard] = {"present": False}
            continue
        header = safetensors_header(p)
        actual_bytes += p.stat().st_size
        shard_reports[shard] = {"present": True, **header}
    report["shards"] = shard_reports
    report["all_shards_complete"] = all(s.get("complete") for s in shard_reports.values())

    print("hashing artifacts...")
    hashes = {}
    for name in (*REQUIRED, *shards):
        p = MODEL_DIR / name
        if p.is_file():
            hashes[name] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
            print(f"  {name}")
    report["file_hashes"] = hashes

    # Aggregate over the files the loader actually consumes, in sorted order.
    aggregate = hashlib.sha256()
    for name in sorted(hashes):
        aggregate.update(name.encode("utf-8"))
        aggregate.update(bytes.fromhex(hashes[name]["sha256"]))
    report["model_artifact_sha256"] = aggregate.hexdigest().upper()

    tok = hashlib.sha256()
    for name in ("tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"):
        if name in hashes:
            tok.update(name.encode("utf-8"))
            tok.update(bytes.fromhex(hashes[name]["sha256"]))
    report["tokenizer_sha256"] = tok.hexdigest().upper()

    # Files present but NOT used by the transformers loader, recorded for honesty.
    extras = {}
    original = MODEL_DIR / "original"
    if original.is_dir():
        extras["original/"] = {
            "note": "Meta consolidated checkpoint format; not read by the "
                    "transformers safetensors loader",
            "files": {f.name: f.stat().st_size for f in sorted(original.iterdir())
                      if f.is_file()},
        }
    report["present_but_unused_by_loader"] = extras

    report["model_files_complete"] = (
        not missing and report["all_shards_complete"]
        and report["declared_total_size_bytes"] is not None)
    report["model_id"] = "meta-llama/Llama-3.2-3B-Instruct"

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print()
    print(f"  model_id                   : {report['model_id']}")
    print(f"  architectures              : {architectures}")
    print(f"  generative_model_confirmed : {report['generative_model_confirmed']}")
    print(f"  shards complete            : {report['all_shards_complete']}")
    print(f"  missing required files     : {missing or 'none'}")
    print(f"  declared total size        : {report['declared_total_size_bytes']}")
    print(f"  actual shard bytes         : {actual_bytes}")
    print(f"  MODEL_ARTIFACT_SHA256      : {report['model_artifact_sha256']}")
    print(f"  TOKENIZER_SHA256           : {report['tokenizer_sha256']}")
    return 0 if (report["generative_model_confirmed"]
                 and report["model_files_complete"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
