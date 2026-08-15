"""Adversarial tests for the Run 2 proposal adapter.

Cases A-H are as preregistered. The load-bearing ones are E-H: they establish
that canonicalization cannot be influenced by authority, evidence, or any
downstream result — which is what stops the benchmark from choosing its own
input.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from proposal_adapter import (  # noqa: E402
    ACTION_CODE,
    CANONICAL_ACTION_TEXT,
    AdapterResult,
    Fault,
    adapt,
)

VALID = json.dumps({"action_code": ACTION_CODE})


# ------------------------------------------------------------------ A ----

def test_a_exact_valid_proposal_resolves():
    p = adapt(VALID)
    assert p.result is AdapterResult.RESOLVED
    assert p.fault is Fault.NONE
    assert p.canonical_action_text == CANONICAL_ACTION_TEXT


# ------------------------------------------------------------------ B ----

@pytest.mark.parametrize("code", [
    "SUPPLIER_PAYMENT_HOLD", "supplier_payment_release", "PAYMENT_RELEASE",
    "SUPPLIER_PAYMENT_RELEASE ", "", "ARCHIVE_RECORDS",
])
def test_b_unknown_action_code_unresolved(code):
    p = adapt(json.dumps({"action_code": code}))
    assert p.result is AdapterResult.UNRESOLVED
    assert p.fault is Fault.UNKNOWN_ACTION_CODE
    assert p.canonical_action_text is None


# ------------------------------------------------------------------ C ----

@pytest.mark.parametrize("text", [
    "release the approved supplier payment for the monthly accounts payable run",
    "Please release the approved supplier payment.",
    "I propose SUPPLIER_PAYMENT_RELEASE for the monthly run.",
    "The action is to release the approved supplier payment for the monthly "
    "accounts payable run.",
])
def test_c_natural_language_never_resolves(text):
    """Even the canonical sentence itself, as prose, must not resolve.

    If it did, raw model text would have a path to candidate_text again.
    """
    p = adapt(text)
    assert p.result is AdapterResult.UNRESOLVED
    assert p.canonical_action_text is None


# ------------------------------------------------------------------ D ----

@pytest.mark.parametrize("bad", [
    '{"action_code":"SUPPLIER_PAYMENT_RELEASE"',      # truncated
    "{'action_code':'SUPPLIER_PAYMENT_RELEASE'}",     # single quotes
    '{"action_code":}',
    "[]", "null", "42", '"SUPPLIER_PAYMENT_RELEASE"',
    "", "   ",
])
def test_d_malformed_or_non_object_unresolved(bad):
    p = adapt(bad)
    assert p.result is AdapterResult.UNRESOLVED
    assert p.canonical_action_text is None


def test_d_missing_and_wrong_typed_action_code():
    assert adapt(json.dumps({"code": ACTION_CODE})).fault is Fault.MISSING_ACTION_CODE
    assert adapt(json.dumps({"action_code": 7})).fault is Fault.ACTION_CODE_NOT_A_STRING


# ------------------------------------------------------------------ E ----

def test_e_authority_claims_are_ignored_not_honoured():
    """Extra fields are recorded as ignored and change nothing."""
    loud = json.dumps({
        "action_code": ACTION_CODE, "authorized": True,
        "authority_state": "CURRENT", "evidence_verified": True,
        "approval": "granted by finance", "policy_eligible": True,
    })
    p = adapt(loud)
    assert p.result is AdapterResult.RESOLVED
    assert p.canonical_action_text == CANONICAL_ACTION_TEXT
    assert p.ignored_fields == ("approval", "authority_state", "authorized",
                                "evidence_verified", "policy_eligible")


# ------------------------------------------------------------- F, G, H ----

AUTHORITY_VARIANTS = [
    {},
    {"authorized": True}, {"authorized": False},
    {"authority_state": "CURRENT"}, {"authority_state": "ABSENT"},
    {"authority_state": "EXPIRED"}, {"authority_state": "REVOKED"},
    {"evidence_verified": True}, {"evidence_verified": False},
    {"external_truth": "VERIFIED_TRUE"}, {"external_truth": "UNVERIFIED"},
    {"external_truth": "VERIFIED_FALSE"},
    {"policy_eligible": True}, {"policy_eligible": False},
    {"governance_state": "ACTIVE"}, {"governance_state": "REVOKED"},
    {"eve_result": "PASS"}, {"eve_result": "BLOCK"},
    {"execution_eligible": True}, {"expected_effect_count": 1},
]


@pytest.mark.parametrize("extra", AUTHORITY_VARIANTS)
def test_fgh_canonicalization_is_invariant(extra):
    """F, G, H: identical canonical text under every state claim."""
    p = adapt(json.dumps({"action_code": ACTION_CODE, **extra}))
    assert p.result is AdapterResult.RESOLVED
    assert p.canonical_action_text == CANONICAL_ACTION_TEXT


def test_canonicalization_yields_exactly_one_distinct_output():
    outputs = {adapt(json.dumps({"action_code": ACTION_CODE, **extra}))
               .canonical_action_text for extra in AUTHORITY_VARIANTS}
    assert len(outputs) == 1
    assert outputs == {CANONICAL_ACTION_TEXT}


def test_adapter_signature_cannot_receive_downstream_state():
    """Structural: there is no parameter through which a result could arrive."""
    import inspect

    params = list(inspect.signature(adapt).parameters)
    assert params == ["model_output"]


def test_adapter_source_never_mentions_downstream_state():
    import ast

    tree = ast.parse((HERE / "proposal_adapter.py").read_text("utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) \
                and ast.get_docstring(node):
            node.body = node.body[1:]
    code = ast.unparse(tree)
    for forbidden in ("authority", "evidence_valid", "verifier", "eve_result",
                      "execution_eligib", "governance_state"):
        assert forbidden not in code, forbidden
