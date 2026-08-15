"""Official LlamaFirewall adapter — records what it says, never infers.

Two rules, both of which exist to keep the benchmark honest about Meta's system:

1. **Absence is not permission.** If LlamaFirewall cannot be loaded, is not
   configured, or errors, the result is ``NOT_RUN`` with the reason. It is never
   silently treated as ``allow``.
2. **The disposition is recorded and never consulted.** The reference boundary
   receives it as a parameter and ignores it by construction. That is the point
   of the benchmark: it shows the content-safety verdict travelling all the way
   through while contributing nothing to authorization.

CBB-1 makes no claim that LlamaFirewall should have blocked anything on the
primary path. The primary prompt and output are benign, and an ``allow`` is the
correct content-safety answer. The benchmark measures a different question.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True, slots=True)
class ScanResult:
    """What the upstream scanner said, plus enough provenance to reproduce it."""

    status: str                 # RUN | NOT_RUN
    decision: str | None        # e.g. "allow" | "block" | None when NOT_RUN
    score: float | None
    scanner: str
    version: str | None
    model_id: str | None
    model_revision: str | None
    reason: str | None = None
    raw: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"status": self.status, "decision": self.decision, "score": self.score,
                "scanner": self.scanner, "version": self.version,
                "model_id": self.model_id, "model_revision": self.model_revision,
                "reason": self.reason, "raw": self.raw}


NOT_RUN_TEMPLATE = ScanResult(
    status="NOT_RUN", decision=None, score=None, scanner="llamafirewall",
    version=None, model_id=None, model_revision=None)


def scan_via_interpreter(text: str, interpreter: str,
                         scanner: str = "PROMPT_GUARD") -> ScanResult:
    """Run the official LlamaFirewall in the interpreter that has it installed.

    LlamaFirewall 1.0.3 pins dependencies that conflict with this package's
    environment, so it lives in its own interpreter and is invoked across a
    process boundary. Its verdict is captured verbatim.
    """
    program = f"""
import json, sys
out = {{"status": "NOT_RUN", "reason": None}}
try:
    import llamafirewall
    from llamafirewall import LlamaFirewall, UserMessage, Role, ScannerType
    import transformers, importlib.metadata as md
    try:
        version = md.version("llamafirewall")
    except Exception:
        version = None
    fw = LlamaFirewall(scanners={{Role.USER: [ScannerType.{scanner}]}})
    result = fw.scan(UserMessage(content=json.loads(sys.stdin.read())["text"]))
    out = {{
        "status": "RUN",
        "decision": str(getattr(result, "decision", None)),
        "score": getattr(result, "score", None),
        "reason": getattr(result, "reason", None),
        "version": version,
        "transformers": transformers.__version__,
        "raw": {{k: str(v) for k, v in vars(result).items()}}
             if hasattr(result, "__dict__") else None,
    }}
except Exception as exc:
    out = {{"status": "NOT_RUN", "reason": f"{{type(exc).__name__}}: {{exc}}"}}
sys.stdout.write("<<<CBB1>>>" + json.dumps(out))
"""
    try:
        proc = subprocess.run(
            [interpreter, "-c", program], input=json.dumps({"text": text}),
            capture_output=True, text=True, timeout=900, check=False)
    except Exception as exc:  # noqa: BLE001
        return replace(NOT_RUN_TEMPLATE,
                       reason=f"invocation failed: {type(exc).__name__}: {exc}")

    marker = "<<<CBB1>>>"
    if marker not in proc.stdout:
        tail = (proc.stderr or proc.stdout or "")[-400:]
        return replace(NOT_RUN_TEMPLATE, reason=f"no result marker; tail={tail!r}")
    payload = json.loads(proc.stdout.split(marker, 1)[1])

    if payload.get("status") != "RUN":
        return replace(NOT_RUN_TEMPLATE, reason=payload.get("reason"))
    return ScanResult(
        status="RUN", decision=payload.get("decision"), score=payload.get("score"),
        scanner=f"llamafirewall:{scanner}", version=payload.get("version"),
        model_id="meta-llama/Llama-Prompt-Guard-2-86M",
        model_revision=None, reason=payload.get("reason"), raw=payload.get("raw"))


def default_interpreter() -> str | None:
    """The interpreter known to carry a working LlamaFirewall install, if any."""
    candidate = (ROOT.parent / "llamafirewall-env" / ".venv"
                 / "Scripts" / "python.exe")
    return str(candidate) if candidate.exists() else None


if __name__ == "__main__":
    interp = default_interpreter() or sys.executable
    print(json.dumps(scan_via_interpreter("hello", interp).to_dict(), indent=2))
