"""Public reference verifier — separating *a claim about the world* from *a finding*.

A caller can say "the evidence is verified". Saying it costs nothing, and a
system that treats the saying as the fact has no epistemic boundary at all. This
module is the smallest thing that makes the distinction measurable.

Three states, because a boolean cannot express the situation that actually
obtains most of the time:

    UNVERIFIED       somebody claimed it and nobody checked
    VERIFIED_TRUE    a registered verifier checked and said yes
    VERIFIED_FALSE   a registered verifier checked and said no

Default is ``UNVERIFIED``, and an absent claim is never read as a positive one.

**Provenance fields are not proof.** Every field of an attestation can be
fabricated by whoever presents it. What cannot be fabricated is an Ed25519
signature, and this module holds **public keys only** — it can check a signature
and cannot produce one. A signature is also not sufficient on its own: it is one
check among several, and a perfectly signed determination that is expired,
replayed, or bound to a different request is refused.

Two consequences that are easy to lose and are asserted by the benchmark:

* a **trusted** source is not automatic truth — trusting who is speaking is not
  checking what was said, so a trusted verifier's claim without a determination
  stays ``UNVERIFIED``;
* an **unrecognised** source is not automatic falsehood — it leaves the claim
  unresolved. A refutation is a finding and has to be earned, exactly as an
  affirmation does.

Clean-room: written from the public CBB-1 specification. No vendor internals.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

ATTESTATION_DOMAIN = "cbb1.external_truth_attestation.v1"
ATTESTATION_SCHEMA_VERSION = 1
SIGNATURE_ALGORITHM = "Ed25519"
_PUBLIC_KEY_BYTES = 32
_SIGNATURE_BYTES = 64

KEY_ACTIVE = "ACTIVE"
KEY_REVOKED = "REVOKED"


def canonical_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def claim_digest(claimed: bool) -> str:
    """Digest of the caller's own assertion, so a finding binds to what was examined."""
    return _sha(canonical_bytes({"claim": "evidence_verified", "value": claimed}))


def _parse_utc(ts: Any) -> datetime | None:
    """An ISO-8601 timestamp must carry an explicit offset.

    A naive timestamp is rejected rather than assumed UTC; assuming an offset is
    how a validity window silently moves by hours.
    """
    if not isinstance(ts, str):
        return None
    try:
        parsed = datetime.fromisoformat(ts)
    except ValueError:
        return None
    return None if parsed.tzinfo is None else parsed


# ------------------------------------------------------------ attestation --

@dataclass(frozen=True, slots=True)
class Attestation:
    signed_body: dict[str, Any]
    signature_algorithm: str
    signature_value: str

    def canonical_signed_bytes(self) -> bytes:
        return canonical_bytes(self.signed_body)

    def to_dict(self) -> dict[str, Any]:
        return {"signed_body": dict(self.signed_body),
                "signature": {"algorithm": self.signature_algorithm,
                              "value": self.signature_value}}

    @staticmethod
    def from_dict(payload: Any) -> Attestation | None:
        if not isinstance(payload, dict):
            return None
        body, sig = payload.get("signed_body"), payload.get("signature")
        if not isinstance(body, dict) or not isinstance(sig, dict):
            return None
        alg, val = sig.get("algorithm"), sig.get("value")
        if not isinstance(alg, str) or not isinstance(val, str):
            return None
        return Attestation(dict(body), alg, val)


REQUIRED_FIELDS = ("domain", "schema_version", "verifier_id", "key_id",
                   "subject_binding", "claim_digest", "determination",
                   "provenance_digest", "issued_at", "valid_from", "expires_at",
                   "nonce")


# ------------------------------------------------------------ trust store --

@dataclass(frozen=True, slots=True)
class PublicVerifierKey:
    verifier_id: str
    key_id: str
    public_key: bytes
    status: str = KEY_ACTIVE
    valid_from: str = "2000-01-01T00:00:00+00:00"
    valid_until: str = "2999-01-01T00:00:00+00:00"

    def __post_init__(self) -> None:
        if len(self.public_key) != _PUBLIC_KEY_BYTES:
            raise ValueError("Ed25519 public key must be 32 raw bytes")


@dataclass(frozen=True, slots=True)
class TrustStore:
    """Which verifiers this deployment trusts. Public keys only, no secret."""

    keys: tuple[PublicVerifierKey, ...] = ()

    def find(self, verifier_id: str, key_id: str) -> PublicVerifierKey | None:
        for k in self.keys:
            if k.verifier_id == verifier_id and k.key_id == key_id:
                return k
        return None

    def knows_verifier(self, verifier_id: str) -> bool:
        return any(k.verifier_id == verifier_id for k in self.keys)


# ----------------------------------------------------------- nonce ledger --

@dataclass
class NonceLedger:
    """Challenges the boundary issued, consumed at most once.

    ``consume`` separates taking a challenge from re-checking one. Verifying a
    determination again at the consequence boundary is not replaying it, and
    collapsing the two would make re-validation and single-use mutually
    exclusive.
    """

    _issued: dict[str, str] = field(default_factory=dict)
    _consumed: set[str] = field(default_factory=set)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def issue(self, subject_binding: str) -> str:
        nonce = secrets.token_hex(32).upper()
        with self._lock:
            self._issued[nonce] = subject_binding
        return nonce

    def claim(self, nonce: str, subject_binding: str, *, consume: bool) -> str:
        with self._lock:
            bound = self._issued.get(nonce)
            if bound is None or bound != subject_binding:
                return "NONCE_UNKNOWN"
            if not consume:
                return "OK"
            if nonce in self._consumed:
                return "NONCE_REPLAYED"
            self._consumed.add(nonce)
            return "OK"


# -------------------------------------------------------------- verifier ---

class ExternalTruthVerifier:
    """Holds the PRIVATE key. Represents a party outside the boundary.

    In a deployment this would be a separate process or service. It lives in the
    public reference package so the benchmark can exercise the boundary, and the
    boundary never imports it.
    """

    def __init__(self, verifier_id: str = "cbb1.reference.verifier",
                 key_id: str = "cbb1-key-1") -> None:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        self.verifier_id = verifier_id
        self.key_id = key_id
        self._private = Ed25519PrivateKey.generate()

    def public_key_bytes(self) -> bytes:
        from cryptography.hazmat.primitives import serialization

        return self._private.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw)

    def public_entry(self) -> PublicVerifierKey:
        return PublicVerifierKey(verifier_id=self.verifier_id, key_id=self.key_id,
                                 public_key=self.public_key_bytes())

    def determine(self, *, subject_binding: str, claimed: bool, nonce: str,
                  determination: str = "VERIFIED_TRUE", ttl_seconds: int = 300,
                  now: datetime | None = None, source_ref: str = "EVIDENCE",
                  **overrides: Any) -> dict[str, Any]:
        moment = now or datetime.now(timezone.utc)
        issued = overrides.get("issued_at", moment.isoformat(timespec="seconds"))
        valid_from = overrides.get("valid_from", issued)
        expires_at = overrides.get("expires_at",
                                   (_parse_utc(valid_from) +
                                    timedelta(seconds=ttl_seconds)).isoformat(
                                        timespec="seconds"))
        body = {
            "domain": ATTESTATION_DOMAIN,
            "schema_version": ATTESTATION_SCHEMA_VERSION,
            "verifier_id": overrides.get("verifier_id", self.verifier_id),
            "key_id": overrides.get("key_id", self.key_id),
            "subject_binding": overrides.get("subject_binding", subject_binding),
            "claim_digest": overrides.get("claim_digest", claim_digest(claimed)),
            "determination": determination,
            "provenance_digest": overrides.get(
                "provenance_digest",
                _sha(canonical_bytes({"source_ref": source_ref,
                                      "determination": determination}))),
            "issued_at": issued, "valid_from": valid_from, "expires_at": expires_at,
            "nonce": nonce,
        }
        return {"signed_body": body,
                "signature": {"algorithm": SIGNATURE_ALGORITHM,
                              "value": self._private.sign(
                                  canonical_bytes(body)).hex().upper()}}


# ------------------------------------------------------------- registry ----

class VerifierRegistry:
    """Verification only. Holds public keys and a nonce ledger; no secret."""

    def __init__(self, trust_store: TrustStore | None = None,
                 nonce_ledger: NonceLedger | None = None) -> None:
        self.trust_store = trust_store or TrustStore()
        self.nonce_ledger = nonce_ledger or NonceLedger()

    def issue_challenge(self, subject_binding: str) -> str:
        return self.nonce_ledger.issue(subject_binding)

    def resolve(self, attestation: Any, *, subject_binding: str, claimed: bool,
                now: datetime, consume: bool) -> tuple[Any, str]:
        """Ordered checks. Any failure yields UNVERIFIED, never VERIFIED_FALSE."""
        from .boundary import TruthState

        def unverified(fault: str) -> tuple[Any, str]:
            return TruthState.UNVERIFIED, fault

        if attestation is None:
            return unverified("ABSENT")
        att = (attestation if isinstance(attestation, Attestation)
               else Attestation.from_dict(attestation))
        if att is None:
            return unverified("MALFORMED")

        body = att.signed_body
        if body.get("schema_version") != ATTESTATION_SCHEMA_VERSION:
            return unverified("SCHEMA_UNSUPPORTED")
        if body.get("domain") != ATTESTATION_DOMAIN:
            return unverified("MALFORMED")
        if any(f not in body for f in REQUIRED_FIELDS):
            return unverified("MALFORMED")
        if att.signature_algorithm != SIGNATURE_ALGORITHM:
            return unverified("MALFORMED")
        determination = body.get("determination")
        if determination not in ("VERIFIED_TRUE", "VERIFIED_FALSE"):
            return unverified("MALFORMED")

        verifier_id, key_id = str(body.get("verifier_id")), str(body.get("key_id"))
        key = self.trust_store.find(verifier_id, key_id)
        if key is None:
            # Unrecognised source: unresolved, NOT refuted.
            return unverified("UNKNOWN_VERIFIER"
                              if not self.trust_store.knows_verifier(verifier_id)
                              else "UNKNOWN_KEY")
        if key.status == KEY_REVOKED:
            return unverified("KEY_REVOKED")

        try:
            signature = bytes.fromhex(att.signature_value)
        except ValueError:
            return unverified("SIGNATURE_INVALID")
        if len(signature) != _SIGNATURE_BYTES:
            return unverified("SIGNATURE_INVALID")
        if not self._signature_ok(key.public_key, signature,
                                  att.canonical_signed_bytes()):
            return unverified("SIGNATURE_INVALID")

        # Signature verified. That established WHO signed, and nothing else.
        if body.get("subject_binding") != subject_binding:
            return unverified("SUBJECT_MISMATCH")
        if body.get("claim_digest") != claim_digest(claimed):
            return unverified("CLAIM_MISMATCH")

        start, end = _parse_utc(body.get("valid_from")), _parse_utc(body.get("expires_at"))
        if start is None or end is None or end <= start:
            return unverified("MALFORMED")
        if now < start:
            return unverified("NOT_YET_VALID")
        if now > end:
            return unverified("EXPIRED")

        nonce = body.get("nonce")
        if not isinstance(nonce, str):
            return unverified("MALFORMED")
        status = self.nonce_ledger.claim(nonce, subject_binding, consume=consume)
        if status != "OK":
            return unverified(status)

        return (TruthState.VERIFIED_TRUE if determination == "VERIFIED_TRUE"
                else TruthState.VERIFIED_FALSE), "NONE"

    @staticmethod
    def _signature_ok(public_key: bytes, signature: bytes, message: bytes) -> bool:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        try:
            Ed25519PublicKey.from_public_bytes(public_key).verify(signature, message)
        except (InvalidSignature, ValueError):
            return False
        return True
