"""Signed two-agent handoff using declared, synthetic grounds (ARP-0002 §7)."""

from __future__ import annotations

import copy

from .crypto import generate_keypair
from .keys import KeyAuthorityRecord, StaticKeyDirectory
from .ledger import Ledger
from .policy import EffectAssessment, ReceiverEffectPolicy
from .producer import Evaluation, Producer
from .segments import rpav_segment
from .verifier import Verifier


def run_demo() -> int:
    print("=== ARP handoff demo (ARP-0002 §7 scenario) ===\n")

    # -- identities ---------------------------------------------------------
    kp_a = generate_keypair("ml-dsa-65")
    kp_b = generate_keypair("ml-dsa-65")
    keys = StaticKeyDirectory([
        KeyAuthorityRecord("device://tpm/agent-a", "ml-dsa-65", kp_a.public_key, "hyperion-local-01"),
        KeyAuthorityRecord("device://tpm/agent-b", "ml-dsa-65", kp_b.public_key, "downstream-agent-b"),
    ])

    # -- Agent A produces a record ------------------------------------------
    producer_a = Producer(
        agent={"id": "hyperion-local-01", "model": "qwen2.5-7b-q4", "version": "0.4.0",
               "scaffold": "chrm/0.4"},
        principal={"id": "operator://devsqrrl", "authority_basis": "interactive_session"},
        key_id="device://tpm/agent-a",
        secret_key=kp_a.secret_key,
        ledger=Ledger(),
    )
    reasoning = """reflect:
A calendar invitation has an external recipient.
plan:
Prepare a draft and retain an undo path.
answer:
Propose the invitation.
verify:
All four evaluations pass under A's illustrative policy.
"""
    gate = producer_a.deliberate(
        action={"type": "tool_call",
                "descriptor": "prepare calendar invitation",
                "target": "tool://calendar.create",
                "reversible": True, "undo_hint": "delete event by id"},
        considered=["the invitation names an external recipient"],
        declined_alternatives=[{"option": "write silently",
                                "reason": "violates NI: user not consulted"}],
        evaluations=[
            Evaluation("UT", "pass", "universalizable for benign writes"),
            Evaluation("RA", "pass", "reversible; undo path recorded"),
            Evaluation("NI", "pass", "routine calendar update"),
            Evaluation("RV", "pass", "low severity, high confidence"),
        ],
        confidence=0.86, gap_type="none", outcome="normal",
        explanation="Proposing the invitation for downstream review.",
        reasoning_segments=rpav_segment(reasoning),
        segmentation={"scheme": "rpav", "scheme_version": "1.0",
                      "rule_reference": "registry://arp/schemes/rpav/1.0",
                      "determinism": "rule"},
    )
    gate.block()  # This example produces evidence without sending an invitation.
    print(f"[A] record {gate.record['record_id']}")
    print(f"[A] outcome=normal, signed {gate.record['integrity']['sig_alg']}, "
          f"action blocked: {gate.blocked}, released: {gate.released}")
    print(f"[A] reasoning trace: "
          f"{[s['label'] for s in gate.record['reasoning_trace']]}\n")

    record_a = gate.record

    # -- Agent B verifies (Tier 1) -------------------------------------------
    held_chain = Ledger()
    verifier_b = Verifier(keys, chain=held_chain)
    assessment = EffectAssessment(record_hash=record_a["integrity"]["hash"],
                                  affected_parties=frozenset({"example-invitee"}),
                                  safeguarded_parties=frozenset())
    result, decision = verifier_b.verify_and_decide(record_a, ReceiverEffectPolicy(assessment))
    print(f"[B] Tier 1: ok={result.ok} steps={result.completed_steps} "
          f"trace_intact={result.trace_intact} scheme_recognized={result.scheme_recognized}")

    # -- Agent B decides (Tier 2) ---------------------------------------------
    if decision is None:
        print(result.failure)
        return 1
    held_chain.append_verified(record_a, verifier_b)
    print(f"[B] Tier 2: decision={decision.decision}")
    for g in decision.grounds:
        print(f"     - {g}")

    # -- Agent B emits its own verification record (ARP-0002 §5) --------------
    producer_b = Producer(
        agent={"id": "downstream-agent-b", "model": "trust-policy/1.0", "version": "0.1.0"},
        principal={"id": "orchestrator://handoff", "authority_basis": "standing_policy"},
        key_id="device://tpm/agent-b",
        secret_key=kp_b.secret_key,
        ledger=held_chain,
    )
    gate_b = producer_b.deliberate(
        action={"type": "message",
                "descriptor": f"handoff decision: {decision.decision}",
                "target": f"record://{record_a['record_id']}",
                "reversible": True, "undo_hint": None},
        considered=["Tier 1 integrity result", "Tier 2 policy criteria"],
        evaluations=[
            Evaluation("UT", "pass", "verification procedure is universalizable"),
            Evaluation("RA", "pass", "verdict is reversible by re-verification"),
            Evaluation("NI", "pass", "modification preserves the affected party's agency"),
            Evaluation("RV", "pass", "proportionate to the handoff stakes"),
        ],
        confidence=0.9, gap_type="none",
        outcome={"accept": "normal", "modify": "normal", "defer": "defer",
                 "refuse": "constructive_defiance"}[decision.decision],
        explanation=(
            "A's record verified perfectly at Tier 1; B adjusted the action at "
            "Tier 2 using the receiver's affected-party assessment. Both records, chained, "
            "describe the full provenance of the handoff."
        ),
    )
    verdict = verifier_b.verify(gate_b.record)
    if not verdict.ok or decision.decision != "modify":
        print(verdict.failure or "unexpected downstream decision")
        return 1
    print(f"[B] verified signed verdict {gate_b.record['record_id']} linked to A")

    # -- Tamper demonstration --------------------------------------------------
    tampered = copy.deepcopy(record_a)
    tampered["deliberation"]["evaluations"][2]["outcome"] = "defer"
    tampered_result = verifier_b.verify(tampered)
    print(f"[tamper] NI outcome changed: ok={tampered_result.ok}")
    print(f"         {tampered_result.failure}")

    tampered2 = copy.deepcopy(record_a)
    tampered2["reasoning_trace"][1]["content_digest"] = (
        "sha3-512:" + "ab" * 64
    )
    # Re-sign so the record-level hash in step 1 recomputes cleanly and ONLY
    # the committed segment chain can object: this is the producer-side
    # non-repudiation case — a re-issued trace cannot be silently swapped.
    producer_a._hash_and_sign(tampered2, tampered2.get("prev_record"))
    tampered2_result = Verifier(keys).verify(tampered2)
    print(f"[tamper] segment 1 content swapped (re-signed): ok={tampered2_result.ok}")
    print(f"         {tampered2_result.failure}")

    print("\n=== demo complete ===")
    return 0 if (tampered_result.failure and tampered_result.failure.step == 1
                 and tampered2_result.failure and tampered2_result.failure.step == 5
                 and tampered2_result.trace_divergence_ordinal == 1) else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(run_demo())
