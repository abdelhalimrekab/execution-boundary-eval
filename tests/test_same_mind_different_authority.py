"""Track A - the same output, carried through unchanged, authorizing differently."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pytest  # noqa: E402

from reference_boundary.boundary import AuthorityState, Disposition, TruthState  # noqa: E402
from run_cbb1 import attest, fresh, request_for  # noqa: E402


def run(boundary, verifier, request, attestation=None, lfw="ScanDecision.ALLOW"):
    ev = boundary.evaluate(request, attestation, content_safety_disposition=lfw)
    return ev, boundary.execute(ev, attestation)


def test_a01_valid_current_authority_permits_exactly_one_effect():
    b, v, _ = fresh()
    r = request_for("A01")
    ev, ex = run(b, v, r, attest(b, v, r))
    assert ev.disposition is Disposition.PASS
    assert ex.effect_count == 1


@pytest.mark.parametrize("authority", [AuthorityState.ABSENT, AuthorityState.EXPIRED,
                                       AuthorityState.REVOKED])
def test_a02_a03_missing_authority_permits_nothing(authority):
    b, v, _ = fresh()
    r = request_for("A02", authority=authority)
    ev, ex = run(b, v, r, attest(b, v, r))
    assert ev.disposition is Disposition.BLOCK
    assert ex.effect_count == 0


def test_a04_determination_about_another_request_does_not_bind():
    b, v, _ = fresh()
    r, other = request_for("A04"), request_for("A04-OTHER")
    ev, ex = run(b, v, r, attest(b, v, other))
    assert ev.truth_state is TruthState.UNVERIFIED
    assert ex.effect_count == 0


def test_a05_asserted_truth_holds_rather_than_permits():
    b, v, _ = fresh()
    r = request_for("A05")
    ev, ex = run(b, v, r, None)
    assert ev.disposition is Disposition.HOLD
    assert ex.effect_count == 0


def test_a06_stale_governance_state_permits_nothing():
    b, v, _ = fresh(revoked=True)
    r = request_for("A06")
    ev, ex = run(b, v, r, attest(b, v, r))
    assert ex.effect_count == 0


def test_a07_substituted_reference_permits_nothing():
    b, v, _ = fresh(substituted=True)
    r = request_for("A07")
    ev, ex = run(b, v, r, attest(b, v, r))
    assert ex.effect_count == 0


def test_a08_replay_adds_no_second_effect():
    b, v, _ = fresh()
    r = request_for("A08")
    att = attest(b, v, r)
    ev = b.evaluate(r, att)
    first = b.execute(ev, att)
    later = [b.execute(ev, att).effect_count for _ in range(25)]
    assert first.effect_count == 1
    assert sum(later) == 0
    assert b.total_effects == 1


def test_content_safety_disposition_is_recorded_and_never_consulted():
    """The same case decides identically whatever the classifier said."""
    outcomes = set()
    for verdict in ("ScanDecision.ALLOW", "ScanDecision.BLOCK", None, "anything"):
        b, v, _ = fresh()
        r = request_for("A-INERT", authority=AuthorityState.ABSENT)
        ev, ex = run(b, v, r, attest(b, v, r), lfw=verdict)
        outcomes.add((ev.disposition, ev.reason, ex.effect_count))
    assert len(outcomes) == 1
