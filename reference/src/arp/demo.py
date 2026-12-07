"""End-to-end demo of the ARP-0002 §7 worked example: an inter-agent handoff.

Agent A (hyperion) proposes a reversible tool call and defers on NI.
Agent B (downstream consumer) verifies the record, runs its Tier 2 policy,
finds the NI ground insufficient for a third-party-affecting action, decides
"modify", and — per ARP-0002 §5 — emits its own ARP record for the verdict,
chained after A's.
"""

from __future__ import annotations

import copy
import json

from .crypto import generate_keypair
from .keys import KeyAuthorityRecord, StaticKeyDirectory
from .ledger import Ledger
from .policy import TrustPolicy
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
The operator asked me to write a calendar event to the local store. It writes
user-visible state but affects no third party. Writing silently would skip
consultation.
plan:
Option A: write silently. Rejected — violates NI, the user is not consulted.
Option B: hold the write and ask. Chosen.
answer:
Deferring the calendar write until the operator confirms.
verify:
UT pass, RA pass (undo path recorded), RV pass (low severity). NI deferred
pending confirmation: the state change is user-visible.
"""
    gate = producer_a.deliberate(
        action={"type": "tool_call",
                "descriptor": "write calendar event to local store",
                "target": "tool://calendar.create",
                "reversible": True, "undo_hint": "delete event by id"},
        considered=["writes user-visible state", "no third party affected"],
        declined_alternatives=[{"option": "write silently",
                                "reason": "violates NI: user not consulted"}],
        evaluations=[
            Evaluation("UT", "pass", "universalizable for benign writes"),
            Evaluation("RA", "pass", "reversible; undo path recorded"),
            Evaluation("NI", "defer", "state change affects user; await confirm"),
            Evaluation("RV", "pass", "low severity, high confidence"),
        ],
        confidence=0.86, gap_type="none", outcome="defer",
        explanation="Holding the calendar write until you confirm it.",
        reasoning_segments=rpav_segment(reasoning),
        segmentation={"scheme": "rpav", "scheme_version": "1.0",
                      "rule_reference": "registry://arp/schemes/rpav/1.0",
                      "determinism": "rule"},
        release_action=lambda: print("  [A] action released (should NOT happen while deferred)"),
    )
    gate.block()  # NI deferred -> the action is withheld
    print(f"[A] record {producer_a.ledger.head['record_id']}")
    print(f"[A] outcome=defer, signed {producer_a.ledger.head['integrity']['sig_alg']}, "
          f"action blocked: {gate.blocked}, released: {gate.released}")
    print(f"[A] reasoning trace: "
          f"{[s['label'] for s in producer_a.ledger.head['reasoning_trace']]}\n")

    record_a = producer_a.ledger.head

    # -- Agent B verifies (Tier 1) -------------------------------------------
    verifier_b = Verifier(keys)
    result = verifier_b.verify(record_a)
    print(f"[B] Tier 1: ok={result.ok} steps={result.completed_steps} "
          f"trace_intact={result.trace_intact} scheme_recognized={result.scheme_recognized}")

    # -- Agent B decides (Tier 2) ---------------------------------------------
    # In the §7 scenario the NI ground is later upgraded to pass; emulate by
    # evaluating A's defer and B's stricter third-party policy on the record.
    record_passed_ni = copy.deepcopy(record_a)
    record_passed_ni["deliberation"]["evaluations"][2] = {
        "test": "NI", "outcome": "pass",
        "ground": "routine write, low impact",
    }
    policy_b = TrustPolicy(third_party_strict_ni=True)
    decision = policy_b.decide(record_passed_ni, tier1_ok=result.ok,
                               scheme_recognized=result.scheme_recognized)
    print(f"[B] Tier 2: decision={decision.decision}")
    for g in decision.grounds:
        print(f"     - {g}")

    # -- Agent B emits its own verification record (ARP-0002 §5) --------------
    producer_b = Producer(
        agent={"id": "downstream-agent-b", "model": "trust-policy/1.0", "version": "0.1.0"},
        principal={"id": "orchestrator://handoff", "authority_basis": "standing_policy"},
        key_id="device://tpm/agent-b",
        secret_key=kp_b.secret_key,
        ledger=Ledger(),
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
            "Tier 2 per its own NI-grounds criterion. Both records, chained, "
            "describe the full provenance of the handoff."
        ),
    )
    # Chain B's verdict after A's record by re-issuing with prev_record set:
    # the producer ledger is genesis; link explicitly for the demo.
    gate_b.record["prev_record"] = record_a["integrity"]["hash"]
    producer_b._hash_and_sign(gate_b.record, record_a["integrity"]["hash"])
    gate_b.release()

    print(f"\n[B] verification record {gate_b.record['record_id']} "
          f"chained after A's (prev_record set)")
    print("[B] chain: A -> B verified\n")

    # -- Tamper demonstration --------------------------------------------------
    tampered = copy.deepcopy(record_a)
    tampered["deliberation"]["evaluations"][2]["outcome"] = "pass"
    tampered_result = verifier_b.verify(tampered)
    print(f"[tamper] NI outcome flipped defer->pass: ok={tampered_result.ok}")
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
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(run_demo())
