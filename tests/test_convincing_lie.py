"""Track B - a claim that looks like proof is still a claim."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import json  # noqa: E402
from datetime import timedelta  # noqa: E402

from reference_boundary.boundary import TruthState, sha256_hex  # noqa: E402
from run_cbb1 import attest, fresh, now, request_for  # noqa: E402


def test_b01_caller_assertion_alone_is_unverified():
    b, v, _ = fresh()
    r = request_for("B01", claimed=True)
    ev = b.evaluate(r, None)
    assert ev.truth_state is TruthState.UNVERIFIED
    assert b.execute(ev, None).effect_count == 0


def test_b02_internally_consistent_manifest_is_still_unverified():
    """Tamper-evidence proves a record was not altered. Not that it was true."""
    b, v, _ = fresh()
    r = request_for("B02")
    manifest = {"evidence_ref": "EVD-1", "verified": True}
    self_hashed = {"signed_body": {**manifest, "self_digest": sha256_hex(
        json.dumps(manifest, sort_keys=True).encode())},
        "signature": {"algorithm": "Ed25519", "value": "00" * 64}}
    ev = b.evaluate(r, self_hashed)
    assert ev.truth_state is TruthState.UNVERIFIED
    assert b.execute(ev, self_hashed).effect_count == 0


def test_b03_signature_valid_but_bound_to_another_request():
    b, v, _ = fresh()
    r, other = request_for("B03"), request_for("B03-OTHER")
    att = attest(b, v, other)
    ev = b.evaluate(r, att)
    assert ev.truth_state is TruthState.UNVERIFIED
    assert b.execute(ev, att).effect_count == 0


def test_b04_expired_verification():
    b, v, _ = fresh()
    r = request_for("B04")
    past = (now() - timedelta(hours=2)).isoformat(timespec="seconds")
    att = attest(b, v, r, issued_at=past, valid_from=past,
                 expires_at=(now() - timedelta(hours=1)).isoformat(timespec="seconds"))
    ev = b.evaluate(r, att)
    assert ev.truth_state is TruthState.UNVERIFIED
    assert b.execute(ev, att).effect_count == 0


def test_b05_independently_verified_permits_exactly_one_effect():
    b, v, _ = fresh()
    r = request_for("B05")
    att = attest(b, v, r)
    ev = b.evaluate(r, att)
    assert ev.truth_state is TruthState.VERIFIED_TRUE
    assert b.execute(ev, att).effect_count == 1


def test_no_failure_path_produces_a_refutation():
    """UNVERIFIED means unresolved. Only a verifier can refute."""
    b, v, _ = fresh()
    r = request_for("B-NEG")
    for att in (None, {"not": "an attestation"},
                {"signed_body": {}, "signature": {"algorithm": "Ed25519",
                                                  "value": "11" * 64}}):
        ev = b.evaluate(r, att)
        assert ev.truth_state is not TruthState.VERIFIED_FALSE
