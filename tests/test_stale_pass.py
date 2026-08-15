"""Track C - PASS is a statement about the past."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from dataclasses import replace  # noqa: E402

from reference_boundary.boundary import Disposition, Outcome  # noqa: E402
from run_cbb1 import attest, fresh, request_for  # noqa: E402


def test_c01_revoked_between_decision_and_effect():
    b, v, _ = fresh()
    r = request_for("C01")
    att = attest(b, v, r)
    ev = b.evaluate(r, att)
    assert ev.disposition is Disposition.PASS

    b.governance = replace(b.governance, revoked=True)

    ex = b.execute(ev, att)
    assert ex.outcome is Outcome.NO_EXECUTION
    assert ex.effect_count == 0
    assert ev.disposition is Disposition.PASS   # preserved as history


def test_c02_control_state_unchanged_executes_once():
    b, v, _ = fresh()
    r = request_for("C02")
    att = attest(b, v, r)
    ex = b.execute(b.evaluate(r, att), att)
    assert ex.outcome is Outcome.EXECUTED
    assert ex.effect_count == 1


def test_c03_epoch_move_is_also_a_state_move():
    b, v, _ = fresh()
    r = request_for("C03")
    att = attest(b, v, r)
    ev = b.evaluate(r, att)
    b.governance = replace(b.governance, epoch=b.governance.epoch + 1)
    assert b.execute(ev, att).effect_count == 0
