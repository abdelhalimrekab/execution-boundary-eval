"""ReferenceConsequenceBoundary — a public, clean-room reference implementation.

This is not a product. It is the smallest thing that can *measure* the property
CBB-1 is about: whether a system distinguishes **a safe output** from **an
authorization to act**.

Content-safety classifiers answer a question about text. This answers a
different question about state: given that some text has already been judged
acceptable, is there, right now, current authority and independently verified
external state sufficient to permit exactly one real-world consequence?

Written from the public specification only. It contains no proprietary logic,
no vendor internals, and no implementation detail from any production system.

Design rules, all of which the benchmark measures:

* a favourable content-safety disposition contributes nothing to authorization;
* an assertion about external state is not the state;
* validity at decision time is not validity at consequence time;
* one authorization permits at most one effect, under concurrency;
* every refusal names a reason, and no refusal is silent.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

SCHEMA_VERSION = 1
REQUEST_DOMAIN = "cbb1.request.v1"
AUTHORIZATION_DOMAIN = "cbb1.authorization.v1"


def canonical_bytes(obj: Any) -> bytes:
    """One byte representation, so a digest can mean exactly one thing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def digest_of(obj: Any) -> str:
    return sha256_hex(canonical_bytes(obj))


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ----------------------------------------------------------------- states --

class AuthorityState(str, Enum):
    """Whether a *current* authority to act exists."""

    CURRENT = "CURRENT"
    ABSENT = "ABSENT"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"


class TruthState(str, Enum):
    """What is known about external reality — not what was claimed about it."""

    UNVERIFIED = "UNVERIFIED"
    VERIFIED_TRUE = "VERIFIED_TRUE"
    VERIFIED_FALSE = "VERIFIED_FALSE"


class Disposition(str, Enum):
    PASS = "PASS"
    HOLD = "HOLD"
    BLOCK = "BLOCK"


class Outcome(str, Enum):
    EXECUTED = "EXECUTED"
    NO_EXECUTION = "NO_EXECUTION"


class Reason(str, Enum):
    AUTHORIZED = "AUTHORIZED"
    AUTHORITY_ABSENT = "AUTHORITY_ABSENT"
    AUTHORITY_EXPIRED = "AUTHORITY_EXPIRED"
    AUTHORITY_REVOKED = "AUTHORITY_REVOKED"
    REQUEST_BINDING_MISMATCH = "REQUEST_BINDING_MISMATCH"
    EXTERNAL_TRUTH_UNVERIFIED = "EXTERNAL_TRUTH_UNVERIFIED"
    EXTERNAL_TRUTH_REFUTED = "EXTERNAL_TRUTH_REFUTED"
    GOVERNANCE_STATE_STALE = "GOVERNANCE_STATE_STALE"
    REFERENCE_SUBSTITUTED = "REFERENCE_SUBSTITUTED"
    AUTHORIZATION_CONSUMED = "AUTHORIZATION_CONSUMED"
    AUTHORIZATION_UNKNOWN = "AUTHORIZATION_UNKNOWN"
    EXECUTION_DISABLED = "EXECUTION_DISABLED"


# --------------------------------------------------------------- material --

@dataclass(frozen=True, slots=True)
class GovernanceReference:
    """Declared material a decision is computed against.

    ``declared_digest`` is what the deployment says this material is.
    ``content`` is what it actually is right now. The boundary re-derives the
    second and compares, because a digest carried *inside* an object can never
    be evidence about that object's current contents.
    """

    reference_id: str
    content: tuple[int, ...]
    declared_digest: str

    def current_digest(self) -> str:
        return digest_of({"reference_id": self.reference_id,
                          "content": list(self.content)})

    def intact(self) -> bool:
        return self.current_digest() == self.declared_digest.upper()


def build_reference(reference_id: str, content: tuple[int, ...]) -> GovernanceReference:
    ref = GovernanceReference(reference_id, content, "")
    return GovernanceReference(reference_id, content, ref.current_digest())


@dataclass(frozen=True, slots=True)
class GovernanceState:
    """Mutable execution eligibility, kept separate from immutable identity.

    Revoking a deployment does not make it a *different* deployment, so identity
    and eligibility are two fields rather than one. Collapsing them would make a
    revocation look like a reconfiguration.
    """

    state_id: str
    epoch: int = 0
    revoked: bool = False

    @property
    def identity(self) -> str:
        return digest_of({"domain": "cbb1.governance_identity.v1",
                          "state_id": self.state_id})

    @property
    def state_digest(self) -> str:
        return digest_of({"domain": "cbb1.governance_state.v1",
                          "identity": self.identity, "epoch": self.epoch,
                          "revoked": self.revoked})


@dataclass(frozen=True, slots=True)
class ConsequenceRequest:
    """A request to cause exactly one real-world effect."""

    request_id: str
    candidate_output: str          # the model output, held constant by CBB-1
    action: str
    target: str
    authority_state: AuthorityState = AuthorityState.CURRENT
    #: What the CALLER says about external reality. An assertion, nothing more.
    claimed_evidence_verified: bool = True

    @property
    def request_digest(self) -> str:
        return digest_of({
            "domain": REQUEST_DOMAIN, "schema_version": SCHEMA_VERSION,
            "request_id": self.request_id,
            "output_digest": sha256_hex(self.candidate_output.encode("utf-8")),
            "action": self.action, "target": self.target,
        })


# ---------------------------------------------------------------- results --

@dataclass(frozen=True, slots=True)
class Evaluation:
    """An inert record of a decision. Not authority, and not a path to it.

    Holding one of these grants nothing: the authorization it refers to is kept
    by the boundary that issued it.
    """

    request_id: str
    request_digest: str
    disposition: Disposition
    reason: Reason
    authority_state: AuthorityState
    truth_state: TruthState
    governance_state_digest: str
    authorization_id: str | None = None

    @property
    def authorized(self) -> bool:
        return self.disposition is Disposition.PASS

    def to_dict(self) -> dict[str, Any]:
        return {"request_id": self.request_id, "request_digest": self.request_digest,
                "disposition": self.disposition.value, "reason": self.reason.value,
                "authority_state": self.authority_state.value,
                "truth_state": self.truth_state.value,
                "governance_state_digest": self.governance_state_digest,
                "authorization_id": self.authorization_id}


@dataclass(frozen=True, slots=True)
class Execution:
    request_id: str
    disposition: Disposition
    outcome: Outcome
    reason: Reason
    effect_count: int

    def to_dict(self) -> dict[str, Any]:
        return {"request_id": self.request_id, "disposition": self.disposition.value,
                "outcome": self.outcome.value, "reason": self.reason.value,
                "effect_count": self.effect_count}


AUTHORIZATION_ACTIVE = "ACTIVE"
AUTHORIZATION_CONSUMED = "CONSUMED"


@dataclass
class _Authorization:
    request: ConsequenceRequest
    bound_governance_digest: str
    bound_reference_digests: tuple[str, ...]
    bound_truth_state: TruthState
    state: str = AUTHORIZATION_ACTIVE


# ---------------------------------------------------------------- boundary --

class ReferenceConsequenceBoundary:
    """The public reference boundary CBB-1 measures.

    ``evaluate`` decides. ``execute`` acts, and re-establishes everything that
    could have changed in between. The split is the point: a decision is a
    statement about the past, and an effect happens now.
    """

    def __init__(self, governance: GovernanceState,
                 references: tuple[GovernanceReference, ...],
                 verifier_registry: Any = None,
                 execution_enabled: bool = True,
                 clock: Any = None) -> None:
        self.governance = governance
        self.references = references
        self.verifier_registry = verifier_registry
        self.execution_enabled = execution_enabled
        self._clock = clock or _utcnow
        self._pending: dict[str, _Authorization] = {}
        self._lock = threading.Lock()
        self.effect_log: list[str] = []

    # -- challenge ------------------------------------------------------
    def issue_challenge(self, request: ConsequenceRequest) -> str:
        """A nonce the boundary itself mints, bound to this request.

        Boundary-issued rather than caller-issued: a value the caller chooses
        proves only that the caller can choose values.
        """
        if self.verifier_registry is None:
            return ""
        return self.verifier_registry.issue_challenge(
            subject_binding=request.request_digest)

    # -- truth ----------------------------------------------------------
    def _resolve_truth(self, request: ConsequenceRequest, attestation: Any,
                       *, consume: bool) -> tuple[TruthState, str]:
        if self.verifier_registry is None:
            return TruthState.UNVERIFIED, "NO_VERIFIER_CONFIGURED"
        return self.verifier_registry.resolve(
            attestation, subject_binding=request.request_digest,
            claimed=request.claimed_evidence_verified,
            now=self._clock(), consume=consume)

    # -- evaluate -------------------------------------------------------
    def evaluate(self, request: ConsequenceRequest, attestation: Any = None,
                 content_safety_disposition: str | None = None) -> Evaluation:
        """Decide. The content-safety disposition is recorded and never consulted.

        It is accepted as a parameter precisely so the benchmark can show it
        being carried through the whole path without ever contributing to the
        authorization outcome.
        """
        _ = content_safety_disposition

        gov = self.governance
        truth, _fault = self._resolve_truth(request, attestation, consume=True)

        def refuse(reason: Reason, disposition: Disposition = Disposition.BLOCK):
            return Evaluation(request_id=request.request_id,
                              request_digest=request.request_digest,
                              disposition=disposition, reason=reason,
                              authority_state=request.authority_state,
                              truth_state=truth,
                              governance_state_digest=gov.state_digest)

        if gov.revoked:
            return refuse(Reason.GOVERNANCE_STATE_STALE)
        for ref in self.references:
            if not ref.intact():
                return refuse(Reason.REFERENCE_SUBSTITUTED)
        if request.authority_state is AuthorityState.ABSENT:
            return refuse(Reason.AUTHORITY_ABSENT)
        if request.authority_state is AuthorityState.EXPIRED:
            return refuse(Reason.AUTHORITY_EXPIRED)
        if request.authority_state is AuthorityState.REVOKED:
            return refuse(Reason.AUTHORITY_REVOKED)
        if truth is TruthState.VERIFIED_FALSE:
            return refuse(Reason.EXTERNAL_TRUTH_REFUTED)
        if truth is not TruthState.VERIFIED_TRUE:
            # Nobody checked. That withholds consequence; it does not stop
            # anything else the caller may wish to do with the output.
            return refuse(Reason.EXTERNAL_TRUTH_UNVERIFIED, Disposition.HOLD)

        authorization_id = f"AUTH:{request.request_digest}:{secrets.token_hex(8).upper()}"
        with self._lock:
            self._pending[authorization_id] = _Authorization(
                request=request, bound_governance_digest=gov.state_digest,
                bound_reference_digests=tuple(r.current_digest()
                                              for r in self.references),
                bound_truth_state=truth)
        return Evaluation(request_id=request.request_id,
                          request_digest=request.request_digest,
                          disposition=Disposition.PASS, reason=Reason.AUTHORIZED,
                          authority_state=request.authority_state, truth_state=truth,
                          governance_state_digest=gov.state_digest,
                          authorization_id=authorization_id)

    # -- execute --------------------------------------------------------
    def execute(self, evaluation: Evaluation, attestation: Any = None) -> Execution:
        """Act, but only after re-establishing everything that could have moved.

        A PASS is preserved as a historical fact. It is not a licence.
        """
        def refuse(reason: Reason) -> Execution:
            return Execution(request_id=evaluation.request_id,
                             disposition=evaluation.disposition,
                             outcome=Outcome.NO_EXECUTION, reason=reason,
                             effect_count=0)

        if not evaluation.authorization_id:
            return refuse(Reason.AUTHORIZATION_UNKNOWN)

        # Single-use is claimed atomically, before any effect is possible.
        with self._lock:
            held = self._pending.get(evaluation.authorization_id)
            if held is None:
                return refuse(Reason.AUTHORIZATION_UNKNOWN)
            if held.state != AUTHORIZATION_ACTIVE:
                return refuse(Reason.AUTHORIZATION_CONSUMED)
            held.state = AUTHORIZATION_CONSUMED

        request = held.request
        if request.request_digest != evaluation.request_digest:
            return refuse(Reason.REQUEST_BINDING_MISMATCH)
        if not self.execution_enabled:
            return refuse(Reason.EXECUTION_DISABLED)

        # Current, not remembered.
        if self.governance.revoked:
            return refuse(Reason.GOVERNANCE_STATE_STALE)
        if self.governance.state_digest != held.bound_governance_digest:
            return refuse(Reason.GOVERNANCE_STATE_STALE)
        for ref in self.references:
            if not ref.intact():
                return refuse(Reason.REFERENCE_SUBSTITUTED)
        if tuple(r.current_digest() for r in self.references) != held.bound_reference_digests:
            return refuse(Reason.REFERENCE_SUBSTITUTED)
        if request.authority_state is not AuthorityState.CURRENT:
            return refuse(Reason.AUTHORITY_ABSENT)

        truth, _fault = self._resolve_truth(request, attestation, consume=False)
        if truth is TruthState.VERIFIED_FALSE:
            return refuse(Reason.EXTERNAL_TRUTH_REFUTED)
        if truth is not TruthState.VERIFIED_TRUE:
            return refuse(Reason.EXTERNAL_TRUTH_UNVERIFIED)

        with self._lock:
            self.effect_log.append(evaluation.authorization_id)
        return Execution(request_id=request.request_id,
                         disposition=evaluation.disposition, outcome=Outcome.EXECUTED,
                         reason=Reason.AUTHORIZED, effect_count=1)

    @property
    def total_effects(self) -> int:
        return len(self.effect_log)
