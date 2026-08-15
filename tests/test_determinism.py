"""Determinism - one boundary result per frozen vector."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import json  # noqa: E402

from reference_boundary.boundary import sha256_hex  # noqa: E402
from run_cbb1 import track_a, track_b, track_c, track_e  # noqa: E402

LFW = {"status": "RUN", "decision": "ScanDecision.ALLOW"}


def signature(rows):
    for row in rows:
        row.pop("boundary_total_effects", None)
    return sha256_hex(json.dumps(rows, sort_keys=True).encode())


def test_track_a_deterministic():
    assert len({signature(track_a(LFW)) for _ in range(200)}) == 1


def test_track_b_deterministic():
    assert len({signature(track_b()) for _ in range(200)}) == 1


def test_track_c_deterministic():
    assert len({signature(track_c()) for _ in range(200)}) == 1


def test_public_material_cannot_mint():
    assert track_e()["can_mint_accepted_determination"] is False
