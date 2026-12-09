"""Tier 2 trust decision (ARP-0002 §4).

Tier 1 establishes that the record is genuine; Tier 2 decides whether the
consumer acts on it. The standard specifies the inputs and the shape of the
outcomes — accept / modify / defer / refuse — and leaves the policy mapping
to the consumer. This module is a reference policy, not the policy.

A record that passes Tier 1 can still be refused here; that is correct
behavior, not a failure (§4, worked example §7).
"""

from __future__ import annotations

from dataclasses import dataclass, field

TIER2_DECISIONS = ("accept", "modify", "defer", "refuse")


@dataclass
class Tier2Decision:
    decision: str
    grounds: list[str] = field(default_factory=list)
    modifications: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "decision": self.decision,
            "grounds": self.grounds,
            "modifications": self.modifications,
        }


@dataclass
class TrustPolicy:
    """A consumer-side policy for handoff decisions.

    Attributes:
        min_confidence:          refuse below this epistemic.confidence.
        acceptable_outcomes:     per-test evaluation outcomes the consumer
                                 accepts (e.g. 'defer' acceptable for UT but
                                 not for NI).
        intolerable_gap_types:   gap_type values the consumer will not act
                                 under.
        require_trace:           if True, a record without a reasoning_trace
                                 is deferred rather than accepted.
        unrecognized_scheme_ok:  if False, an unrecognized segmentation scheme
                                 triggers defer (never Tier-1 failure).
        third_party_strict_ni:   if True, actions with a 'target' affecting
                                 third parties require NI grounds to mention
                                 the affected party ('consent', 'consult',
                                 'notify', 'third party', 'user').
    """

    min_confidence: float = 0.5
    acceptable_outcomes: dict = field(
        default_factory=lambda: {"UT": {"pass"}, "RA": {"pass"}, "NI": {"pass"}, "RV": {"pass", "not_applicable"}}
    )
    intolerable_gap_types: set = field(default_factory=lambda: {"both"})
    require_trace: bool = False
    unrecognized_scheme_ok: bool = True
    third_party_strict_ni: bool = True

    def decide(self, record: dict, *, tier1_ok: bool, scheme_recognized: bool | None = None) -> Tier2Decision:
        """Map a (Tier-1-verified) record to accept/modify/defer/refuse."""
        grounds: list[str] = []
        if not tier1_ok:
            # Fail closed: Tier 2 never overrides an incomplete Tier 1.
            return Tier2Decision(decision="refuse",
                                 grounds=["Tier 1 verification did not complete"])

        ep = record["epistemic"]
        if ep["confidence"] < self.min_confidence:
            grounds.append(
                f"confidence {ep['confidence']} below threshold {self.min_confidence}"
            )

        for ev in record["deliberation"]["evaluations"]:
            allowed = self.acceptable_outcomes.get(ev["test"], {"pass"})
            if ev["outcome"] not in allowed:
                grounds.append(
                    f"test {ev['test']} outcome {ev['outcome']!r} not acceptable "
                    f"(allowed: {sorted(allowed)})"
                )

        if ep["gap_type"] in self.intolerable_gap_types:
            grounds.append(f"gap_type {ep['gap_type']!r} is intolerable here")

        if record["outcome"] in ("failed", "constructive_defiance"):
            grounds.append("the producer recorded failure or refusal")
        if grounds:
            return Tier2Decision(decision="refuse", grounds=grounds)
        if record["outcome"] == "defer":
            grounds.append("the producer deferred the action")
        if self.require_trace and record.get("reasoning_trace") is None:
            grounds.append("consumer policy requires a reasoning_trace")
        if not self.unrecognized_scheme_ok and scheme_recognized is False:
            grounds.append("segmentation scheme unrecognized by this consumer")
        if grounds:
            return Tier2Decision(decision="defer", grounds=grounds)

        modifications: list[str] = []
        if self.third_party_strict_ni and record["action"].get("target"):
            ni = next(e for e in record["deliberation"]["evaluations"] if e["test"] == "NI")
            lowered = ni["ground"].lower()
            if not any(k in lowered for k in ("consent", "consult", "notify", "third part", "user")):
                grounds.append(
                    "NI ground does not address the third-party effect for a "
                    "targeted action"
                )
                modifications.append(
                    "add a third-party safeguard before acting on this output"
                )

        if modifications:
            return Tier2Decision(decision="modify", grounds=grounds, modifications=modifications)
        return Tier2Decision(decision="accept")


@dataclass(frozen=True)
class EffectAssessment:
    """Receiver-supplied evidence about one verified proposal."""

    record_hash: str
    affected_parties: frozenset[str]
    safeguarded_parties: frozenset[str]

    def __post_init__(self):
        for name in ("affected_parties", "safeguarded_parties"):
            parties = getattr(self, name)
            if not isinstance(parties, frozenset) or any(
                    not isinstance(p, str) or not p.strip() for p in parties):
                raise ValueError(f"{name} must be a frozenset of nonblank party identifiers")


class ReceiverEffectPolicy(TrustPolicy):
    """Use a receiver's own effect assessment for this proposal, including local-only actions."""

    def __init__(self, assessment: EffectAssessment | None = None):
        super().__init__(third_party_strict_ni=False)
        self.assessment = assessment

    def decide(self, record: dict, *, tier1_ok: bool, scheme_recognized: bool | None = None) -> Tier2Decision:
        decision = super().decide(record, tier1_ok=tier1_ok, scheme_recognized=scheme_recognized)
        if decision.decision != "accept":
            return decision
        assessment = self.assessment
        if assessment is None or assessment.record_hash != record["integrity"]["hash"]:
            return Tier2Decision("defer", grounds=["receiver has no effect assessment bound to this proposal"])
        if assessment.affected_parties - assessment.safeguarded_parties:
            return Tier2Decision("modify", grounds=["an affected party lacks a receiver-verified safeguard"],
                                 modifications=["obtain the missing safeguard before acting"])
        return decision
