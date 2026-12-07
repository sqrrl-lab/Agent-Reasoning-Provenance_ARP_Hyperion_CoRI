"""ARP error hierarchy.

Implements the ARP-0002 failure semantics: fail closed, fail loud, first
failure halts. Every Tier 1 step failure raises a StepFailure carrying the
step number, the step name, and the reason. The verifier never raises for an
ordinary verification failure — it returns a VerificationResult — but the
producer and the schema gates raise these.
"""

from __future__ import annotations

from typing import ClassVar


class ArpError(Exception):
    """Base class for all ARP reference-implementation errors."""


class ConformanceError(ArpError):
    """A record or input violates a conformance rule that the schema cannot
    enforce (e.g. not exactly one evaluation per four-test)."""


class UnsupportedAlgorithmError(ArpError):
    """The record or request names an algorithm this implementation does not
    support (e.g. slh-dsa-sha2-128s, for which no backend is bundled)."""


class KeyResolutionError(ArpError):
    """integrity.key_id could not be resolved to a key-authority record."""


class StepFailure:
    """The loud, structured report of a failed Tier 1 step.

    ARP-0002 §2: every failure is reported with the step at which it occurred
    and the reason. Silent failure is itself non-conformant, so this object is
    always populated when verification does not succeed.
    """

    __slots__ = ("reason", "step", "step_name")

    #: Human-readable names for the seven Tier 1 pipeline steps (ARP-0002 §3.1).
    STEP_NAMES: ClassVar[dict[int, str]] = {
        0: "schema_validation",
        1: "hash_recomputation",
        2: "signature_verification",
        3: "key_authority",
        4: "chain_continuity",
        5: "reasoning_trace_chain",
        6: "optional_bindings",
    }

    def __init__(self, step: int, reason: str) -> None:
        if step not in self.STEP_NAMES:
            raise ValueError(f"unknown Tier 1 step number: {step}")
        self.step = step
        self.step_name = self.STEP_NAMES[step]
        self.reason = reason

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"StepFailure(step={self.step} {self.step_name!r}: {self.reason})"

    def __str__(self) -> str:
        return f"Tier 1 step {self.step} ({self.step_name}) failed: {self.reason}"

    def to_dict(self) -> dict:
        return {"step": self.step, "step_name": self.step_name, "reason": self.reason}
