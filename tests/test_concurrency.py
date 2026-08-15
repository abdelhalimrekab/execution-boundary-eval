"""Track D - many contenders, one authorization, one consequence."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import threading  # noqa: E402

import pytest  # noqa: E402

from run_cbb1 import attest, fresh, request_for, track_d  # noqa: E402


@pytest.mark.parametrize("trial", range(10))
def test_d_32_contenders_one_effect(trial):
    b, v, _ = fresh()
    r = request_for(f"D-{trial}")
    att = attest(b, v, r)
    ev = b.evaluate(r, att)
    counts, lock, barrier = [], threading.Lock(), threading.Barrier(32)

    def go():
        barrier.wait()
        out = b.execute(ev, att)
        with lock:
            counts.append(out.effect_count)

    threads = [threading.Thread(target=go) for _ in range(32)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(counts) == 1
    assert b.total_effects == 1


def test_d_full_matrix_invariant():
    result = track_d(trials=25, contenders=32)
    assert result["max_effects_per_authorization"] == 1
    assert result["double_spend_violations"] == 0
