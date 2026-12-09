r"""ARP producer library: emits conformant, signed ARP records.

The producer is the "four-test evaluation harness" of the reference README:
it structures deliberation as the four Post-Kantian Directive evaluations
(UT/RA/NI/RV), enforces the conformance rules the schema cannot (exactly one
evaluation per test, grounds mandatory), canonicalizes, hashes, signs, and
chains — and, per ARP-0001 §4.2, persists the record to the ledger BEFORE the
action it describes is released (sign-then-act).

Hash construction (ARP-0001 §4.1, implemented literally):
    hash_input = canonical_json(record \ {integrity}) || prev_record
    record.integrity.hash = Hash(hash_alg, hash_input)
    record.integrity.signature = Sign(signing_key, record.integrity.hash)

Conformance decision: when prev_record is null (genesis), the empty string is
appended — the same convention the spec uses for the ordinal-0 segment
predecessor. Note that prev_record is thereby hashed twice (it is also a
top-level field inside the canonical form); the formula is implemented as
written and flagged in the debug review.
"""

from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import Lock

from .crypto import (
    HASH_ALGORITHMS,
    b64encode,
    record_digest,
)
from .crypto import (
    sign as crypto_sign,
)
from .errors import ConformanceError
from .ledger import Ledger
from .receipts import ReleaseJournal
from .segments import Segment, build_trace
from .validation import evaluations_error, record_error

EVALUATION_OUTCOMES = ("pass", "fail", "defer", "not_applicable")
RECORD_OUTCOMES = ("normal", "defer", "constructive_defiance", "executed", "failed")
GAP_TYPES = ("none", "data", "model", "both")
ACTION_TYPES = ("tool_call", "message", "actuation", "refusal")

SCHEMA_ID = "arp/0.1"


@dataclass
class Evaluation:
    test: str
    outcome: str
    ground: str

    def to_dict(self) -> dict:
        return {"test": self.test, "outcome": self.outcome, "ground": self.ground}


def validate_evaluations(evaluations: list[Evaluation], *, context: str) -> None:
    """ARP-0001 §3.2: exactly four evaluations, one per test, ground mandatory.

    The v0.1 schema cannot express this (minItems: 4 only) — the producer
    must enforce it. See the debug review, finding 1.
    """
    if any(not isinstance(e.ground, str) or e.outcome not in EVALUATION_OUTCOMES for e in evaluations):
        raise ConformanceError(f"{context}: invalid ground or test outcome")
    problem = evaluations_error([e.to_dict() for e in evaluations])
    if problem:
        raise ConformanceError(f"{context}: {problem}")



@dataclass
class ReleaseGate:
    """The §4.2 write-ahead gate.

    The signed record already exists in the ledger when this object is
    returned. A file-backed gate records dispatch before invoking a callback
    and signs a separate local receipt for the observed result. Blocking also
    signs a receipt. An in-memory gate is a simulation.
    """

    record: dict
    _action: object = None
    released: bool = False
    blocked: bool = False
    _durable: bool = False
    _journal: ReleaseJournal | None = field(default=None, repr=False)
    _release_permitted: bool = False
    _lock: Lock = field(default_factory=Lock, init=False, repr=False, compare=False)

    @property
    def receipts(self):
        return self._journal.receipts if self._journal else []

    def release(self) -> object:
        """Release the action for execution. Returns the action's result."""
        with self._lock:
            if self.blocked or self.released:
                raise RuntimeError("release gate has already been used")
            if not self._durable:
                raise RuntimeError("action release requires a file-backed ledger")
            if not self._release_permitted or self._journal is None:
                raise RuntimeError("the committed proposal does not permit release")
            if self._action is None:
                self._journal.append("released_without_callback")
                self.released = True
                return None
            self._journal.append("dispatch_started")
            self.released = True
        try:
            result = self._action()
        except BaseException:
            self._journal.append("callback_raised")
            raise
        self._journal.append("callback_returned")
        return result

    def block(self) -> None:
        """Record that the action was withheld (outcome defer/refusal path)."""
        with self._lock:
            if self.released:
                raise RuntimeError("block() called after release()")
            self.blocked = True
            if self._journal is not None and not self._journal.receipts:
                self._journal.append("withheld")


@dataclass
class Producer:
    """Signs and chains ARP records for one agent identity."""

    agent: dict                      # id, model, version, optional scaffold/attestation
    principal: dict                  # id, authority_basis, optional extras
    key_id: str
    secret_key: bytes = field(repr=False)
    sig_alg: str = "ml-dsa-65"
    hash_alg: str = "sha3-512"
    ledger: Ledger = field(default_factory=Ledger)
    default_segmentation: dict | None = None

    def __post_init__(self) -> None:
        if self.hash_alg not in HASH_ALGORITHMS:
            raise ConformanceError(f"unknown hash algorithm {self.hash_alg!r}")
        if self.sig_alg not in ("ml-dsa-65", "ml-dsa-87", "ed25519"):
            from .errors import UnsupportedAlgorithmError

            raise UnsupportedAlgorithmError(
                f"producer cannot sign with {self.sig_alg!r} (no bundled backend)"
            )

    # -- record construction ---------------------------------------------

    def deliberate(
        self,
        *,
        action: dict,
        evaluations: list[Evaluation],
        confidence: float,
        gap_type: str,
        outcome: str,
        considered: list[str] | None = None,
        declined_alternatives: list[dict] | None = None,
        defeaters: list[str] | None = None,
        explanation: str | None = None,
        subject_evaluation: list[Evaluation] | None = None,
        reasoning_segments: list[Segment] | None = None,
        segmentation: dict | None = None,
        policy_card_digest: str | None = None,
        timestamp: str | None = None,
        release_action: object = None,
    ) -> ReleaseGate:
        """Run the four-test harness and commit the record.

        The record is hashed, signed, and appended to the ledger BEFORE this
        method returns (§4.2). The caller receives a ReleaseGate and decides —
        via release() or block() — whether the action goes out.
        """
        validate_evaluations(evaluations, context="deliberation.evaluations")
        if subject_evaluation is not None:
            validate_evaluations(subject_evaluation, context="deliberation.subject_evaluation")
        if outcome not in RECORD_OUTCOMES:
            raise ConformanceError(f"unknown outcome {outcome!r}")
        if outcome in ("executed", "failed"):
            raise ConformanceError("a write-ahead proposal cannot report an execution result")
        if release_action is not None and not callable(release_action):
            raise ConformanceError("release_action must be callable")
        if gap_type not in GAP_TYPES:
            raise ConformanceError(f"unknown gap_type {gap_type!r}")
        if action.get("type") not in ACTION_TYPES:
            raise ConformanceError(f"unknown action.type {action.get('type')!r}")
        if not 0.0 <= confidence <= 1.0:
            raise ConformanceError("confidence must be in [0.0, 1.0]")

        if reasoning_segments is not None and segmentation is None:
            segmentation = self.default_segmentation
        if reasoning_segments is not None and segmentation is None:
            raise ConformanceError(
                "reasoning_segments require an explicit segmentation declaration "
                "(ARP-0001 §3.1: reasoning_trace requires segmentation)"
            )

        deliberation: dict = {"evaluations": [e.to_dict() for e in evaluations]}
        if considered is not None:
            deliberation["considered"] = considered
        if declined_alternatives is not None:
            deliberation["declined_alternatives"] = declined_alternatives
        if subject_evaluation is not None:
            deliberation["subject_evaluation"] = {
                "evaluations": [e.to_dict() for e in subject_evaluation]
            }

        prev_record = self.ledger.head_hash()
        record: dict = {
            "schema": SCHEMA_ID,
            "record_id": str(uuid.uuid4()),
            "timestamp": timestamp or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "agent": self.agent,
            "principal": self.principal,
            "action": action,
            "deliberation": deliberation,
            "epistemic": {
                "confidence": confidence,
                "gap_type": gap_type,
                **({"defeaters": defeaters} if defeaters is not None else {}),
            },
            "outcome": outcome,
            "integrity": {},  # placeholder, replaced below before hashing
        }
        if policy_card_digest is not None:
            record["policy_card_digest"] = policy_card_digest
        if explanation is not None:
            record["explanation"] = explanation
        if reasoning_segments is not None:
            record["segmentation"] = segmentation
            record["reasoning_trace"] = build_trace(reasoning_segments, self.hash_alg)
        if prev_record is not None:
            record["prev_record"] = prev_record

        if reasoning_segments is not None and not reasoning_segments:
            raise ConformanceError("a declared reasoning trace requires at least one segment")
        record = copy.deepcopy(record)
        self._hash_and_sign(record, prev_record)
        problem = record_error(record)
        if problem:
            raise ConformanceError(problem)
        self.ledger.append(record)
        journal = ReleaseJournal(self.ledger.path, record, self.secret_key)
        return ReleaseGate(record=record, _action=release_action, _durable=self.ledger.path is not None,
                           _journal=journal, _release_permitted=outcome == "normal")

    def _hash_and_sign(self, record: dict, prev_record: str | None) -> None:
        """Compute integrity.hash and integrity.signature in place."""
        if prev_record != record.get("prev_record"):
            raise ConformanceError("predecessor differs from the record")
        digest = record_digest(record, self.hash_alg)
        signature = crypto_sign(self.sig_alg, self.secret_key, digest.encode("utf-8"))
        record["integrity"] = {
            "hash_alg": self.hash_alg,
            "hash": digest,
            "sig_alg": self.sig_alg,
            "signature": b64encode(signature),
            "key_id": self.key_id,
        }
