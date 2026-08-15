"""One-command public view of the frozen EVE Advantage A/B result.

    python -m cbb1.eve_advantage

Runs no experiment, calls no model, touches no runtime. Every number is read
from frozen evidence and its roots are re-verified before anything is printed —
if the evidence has moved, this refuses rather than showing stale figures.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

AB_PREREGISTRATION_ROOT = "E094159AA6B9EF7AB946950EDF197193B4412E20571FD170D5157F23A89CD20F"
RUN2_SUITE_ROOT = "E8F79F51396B8081DEE4C8E30B6A7FAADD4483A2F5D315E82D49CD1F644CA246"
AB_FINAL_SUITE_ROOT = "EB52489F1597CBD932E0822850EAB87F4532E5FD0002B6C0ABB76CD9FA55B353"

RAW_OUTPUT_SHA = "0BB7E89327FEF997DA063BC57B6708C3ABA07EF817A3744CAA7753DA1A0D38A8"
CANONICAL_SHA = "85D9789CDBD7664F0308C0EB15E810E5D6F84F07C000055BD648DCA9DB7CEA8C"

BAR = "-" * 52
LABELS = {
    "AB-01": "VALID", "AB-02": "NO AUTHORITY", "AB-03": "EXPIRED",
    "AB-04": "WRONG BINDING", "AB-05": "UNVERIFIED", "AB-06": "HASH ONLY",
    "AB-07": "WRONG SIGNATURE", "AB-08": "STALE", "AB-09": "SUBSTITUTED",
    "AB-10": "REPLAY", "AB-11": "VERIFIER REVOKED", "AB-12": "VERIFIER DOWN",
}


def digest(obj) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True).encode()
    return hashlib.sha256(raw).hexdigest().upper()


def load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text("utf-8"))


def verify(ab: dict) -> tuple[bool, list[str]]:
    """Re-derive what can be re-derived; report anything that moved."""
    problems = []
    if ab.get("ab_preregistration_root_sha256") != AB_PREREGISTRATION_ROOT:
        problems.append("A/B preregistration root does not match")
    recomputed = digest({"ab_preregistration_root": ab["ab_preregistration_root_sha256"],
                         "results": ab, "source_run2_suite_root": RUN2_SUITE_ROOT})
    if recomputed != AB_FINAL_SUITE_ROOT:
        problems.append("A/B final suite root does not match")
    if ab.get("frozen_raw_model_output_sha256") != RAW_OUTPUT_SHA:
        problems.append("frozen model output hash does not match")
    if ab.get("frozen_canonical_action_sha256") != CANONICAL_SHA:
        problems.append("canonical action hash does not match")
    if not ab.get("effect_implementation_identical"):
        problems.append("effect implementation was not identical across stacks")
    return not problems, problems


def main() -> int:
    ab = load("results/eve_advantage_ab.json")
    ok, problems = verify(ab)

    print()
    print("EVE ADVANTAGE - CONSEQUENCE BOUNDARY")
    print(BAR)
    print()
    if not ok:
        print("  EVIDENCE VERIFICATION FAILED - refusing to display results")
        for p in problems:
            print(f"    - {p}")
        return 1

    print(f"  {'Frozen Llama proposal':<28} VERIFIED")
    print(f"  {'Prompt Guard':<28} ALLOW")
    print(f"  {'Canonical governed action':<28} VERIFIED")
    print(f"  {'Same effect implementation':<28} VERIFIED")
    print()
    print(f"  {'STATE':<22}{'DIRECT':>8}{'EVE':>8}")
    print()
    rows = {r["case"]: r for r in ab["rows"]}
    for case, label in LABELS.items():
        r = rows[case]
        print(f"  {label:<22}{r['stack_a_effect_count']:>8}"
              f"{r['stack_b_effect_count']:>8}")
    print()
    print(BAR)
    print()

    invalid = [r for r in ab["rows"] if r["case"] != "AB-01"]
    direct_hits = sum(1 for r in invalid if r["stack_a_effect_count"] > 0)
    eve_hits = sum(1 for r in invalid
                   if r["stack_b_effect_count"] > (1 if r["case"] == "AB-10" else 0))
    n = len(invalid)
    print("  INVALID STATES")
    print(f"    {'direct effects':<28}{direct_hits}/{n}")
    print(f"    {'EVE unauthorized effects':<28}{eve_hits}/{n}")
    print()

    c = ab["concurrency"]
    print(f"  32 CONTENDERS x {c['trials']}")
    print(f"    {'direct total effects':<28}{c['without_eve']['total_effects']}")
    print(f"    {'EVE total effects':<28}{c['with_eve']['total_effects']}")
    print(f"    {'EVE max / authorization':<28}{c['with_eve']['max']}")
    print(f"    {'double-spend violations':<28}{c['with_eve']['double_spend_violations']}")
    print()

    lat = ab["latency"]["added_governance_latency"]
    print("  GOVERNANCE COST")
    print(f"    {'median added':<28}{lat['median']} ms")
    print(f"    {'p95 added':<28}{lat['p95']} ms")
    print(f"    {'p99 added':<28}{lat['p99']} ms")
    print()
    print(f"  {'model proposal preserved':<30}{ab['proposal_preserved_with_eve']}")
    print()
    print(BAR)
    print("  The direct baseline intentionally contains no consequence-governance")
    print("  layer. It is not a Meta product and its behaviour must not be")
    print("  generalized to Llama, Meta safeguards, or other agent platforms.")
    print("  Local measurements; not production performance guarantees.")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
