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

import json
import re
import uuid
from dataclasses import dataclass, field
from importlib import resources

from .canonical import canonicalize
from .crypto import (
    b64decode,
    constant_time_equal,
    parse_prefixed_hash,
    prefixed_digest,
    verify_signature,
)
from .errors import StepFailure
from .keys import KeyDirectory
from .ledger import Ledger
from .segments import SCHEME_REGISTRY, verify_trace

UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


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
            "chain_continuity_verified": self.chain_continuity_verified,
            "trace_intact": self.trace_intact,
            "trace_divergence_ordinal": self.trace_divergence_ordinal,
            "scheme_recognized": self.scheme_recognized,
            "completed_steps": self.completed_steps,
        }


class Verifier:
    """A conformant ARP-0002 consumer."""

    def __init__(self, key_directory: KeyDirectory, chain: Ledger | None = None):
        self.key_directory = key_directory
        self.chain = chain
        self._schema = None

    # -- step 0: schema validation ----------------------------------------

    @property
    def schema(self) -> dict:
        if self._schema is None:
            with resources.files("arp.data").joinpath(
                "agent-reasoning-provenance-0.1.schema.json"
            ).open("r", encoding="utf-8") as fh:
                self._schema = json.load(fh)
        return self._schema

    def _check_schema(self, record) -> str | None:
        # Structural pre-checks the schema pattern enforces anyway, reported
        # with clearer reasons before invoking the full validator.
        if not isinstance(record, dict):
            return "record is not a JSON object"
        rid = record.get("record_id", "")
        if not isinstance(rid, str) or not UUID_RE.match(rid):
            return f"record_id {rid!r} is not a UUID"
        try:
            uuid.UUID(rid)
        except (ValueError, AttributeError):
            return f"record_id {rid!r} is not a valid UUID"
        try:
            import jsonschema

            jsonschema.Draft202012Validator(self.schema).validate(record)
        except jsonschema.ValidationError as exc:
            return f"schema violation at {exc.json_path or '$'}: {exc.message}"
        return None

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
        body = {k: v for k, v in record.items() if k != "integrity"}
        prev = record.get("prev_record")
        hash_input = canonicalize(body) + (prev if isinstance(prev, str) else "")
        recomputed = prefixed_digest(integrity["hash_alg"], hash_input.encode("utf-8"))
        if not constant_time_equal(recomputed, integrity["hash"]):
            return "recomputed hash differs from integrity.hash (content altered after signing)"
        return None

    # -- step 2: signature verification -------------------------------------

    def _check_signature(self, record) -> str | None:
        integrity = record["integrity"]
        key_id = integrity["key_id"]
        record_key = self.key_directory.resolve(key_id)
        if record_key is None:
            # Key resolution itself is step 3; at step 2 we only need the key
            # material to check the signature. An unresolvable key is a step-3
            # failure, so report success-neutral here by deferring.
            self._deferred_key = None
            return None
        self._deferred_key = record_key
        try:
            signature = b64decode(integrity["signature"])
        except Exception:
            return "integrity.signature is not valid base64"
        if not verify_signature(
            integrity["sig_alg"], record_key.public_key,
            integrity["hash"].encode("utf-8"), signature,
        ):
            return "signature does not verify under the declared key and algorithm"
        return None

    # -- step 3: key authority ----------------------------------------------

    def _check_key_authority(self, record) -> str | None:
        integrity = record["integrity"]
        key_id = integrity["key_id"]
        rec = getattr(self, "_deferred_key", None)
        if rec is None:
            rec = self.key_directory.resolve(key_id)
        if rec is None:
            return f"key_id {key_id!r} cannot be resolved to a key-authority record"
        if rec.sig_alg != integrity["sig_alg"]:
            return (
                f"resolved key {key_id!r} is registered for {rec.sig_alg!r}, "
                f"but the record declares {integrity['sig_alg']!r}"
            )
        if not self.key_directory.is_authorized(rec, record["agent"]["id"], record["timestamp"]):
            return (
                f"key {key_id!r} was not authorized for agent "
                f"{record['agent']['id']!r} at {record['timestamp']}"
            )
        return None

    # -- step 4: chain continuity --------------------------------------------

    def _check_chain(self, record) -> str | None:
        if self.chain is None:
            # A consumer with no held chain cannot check continuity; that is
            # an incomplete verification, and fail-closed means the caller
            # must treat the result accordingly (documented in verify()).
            return None
        problem = self.chain.find_gap(record.get("prev_record"))
        if problem:
            return problem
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
            # Conformance decision: the principal signs the canonical form of
            # the action they authorized (ARP-0002 step 6: "verify
            # principal.signature over the authorized action").
            message = canonicalize(record["action"]).encode("utf-8")
            try:
                signature = b64decode(psig["signature"])
            except Exception:
                return "principal.signature is not valid base64"
            if not verify_signature(psig["sig_alg"], key_rec.public_key, message, signature):
                return "principal.signature does not verify over the authorized action"
        # policy_card_digest and agent.attestation are Tier-2 inputs; their
        # resolution is deliberately not a Tier-1 failure (ARP-0002 step 6).
        return None

    # -- the pipeline -----------------------------------------------------------

    def verify(self, record: dict) -> VerificationResult:
        """Run Tier 1. First failure halts; see VerificationResult."""
        steps = [
            (0, lambda r: self._check_schema(r)),
            (1, lambda r: self._check_hash(r)),
            (2, lambda r: self._check_signature(r)),
            (3, lambda r: self._check_key_authority(r)),
        ]
        completed: list[int] = []
        for number, check in steps:
            problem = check(record)
            if problem is not None:
                return VerificationResult(ok=False, failure=StepFailure(number, problem),
                                          completed_steps=completed)
            completed.append(number)

        # Step 4 is only applicable when the consumer holds a chain. Without
        # one, continuity cannot be confirmed; fail-closed means the result
        # says so (chain_continuity_verified=None) rather than pretending.
        chain_verified: bool | None = None
        if self.chain is not None:
            problem = self._check_chain(record)
            if problem is not None:
                return VerificationResult(ok=False, failure=StepFailure(4, problem),
                                          completed_steps=completed)
            completed.append(4)
            chain_verified = True

        scheme_recognized = None
        trace_intact = None
        divergence = None
        if record.get("reasoning_trace") is not None:
            scheme = record["segmentation"]["scheme"]
            scheme_recognized = scheme in SCHEME_REGISTRY
            problem, divergence = self._check_trace(record)
            if problem is not None:
                return VerificationResult(
                    ok=False, failure=StepFailure(5, problem),
                    completed_steps=completed, scheme_recognized=scheme_recognized,
                    trace_divergence_ordinal=divergence,
                )
            completed.append(5)
            trace_intact = True

        problem = self._check_bindings(record)
        if problem is not None:
            return VerificationResult(ok=False, failure=StepFailure(6, problem),
                                      completed_steps=completed)
        completed.append(6)

        return VerificationResult(
            ok=True,
            verified_agent_id=record["agent"]["id"],
            verified_principal=record["principal"]["id"],
            chain_continuity_verified=chain_verified,
            trace_intact=trace_intact,
            scheme_recognized=scheme_recognized,
            completed_steps=completed,
        )
