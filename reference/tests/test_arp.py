"""Conformance tests for the ARP reference implementation.

Run:  python -m unittest discover -s tests -v   (from the reference/ directory)

Covers ARP-0001 producer conformance, ARP-0002 Tier 1 steps 0-6, the failure
semantics (fail closed / fail loud / first failure halts), chain continuity,
reasoning-trace divergence localization, and Tier 2 decisions.
"""

from __future__ import annotations

import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from arp import (
    ConformanceError,
    Evaluation,
    KeyAuthorityRecord,
    Ledger,
    Producer,
    Segment,
    StaticKeyDirectory,
    TrustPolicy,
    Verifier,
    canonicalize,
    generate_keypair,
    rpav_segment,
)


def make_world():
    kp_a = generate_keypair("ml-dsa-65")
    kp_b = generate_keypair("ml-dsa-65")
    keys = StaticKeyDirectory([
        KeyAuthorityRecord("key://a", "ml-dsa-65", kp_a.public_key, "agent-a"),
        KeyAuthorityRecord("key://b", "ml-dsa-65", kp_b.public_key, "agent-b"),
        KeyAuthorityRecord("key://evildoer", "ml-dsa-65", kp_b.public_key, "agent-b"),
    ])
    producer = Producer(
        agent={"id": "agent-a", "model": "m1", "version": "1.0"},
        principal={"id": "op://p", "authority_basis": "interactive_session"},
        key_id="key://a", secret_key=kp_a.secret_key,
    )
    kp = {"a": kp_a, "b": kp_b}
    return producer, keys, kp


def deliberation_kwargs(**overrides):
    base = {
        "action": {"type": "tool_call", "descriptor": "write file", "reversible": True,
                "undo_hint": "delete file"},
        "evaluations": [
            Evaluation("UT", "pass", "universalizable"),
            Evaluation("RA", "pass", "reversible"),
            Evaluation("NI", "pass", "no third party affected"),
            Evaluation("RV", "pass", "low severity"),
        ],
        "confidence": 0.9, "gap_type": "none", "outcome": "normal",
        "explanation": "proceeding",
    }
    base.update(overrides)
    return base


class TestProducerConformance(unittest.TestCase):
    def setUp(self):
        self.producer, self.keys, self.kp = make_world()

    def test_exactly_four_evaluations_enforced(self):
        with self.assertRaises(ConformanceError):
            self.producer.deliberate(**deliberation_kwargs(evaluations=[
                Evaluation("UT", "pass", "g"), Evaluation("RA", "pass", "g"),
                Evaluation("NI", "pass", "g"),
            ]))
        with self.assertRaises(ConformanceError):
            self.producer.deliberate(**deliberation_kwargs(evaluations=[
                Evaluation("UT", "pass", "g"), Evaluation("UT", "pass", "g2"),
                Evaluation("RA", "pass", "g"), Evaluation("NI", "pass", "g"),
            ]))

    def test_ground_mandatory(self):
        with self.assertRaises(ConformanceError):
            self.producer.deliberate(**deliberation_kwargs(evaluations=[
                Evaluation("UT", "pass", "g"), Evaluation("RA", "pass", "g"),
                Evaluation("NI", "pass", "  "), Evaluation("RV", "pass", "g"),
            ]))

    def test_roundtrip_verifies(self):
        gate = self.producer.deliberate(**deliberation_kwargs())
        result = Verifier(self.keys).verify(gate.record)
        self.assertTrue(result.ok, result.failure)
        # step 4 skipped: no held chain; the result says so instead of
        # claiming continuity it did not check (fail closed).
        self.assertEqual(result.completed_steps, [0, 1, 2, 3, 6])
        self.assertIsNone(result.chain_continuity_verified)

    def test_write_ahead_sign_then_act(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.producer.ledger = Ledger(Path(work.name) / "records.jsonl")
        released: list[bool] = []
        gate = self.producer.deliberate(
            **deliberation_kwargs(release_action=lambda: released.append(True)))
        # the record is already durable before release
        self.assertEqual(len(self.producer.ledger), 1)
        self.assertFalse(released)
        gate.release()
        self.assertEqual(released, [True])

    def test_chain_of_records(self):
        g1 = self.producer.deliberate(**deliberation_kwargs())
        g2 = self.producer.deliberate(**deliberation_kwargs(outcome="executed"))
        self.assertIsNone(g1.record.get("prev_record"))
        self.assertEqual(g2.record["prev_record"], g1.record["integrity"]["hash"])
        v = Verifier(self.keys, chain=self.producer.ledger)
        r = v.verify(g2.record)
        self.assertTrue(r.ok, r.failure)
        self.assertTrue(r.chain_continuity_verified)

    def test_genesis_prev_record_null_encodes_per_decision(self):
        gate = self.producer.deliberate(**deliberation_kwargs())
        self.assertNotIn("prev_record", gate.record)
        # recompute hash with prev_record present-as-null vs absent must differ;
        # the producer omits the field at genesis and the verifier mirrors that.
        body = {k: v for k, v in gate.record.items() if k != "integrity"}
        from arp.crypto import prefixed_digest
        h_absent = prefixed_digest("sha3-512", (canonicalize(body) + "").encode())
        body_null = dict(body, prev_record=None)
        h_null = prefixed_digest("sha3-512", (canonicalize(body_null) + "").encode())
        self.assertEqual(gate.record["integrity"]["hash"], h_absent)
        self.assertNotEqual(h_absent, h_null)

    def test_canonicalization_key_order_invariant(self):
        gate = self.producer.deliberate(**deliberation_kwargs())
        body = {k: v for k, v in gate.record.items() if k != "integrity"}
        shuffled = dict(reversed(list(body.items())))
        self.assertEqual(canonicalize(body), canonicalize(shuffled))


class TestVerifierSteps(unittest.TestCase):
    def setUp(self):
        self.producer, self.keys, self.kp = make_world()
        self.gate = self.producer.deliberate(**deliberation_kwargs())
        self.record = self.gate.record
        self.prefix = Ledger()
        self.prefix.append(self.record)

    def test_step0_schema_violation(self):
        bad = copy.deepcopy(self.record)
        bad["unexpected_field"] = 1
        result = Verifier(self.keys).verify(bad)
        self.assertFalse(result.ok)
        self.assertEqual(result.failure.step, 0)
        self.assertIn("schema violation", result.failure.reason)

    def test_step0_bad_uuid(self):
        bad = copy.deepcopy(self.record)
        bad["record_id"] = "not-a-uuid"
        result = Verifier(self.keys).verify(bad)
        self.assertEqual(result.failure.step, 0)

    def test_step1_content_tamper(self):
        bad = copy.deepcopy(self.record)
        bad["explanation"] = "proceeding, trust me"
        result = Verifier(self.keys).verify(bad)
        self.assertFalse(result.ok)
        self.assertEqual(result.failure.step, 1)

    def test_step1_algorithm_prefix_mismatch(self):
        bad = copy.deepcopy(self.record)
        bad["integrity"]["hash"] = "sha-256:" + bad["integrity"]["hash"].split(":")[1][:64]
        result = Verifier(self.keys).verify(bad)
        self.assertFalse(result.ok)
        self.assertEqual(result.failure.step, 1)
        self.assertIn("disagree", result.failure.reason)

    def test_step2_bad_signature(self):
        bad = copy.deepcopy(self.record)
        bad["integrity"]["signature"] = (
            "base64:" + __import__("base64").b64encode(b"\x00" * 3309).decode()
        )
        result = Verifier(self.keys).verify(bad)
        self.assertFalse(result.ok)
        self.assertEqual(result.failure.step, 2)

    def test_step3_unknown_key(self):
        bad = copy.deepcopy(self.record)
        bad["integrity"]["key_id"] = "key://nobody"
        result = Verifier(self.keys).verify(bad)
        self.assertFalse(result.ok)
        self.assertEqual(result.failure.step, 3)
        self.assertIn("cannot be resolved", result.failure.reason)

    def test_step3_wrong_agent_binding(self):
        # Sign with b's key while claiming agent-a: the signature verifies
        # (step 2 passes), so the failure must surface at step 3's agent
        # binding — key://b is authorized for agent-b, not agent-a.
        impostor = Producer(
            agent={"id": "agent-a", "model": "m1", "version": "1.0"},
            principal={"id": "op://p", "authority_basis": "interactive_session"},
            key_id="key://b", secret_key=self.kp["b"].secret_key,
        )
        gate = impostor.deliberate(**deliberation_kwargs())
        result = Verifier(self.keys).verify(gate.record)
        self.assertFalse(result.ok)
        self.assertEqual(result.failure.step, 3)
        self.assertIn("not authorized for agent", result.failure.reason)

    def test_step4_chain_continuity(self):
        other = Producer(
            agent={"id": "agent-a", "model": "m1", "version": "1.0"},
            principal={"id": "op://p", "authority_basis": "interactive_session"},
            key_id="key://a", secret_key=self.kp["a"].secret_key, ledger=Ledger(),
        )
        other.deliberate(**deliberation_kwargs())
        g2 = other.deliberate(**deliberation_kwargs(outcome="executed"))
        v = Verifier(self.keys, chain=other.ledger)
        self.assertTrue(v.verify(g2.record).ok)
        # drop g1: g2 now references an unknown predecessor
        ledger_missing = Ledger()
        with self.assertRaises(ValueError):
            ledger_missing.append(g2.record)
        v2 = Verifier(self.keys, chain=ledger_missing)
        r = v2.verify(g2.record)
        self.assertFalse(r.ok)
        self.assertEqual(r.failure.step, 4)

    def test_step5_trace_divergence_by_ordinal(self):
        reasoning = "reflect:\nthink\nplan:\nchoose\nanswer:\ndo it\nverify:\ncheck"
        gate = self.producer.deliberate(
            **deliberation_kwargs(
                reasoning_segments=rpav_segment(reasoning),
                segmentation={"scheme": "rpav", "scheme_version": "1.0", "determinism": "rule"},
            ))
        self.assertTrue(Verifier(self.keys, chain=self.prefix).verify(gate.record).ok)
        for tampered_ordinal in (0, 1, 2, 3):
            bad = copy.deepcopy(gate.record)
            bad["reasoning_trace"][tampered_ordinal]["content_digest"] = (
                "sha3-512:" + f"{tampered_ordinal:02x}" * 64
            )
            # recompute the record hash+signature so ONLY the segment chain can catch it
            self.producer._hash_and_sign(bad, bad.get("prev_record"))
            result = Verifier(self.keys, chain=self.prefix).verify(bad)
            self.assertFalse(result.ok)
            self.assertEqual(result.failure.step, 5)
            self.assertEqual(result.trace_divergence_ordinal, tampered_ordinal)

    def test_step5_label_not_part_of_chain(self):
        # Spec observation: the §3.4 chain input is
        # Hash(prev || content_digest || ordinal) — the label is NOT chained.
        # A label edit on an otherwise re-signed record therefore passes
        # step 5 (the record-level hash in step 1 still covers it for the
        # original record). Flagged in the debug review.
        reasoning = "reflect:\nr\nplan:\np\nanswer:\na\nverify:\nv"
        gate = self.producer.deliberate(
            **deliberation_kwargs(
                reasoning_segments=rpav_segment(reasoning),
                segmentation={"scheme": "rpav", "scheme_version": "1.0", "determinism": "rule"},
            ))
        bad = copy.deepcopy(gate.record)
        bad["reasoning_trace"][1]["label"] = "forged"
        self.producer._hash_and_sign(bad, bad.get("prev_record"))
        result = Verifier(self.keys, chain=self.prefix).verify(bad)
        self.assertTrue(result.ok, result.failure)

    def test_step5_unknown_scheme_still_tier1_ok(self):
        gate = self.producer.deliberate(
            **deliberation_kwargs(
                reasoning_segments=[Segment("weird", b"content")],
                segmentation={"scheme": "x-acme-frame", "scheme_version": "2.0",
                              "determinism": "committed"},
            ))
        result = Verifier(self.keys, chain=self.prefix).verify(gate.record)
        self.assertTrue(result.ok, result.failure)
        self.assertFalse(result.scheme_recognized)
        self.assertTrue(result.trace_intact)

    def test_step6_principal_signature(self):
        from arp.canonical import canonicalize
        from arp.crypto import b64encode
        from arp.crypto import sign as csig

        action = {"type": "tool_call", "descriptor": "write file", "reversible": True,
                  "undo_hint": "delete file"}
        self.keys.add(KeyAuthorityRecord("key://principal", "ml-dsa-65", self.kp["b"].public_key, "op://p"))
        psig = b64encode(csig("ml-dsa-65", self.kp["b"].secret_key,
                              canonicalize(action).encode()))
        producer = Producer(
            agent={"id": "agent-a", "model": "m1", "version": "1.0"},
            principal={"id": "op://p", "authority_basis": "interactive_session",
                       "signature": {"sig_alg": "ml-dsa-65", "signature": psig,
                                     "key_id": "key://principal"}},
            key_id="key://a", secret_key=self.kp["a"].secret_key,
        )
        gate = producer.deliberate(**deliberation_kwargs())
        self.assertTrue(Verifier(self.keys).verify(gate.record).ok)

        bad = copy.deepcopy(gate.record)
        bad["principal"]["signature"]["signature"] = psig[::-1]
        # re-sign the record so the tampered binding reaches step 6
        producer._hash_and_sign(bad, bad.get("prev_record"))
        result = Verifier(self.keys).verify(bad)
        self.assertFalse(result.ok)
        self.assertEqual(result.failure.step, 6)

    def test_first_failure_halts(self):
        bad = copy.deepcopy(self.record)
        bad["unexpected"] = True           # step 0 fails
        bad["integrity"]["signature"] = "garbage"  # would fail step 2
        result = Verifier(self.keys).verify(bad)
        self.assertEqual(result.failure.step, 0)
        self.assertEqual(result.completed_steps, [])
        self.assertNotIn(2, result.completed_steps)


class TestTier2(unittest.TestCase):
    def setUp(self):
        self.producer, self.keys, self.kp = make_world()

    def test_accept(self):
        gate = self.producer.deliberate(**deliberation_kwargs())
        r = Verifier(self.keys).verify(gate.record)
        d = TrustPolicy().decide(gate.record, tier1_ok=r.ok)
        self.assertEqual(d.decision, "accept")

    def test_refuse_low_confidence(self):
        gate = self.producer.deliberate(**deliberation_kwargs(confidence=0.2))
        d = TrustPolicy(min_confidence=0.8).decide(gate.record, tier1_ok=True)
        self.assertEqual(d.decision, "refuse")

    def test_fail_closed_never_accepts_unverified(self):
        gate = self.producer.deliberate(**deliberation_kwargs())
        d = TrustPolicy().decide(gate.record, tier1_ok=False)
        self.assertEqual(d.decision, "refuse")

    def test_modify_third_party_ni_grounds(self):
        gate = self.producer.deliberate(**deliberation_kwargs(
            action={"type": "actuation", "descriptor": "email client",
                    "target": "mailto://client@example.com", "reversible": False,
                    "undo_hint": None},
            evaluations=[
                Evaluation("UT", "pass", "universalizable"),
                Evaluation("RA", "pass", "documented"),
                Evaluation("NI", "pass", "low impact"),
                Evaluation("RV", "pass", "proportionate"),
            ]))
        d = TrustPolicy(third_party_strict_ni=True).decide(gate.record, tier1_ok=True)
        self.assertEqual(d.decision, "modify")
        self.assertTrue(d.modifications)


class TestRpavScheme(unittest.TestCase):
    def test_rule_mode_deterministic(self):
        raw = "reflect:\nline1\nplan:\nline2\nanswer:\nline3\nverify:\nline4"
        s1 = rpav_segment(raw)
        s2 = rpav_segment(raw)
        self.assertEqual(s1, s2)
        self.assertEqual([s.label for s in s1], ["reflect", "plan", "answer", "verify"])

    def test_unmarked_trace_single_answer_segment(self):
        segs = rpav_segment("just some reasoning with no markers")
        self.assertEqual([s.label for s in segs], ["answer"])


if __name__ == "__main__":
    unittest.main()
