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
from binascii import Error as Base64Error
from dataclasses import dataclass, field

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
from .keys import KeyAuthorityRecord, KeyDirectory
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

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "failure": self.failure.to_dict() if self.failure else None,
            "verified_agent_id": self.verified_agent_id,
            "verified_principal": self.verified_principal,
            "policy_card_verified": self.policy_card_verified,
            "chain_continuity_verified": self.chain_continuity_verified,
            "trace_intact": self.trace_intact,
            "trace_divergence_ordinal": self.trace_divergence_ordinal,
            "scheme_recognized": self.scheme_recognized,
            "completed_steps": self.completed_steps,
        }


class Verifier:
    """A reference consumer with a trusted key directory and optional held evidence."""

    def __init__(self, key_directory: KeyDirectory, chain: Ledger | None = None,
                 *, policy_card: bytes | None = None):
        self.key_directory = key_directory
        self.chain = chain
        self.policy_card = policy_card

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

    def _authority_problem(self, key, key_id, algorithm, identity, timestamp) -> str | None:
        if key.key_id != key_id or key.sig_alg != algorithm:
            return "resolved key identifier or algorithm differs from the record"
        if not self.key_directory.is_authorized(key, identity, timestamp):
            return "key was not authorized for agent or principal at the record timestamp"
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

    def _check_bindings(self, record) -> str | None:
        principal = record.get("principal", {})
        psig = principal.get("signature")
        if psig is not None:
            key_rec = self.key_directory.resolve(psig["key_id"])
            if key_rec is None:
                return f"principal.signature key_id {psig['key_id']!r} cannot be resolved"
            problem = self._authority_problem(key_rec, psig["key_id"], psig["sig_alg"],
                                              principal["id"], record["timestamp"])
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
        if digest is not None and self.policy_card is not None:
            algorithm, _ = parse_prefixed_hash(digest)
            if not constant_time_equal(digest, prefixed_digest(algorithm, self.policy_card)):
                return "policy_card_digest differs from the held policy"
        return None

    # -- the pipeline -----------------------------------------------------------

    def verify_and_decide(self, record: dict, policy: TrustPolicy) -> tuple[VerificationResult, Tier2Decision | None]:
        """Evaluate one snapshot, applying the consumer policy only after integrity passes."""
        snapshot = copy.deepcopy(record)
        result = self.verify(snapshot)
        if not result.ok:
            return result, None
        return result, policy.decide(snapshot, tier1_ok=result.ok,
                                     scheme_recognized=result.scheme_recognized)

    def verify(self, record: dict) -> VerificationResult:
        """Run Tier 1. First failure halts; see VerificationResult."""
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
        try:
            key = self.key_directory.resolve(integrity["key_id"])
            if key is None:
                return fail(3, "signing key cannot be resolved")
            problem = self._check_signature(record, key)
            if problem:
                return fail(2, problem)
            completed.append(2)
            problem = self._authority_problem(key, integrity["key_id"], integrity["sig_alg"],
                                              record["agent"]["id"], record["timestamp"])
        except (ArpError, OSError, ValueError, OverflowError) as exc:
            return fail(3, f"key authority unavailable or invalid: {exc}")
        if problem:
            return fail(3, problem)
        completed.append(3)

        predecessor = record.get("prev_record")
        chain_verified = None
        if self.chain is None and predecessor is not None:
            return fail(4, "a linked record requires its held chain")
        if self.chain is not None:
            try:
                problem = self.chain.find_gap(predecessor, integrity["hash"])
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
            completed.append(5)
            trace_intact = True

        try:
            problem = self._check_bindings(record)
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
            policy_card_verified=True if self.policy_card is not None and record.get("policy_card_digest") else None,
            chain_continuity_verified=chain_verified,
            trace_intact=trace_intact,
            scheme_recognized=scheme_recognized,
            completed_steps=completed,
        )
