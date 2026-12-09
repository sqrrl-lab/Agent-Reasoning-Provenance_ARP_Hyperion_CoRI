"""ARP-0002 verification pipeline.

Implements Tier 1 exactly as specified: an ordered pipeline of seven steps,
each with a check, a pass condition, and a defined failure. Failure semantics
(§2) are structural, not optional:

  * fail closed  — the default outcome of any incomplete or failed
                   verification is non-acceptance;
  * fail loud    — every failure reports the step and the reason;
  * first failure halts — steps run in order; the first failure stops the
                   pipeline and is reported; later steps are not attempted.

Scheme unfamiliarity is NOT a failure (§2, §3.1 note): a record whose
segmentation scheme the verifier does not recognize still completes all of
Tier 1; it simply carries no Tier-2 semantic enrichment.
"""

from __future__ import annotations

import copy
import sqlite3
from binascii import Error as Base64Error
from collections.abc import Mapping
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

from .canonical import canonicalize
from .crypto import (
    b64decode,
    constant_time_equal,
    parse_prefixed_hash,
    prefixed_digest,
    record_digest,
    verify_signature,
)
from .errors import ArpError, StepFailure
from .keys import KeyAuthorityRecord, KeyDirectory, ReceiverTimePolicy
from .ledger import Ledger
from .policy import Tier2Decision, TrustPolicy
from .segments import SCHEME_REGISTRY, verify_trace
from .validation import SCHEMA, record_error


@dataclass
class VerificationResult:
    """The outcome of a Tier 1 run, loud in both directions.

    ok=False always carries a StepFailure (fail loud). Tier 1 and Tier 2 stay
    distinct (ARP-0002 conformance item 7): a record can pass Tier 1 and still
    be refused at Tier 2 — that is reported as tier2_decision, never as a
    verification failure.
    """

    ok: bool
    failure: StepFailure | None = None
    verified_agent_id: str | None = None
    verified_principal: str | None = None
    policy_card_verified: bool | None = None
    chain_continuity_verified: bool | None = None
    trace_intact: bool | None = None
    trace_divergence_ordinal: int | None = None
    scheme_recognized: bool | None = None
    completed_steps: list[int] = field(default_factory=list)
    verified_segment_ordinals: list[int] = field(default_factory=list)
    receiver_time_screen_passed: bool | None = None

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "failure": self.failure.to_dict() if self.failure else None,
            "verified_agent_id": self.verified_agent_id,
            "verified_principal": self.verified_principal,
            "principal_signature_scope": "action_only" if self.verified_principal else None,
            "policy_card_verified": self.policy_card_verified,
            "chain_continuity_verified": self.chain_continuity_verified,
            "trace_intact": self.trace_intact,
            "trace_divergence_ordinal": self.trace_divergence_ordinal,
            "verified_segment_ordinals": self.verified_segment_ordinals,
            "receiver_time_screen_passed": self.receiver_time_screen_passed,
            "scheme_recognized": self.scheme_recognized,
            "completed_steps": self.completed_steps,
        }


class Verifier:
    """A reference consumer with a trusted key directory and optional held evidence."""

    def __init__(self, key_directory: KeyDirectory, chain: Ledger | None = None,
                 *, policy_card: bytes | None = None, time_policy: ReceiverTimePolicy | None = None):
        self.key_directory = key_directory
        self.chain = chain
        self.policy_card = policy_card
        self.time_policy = time_policy

    @property
    def schema(self) -> dict:
        return copy.deepcopy(SCHEMA)

    # -- step 1: hash recomputation ----------------------------------------

    def _check_hash(self, record) -> str | None:
        integrity = record["integrity"]
        try:
            declared_alg, _ = parse_prefixed_hash(integrity["hash"])
        except ValueError as exc:
            return f"integrity.hash is malformed: {exc}"
        if declared_alg != integrity["hash_alg"]:
            return (
                f"hash prefix {declared_alg!r} disagrees with "
                f"integrity.hash_alg {integrity['hash_alg']!r}"
            )
        try:
            recomputed = record_digest(record, declared_alg)
        except (ValueError, TypeError) as exc:
            return f"record cannot be canonicalized: {exc}"
        if not constant_time_equal(recomputed, integrity["hash"]):
            return "recomputed hash differs from integrity.hash (content altered after signing)"
        return None

    # -- step 2: signature verification -------------------------------------

    def _check_signature(self, record, key: KeyAuthorityRecord) -> str | None:
        integrity = record["integrity"]
        try:
            signature = b64decode(integrity["signature"])
        except (ValueError, Base64Error):
            return "integrity.signature is not valid base64"
        if not verify_signature(integrity["sig_alg"], key.public_key,
                                integrity["hash"].encode("utf-8"), signature):
            return "signature does not verify under the declared key and algorithm"
        return None

    def _authority_problem(self, key, key_id, algorithm, identity, timestamp, as_of=None) -> str | None:
        if key.key_id != key_id or key.sig_alg != algorithm:
            return "resolved key identifier or algorithm differs from the record"
        if not self.key_directory.is_authorized(key, identity, timestamp):
            return "key was not authorized for agent or principal at the record timestamp"
        if as_of is not None and not self.key_directory.is_authorized(key, identity, as_of.isoformat()):
            return "key is outside the receiver's current authorization window"
        return None

    # -- step 5: reasoning-trace chain ----------------------------------------

    def _check_trace(self, record) -> tuple[str | None, int | None]:
        trace = record.get("reasoning_trace")
        if trace is None:
            return None, None
        ok, first_bad = verify_trace(trace, record["integrity"]["hash_alg"])
        if not ok:
            if first_bad is None:
                return "reasoning_trace is empty; a committed trace must have at least one segment", None
            return f"segment chain diverges at ordinal {first_bad}", first_bad
        return None, None

    # -- step 6: optional bindings ---------------------------------------------

    def _check_bindings(self, record, *, check_policy_card: bool, as_of=None) -> str | None:
        principal = record.get("principal", {})
        psig = principal.get("signature")
        if psig is not None:
            key_rec = self.key_directory.resolve(psig["key_id"])
            if key_rec is None:
                return f"principal.signature key_id {psig['key_id']!r} cannot be resolved"
            problem = self._authority_problem(key_rec, psig["key_id"], psig["sig_alg"],
                                              principal["id"], record["timestamp"], as_of)
            if problem:
                return problem
            # Conformance decision: the principal signs the canonical form of
            # the action they authorized (ARP-0002 step 6: "verify
            # principal.signature over the authorized action").
            message = canonicalize(record["action"]).encode("utf-8")
            try:
                signature = b64decode(psig["signature"])
            except (ValueError, Base64Error):
                return "principal.signature is not valid base64"
            if not verify_signature(psig["sig_alg"], key_rec.public_key, message, signature):
                return "principal.signature does not verify over the authorized action"
        digest = record.get("policy_card_digest")
        if check_policy_card and digest is not None and self.policy_card is not None:
            algorithm, _ = parse_prefixed_hash(digest)
            if not constant_time_equal(digest, prefixed_digest(algorithm, self.policy_card)):
                return "policy_card_digest differs from the held policy"
        return None

    # -- the pipeline -----------------------------------------------------------

    def verify_and_decide(self, record: dict, policy: TrustPolicy, *,
                          revealed_segments: Mapping[int, bytes] | None = None
                          ) -> tuple[VerificationResult, Tier2Decision | None]:
        """Evaluate one snapshot, applying the consumer policy only after integrity passes."""
        snapshot = copy.deepcopy(record)
        result = self.verify(snapshot, revealed_segments=revealed_segments)
        if not result.ok:
            return result, None
        return result, policy.decide(snapshot, tier1_ok=result.ok,
                                     scheme_recognized=result.scheme_recognized)

    def claim_once(self, record: dict, policy: TrustPolicy, *, receiver_id: str,
                   database: str | Path) -> tuple[VerificationResult, Tier2Decision | None]:
        """Claim one accepted delivery in durable receiver-owned state, before any dispatch."""
        if self.time_policy is None:
            raise ValueError("claim_once requires an explicit receiver time policy")
        if not isinstance(receiver_id, str) or not receiver_id.strip():
            raise ValueError("a stable receiver identity is required")
        if not str(database) or str(database) == ":memory:":
            raise ValueError("a persistent SQLite file is required")
        snapshot = copy.deepcopy(record)
        result, decision = self.verify_and_decide(snapshot, policy)
        if not result.ok or decision.decision != "accept":
            return result, decision
        if snapshot["outcome"] != "normal":
            return result, Tier2Decision("refuse", grounds=["only a normal proposal can be claimed"])
        # All processes serving this receiver must share the same durable database.
        # A crash after commit leaves the claim in place for manual reconciliation.
        try:
            with closing(sqlite3.connect(Path(database))) as connection, connection:
                connection.execute("PRAGMA synchronous = FULL")
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS claims (receiver TEXT NOT NULL, agent TEXT NOT NULL, "
                    "record_id TEXT NOT NULL, digest TEXT NOT NULL, PRIMARY KEY (receiver, agent, record_id))"
                )
                inserted = connection.execute(
                    "INSERT INTO claims VALUES (?, ?, ?, ?) ON CONFLICT(receiver, agent, record_id) DO NOTHING",
                    (receiver_id, result.verified_agent_id, snapshot["record_id"].lower(), snapshot["integrity"]["hash"]),
                ).rowcount
        except sqlite3.Error:
            return result, Tier2Decision("defer", grounds=["receiver could not persist the delivery claim"])
        if inserted != 1:
            return result, Tier2Decision("refuse", grounds=["receiver already claimed this record identifier"])
        return result, decision

    def verify(self, record: dict, *,
               revealed_segments: Mapping[int, bytes] | None = None) -> VerificationResult:
        """Verify archived evidence, optionally including disclosed segment bytes."""
        return self._verify(record, held_entry=False, reveals=revealed_segments)

    def _verify_held(self, record: dict) -> VerificationResult:
        # The enclosing Ledger checks ordered links in one snapshot. A current
        # policy card or current record's disclosures do not apply to its history.
        return self._verify(record, held_entry=True, reveals=None)

    def _verify(self, record: dict, *, held_entry: bool, reveals) -> VerificationResult:
        completed: list[int] = []

        def fail(step, reason):
            return VerificationResult(ok=False, failure=StepFailure(step, reason),
                                      completed_steps=completed)

        for number, check in ((0, record_error), (1, self._check_hash)):
            problem = check(record)
            if problem:
                return fail(number, problem)
            completed.append(number)

        integrity = record["integrity"]
        as_of = None
        try:
            key = self.key_directory.resolve(integrity["key_id"])
            if key is None:
                return fail(3, "signing key cannot be resolved")
            problem = self._check_signature(record, key)
            if problem:
                return fail(2, problem)
            completed.append(2)
            if not held_entry and self.time_policy is not None:
                as_of = self.time_policy.snapshot()
                problem = self.time_policy.problem(record["timestamp"], as_of)
                if problem:
                    return fail(3, problem)
            problem = self._authority_problem(key, integrity["key_id"], integrity["sig_alg"],
                                              record["agent"]["id"], record["timestamp"], as_of)
        except (ArpError, OSError, ValueError, OverflowError) as exc:
            return fail(3, f"key authority unavailable or invalid: {exc}")
        if problem:
            return fail(3, problem)
        completed.append(3)

        predecessor = record.get("prev_record")
        chain_verified = None
        if not held_entry and self.chain is None and predecessor is not None:
            return fail(4, "a linked record requires its held chain")
        if not held_entry and self.chain is not None:
            try:
                problem = self.chain.find_gap(predecessor, integrity["hash"], check_held=self._verify_held)
            except (ArpError, OSError, ValueError) as exc:
                return fail(4, f"held chain unavailable or invalid: {exc}")
            if problem:
                return fail(4, problem)
            completed.append(4)
            chain_verified = True

        scheme_recognized = None
        trace_intact = None
        divergence = None
        if record.get("reasoning_trace") is not None:
            scheme = record["segmentation"]["scheme"]
            scheme_recognized = (scheme in SCHEME_REGISTRY and
                                 SCHEME_REGISTRY[scheme]["scheme_version"] == record["segmentation"]["scheme_version"])
            problem, divergence = self._check_trace(record)
            if problem is not None:
                return VerificationResult(
                    ok=False, failure=StepFailure(5, problem),
                    completed_steps=completed, scheme_recognized=scheme_recognized,
                    trace_divergence_ordinal=divergence,
                )
            trace_intact = True

        verified_ordinals = []
        if reveals is not None:
            if not isinstance(reveals, Mapping) or any(type(i) is not int for i in reveals):
                return fail(5, "revealed segments must map integer ordinals to raw bytes")
            trace = record.get("reasoning_trace", [])
            for ordinal, raw in sorted(reveals.items()):
                if not 0 <= ordinal < len(trace) or not isinstance(raw, bytes):
                    return fail(5, f"invalid disclosed ordinal or byte content at {ordinal}")
                if prefixed_digest(integrity["hash_alg"], raw) != trace[ordinal]["content_digest"]:
                    return VerificationResult(ok=False, failure=StepFailure(5, "revealed segment digest differs"),
                                              completed_steps=completed, trace_intact=trace_intact,
                                              trace_divergence_ordinal=ordinal,
                                              verified_segment_ordinals=verified_ordinals)
                verified_ordinals.append(ordinal)
        if trace_intact:
            completed.append(5)

        try:
            problem = self._check_bindings(record, check_policy_card=not held_entry, as_of=as_of)
        except (ArpError, OSError, ValueError, OverflowError) as exc:
            problem = f"optional binding unavailable or invalid: {exc}"
        if problem is not None:
            return VerificationResult(ok=False, failure=StepFailure(6, problem),
                                      completed_steps=completed)
        completed.append(6)

        return VerificationResult(
            ok=True,
            verified_agent_id=record["agent"]["id"],
            verified_principal=record["principal"]["id"] if record["principal"].get("signature") else None,
            policy_card_verified=True if not held_entry and self.policy_card is not None and record.get("policy_card_digest") else None,
            chain_continuity_verified=chain_verified,
            trace_intact=trace_intact,
            verified_segment_ordinals=verified_ordinals,
            receiver_time_screen_passed=True if as_of is not None else None,
            scheme_recognized=scheme_recognized,
            completed_steps=completed,
        )
