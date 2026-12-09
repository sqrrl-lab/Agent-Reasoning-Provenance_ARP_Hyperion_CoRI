"""Public entry points and invariants missed by the archived regression suite."""

import copy
import io
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from arp import (
    ConformanceError,
    FileKeyDirectory,
    KeyAuthorityRecord,
    Ledger,
    Segment,
    StaticKeyDirectory,
    TrustPolicy,
    Verifier,
    canonicalize,
    generate_keypair,
    prefixed_digest,
    rpav_segment,
)
from arp.cli import main
from arp.crypto import b64encode, parse_prefixed_hash, sign, verify_signature
from arp.jsonio import loads
from test_arp import deliberation_kwargs, make_world


class Repairs(unittest.TestCase):
    def setUp(self):
        self.producer, self.keys, self.keypairs = make_world()
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.path = Path(self.scratch.name) / "ledger.jsonl"

    def make(self, **changes):
        return self.producer.deliberate(**deliberation_kwargs(**changes)).record

    def test_jcs_interoperability_vectors(self):
        for number, expected in ((1e-6, "0.000001"), (1e-7, "1e-7"),
                                 (-0.0, "0"), (1e21, "1e+21")):
            self.assertEqual(canonicalize(number), expected)
        self.assertEqual(canonicalize({"\ue000": 1, "🟦": 2}), '{"🟦":2,"\ue000":1}')
        for value in (2**53, float("inf"), "\ud800"):
            with self.assertRaises(ValueError):
                canonicalize(value)

    def test_signature_algorithms(self):
        for alg in ("ml-dsa-65", "ml-dsa-87", "ed25519"):
            with self.subTest(alg=alg):
                key = generate_keypair(alg)
                signature = sign(alg, key.secret_key, b"ARP test")
                self.assertTrue(verify_signature(alg, key.public_key, b"ARP test", signature))
                self.assertFalse(verify_signature(alg, key.public_key, b"different test", signature))
                self.assertFalse(verify_signature(alg, key.public_key, b"ARP test", b""))
                public = FileKeyDirectory.create(self.path, [
                    KeyAuthorityRecord("key", alg, key.public_key, "owner")])
                self.assertEqual(public.resolve("key").public_key, key.public_key)
                self.assertNotIn("secret_key=", repr(key))

    def test_incomplete_chain_fails_before_tier2(self):
        root = self.make()
        child = self.make()
        incomplete = Verifier(self.keys).verify(child)
        self.assertEqual(incomplete.failure.step, 4)
        held = Ledger()
        held.append(root)
        self.assertTrue(Verifier(self.keys, held).verify(child).ok)
        self.assertTrue(Verifier(self.keys, held).verify(root).ok)
        held.append(child)
        self.assertTrue(Verifier(self.keys, held).verify(child).ok)
        self.assertIsNotNone(held.find_gap(root["integrity"]["hash"], "different child"))

    def test_ledger_snapshots_and_failed_commit(self):
        self.producer.ledger = Ledger(self.path)
        root = self.make()
        original = copy.deepcopy(root)
        root["action"]["descriptor"] = "changed after commit"
        self.producer.ledger.head["outcome"] = "failed"
        self.assertEqual(self.producer.ledger.head, original)
        before = self.path.read_bytes()
        with (patch("arp.jsonio.os.replace", side_effect=OSError("write unavailable")),
              self.assertRaises(OSError)):
            self.make()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(Ledger(self.path).head, original)

    def test_independent_writers_cannot_fork(self):
        self.producer.ledger = Ledger(self.path)
        self.make()
        left = copy.copy(self.producer)
        right = copy.copy(self.producer)
        # Independently signed children of the same held head.
        for p in (left, right):
            p.ledger = Ledger()
            p.ledger.append(self.producer.ledger.head)
        candidates = [p.deliberate(**deliberation_kwargs()).record for p in (left, right)]

        def append(candidate):
            try:
                Ledger(self.path).append(candidate)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(sorted(executor.map(append, candidates)), [False, True])
        self.assertEqual(len(self.producer.ledger), 2)

    def test_corrupt_stored_content_is_reported(self):
        self.producer.ledger = Ledger(self.path)
        record = self.make()
        record["explanation"] = "different"
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "line 1"):
            Ledger(self.path)

    def test_release_requires_persistence_and_is_one_shot(self):
        calls = []
        args = deliberation_kwargs(release_action=lambda: calls.append(1))
        volatile = self.producer.deliberate(**args)
        with self.assertRaises(RuntimeError):
            volatile.release()
        self.producer.ledger = Ledger(self.path)
        durable = self.producer.deliberate(**args)
        durable.release()
        with self.assertRaises(RuntimeError):
            durable.release()
        self.assertEqual(calls, [1])
        self.assertEqual(Ledger(self.path).head, durable.record)

    def test_producer_validates_complete_record(self):
        for changes in ({"action": {"type": "message"}}, {"timestamp": "yesterday"},
                        {"reasoning_segments": [], "segmentation": {
                            "scheme": "rpav", "scheme_version": "1.0", "determinism": "rule"}}):
            with self.subTest(changes=changes), self.assertRaises(ConformanceError):
                self.make(**changes)
        self.assertEqual(len(self.producer.ledger), 0)

    def test_consumer_enforces_prose_contract_and_jcs(self):
        record = self.make()
        for target in ("evaluations", "subject_evaluation"):
            bad = copy.deepcopy(record)
            group = bad["deliberation"]
            if target == "subject_evaluation":
                group[target] = {"evaluations": copy.deepcopy(group["evaluations"])}
                group = group[target]
            group["evaluations"][0]["test"] = "NI"
            self.assertEqual(Verifier(self.keys).verify(bad).failure.step, 0)
        record["explanation"] = "\ud800"
        self.assertEqual(Verifier(self.keys).verify(record).failure.step, 1)

    def test_verdict_uses_authenticated_snapshot(self):
        from unittest.mock import Mock
        record = self.make()
        policy = Mock(wraps=TrustPolicy())
        verified, decision = Verifier(self.keys).verify_and_decide(record, policy)
        self.assertTrue(verified.ok)
        self.assertEqual(decision.decision, "accept")
        self.assertIsNot(policy.decide.call_args.args[0], record)
        record["explanation"] = "later revision"
        failed, decision = Verifier(self.keys).verify_and_decide(record, policy)
        self.assertFalse(failed.ok)
        self.assertIsNone(decision)
        self.assertEqual(policy.decide.call_count, 1)

    def test_key_resolved_once_and_unsigned_principal_label(self):
        from unittest.mock import Mock
        record = self.make()
        directory = Mock(wraps=self.keys)
        result = Verifier(directory).verify(record)
        self.assertTrue(result.ok)
        self.assertIsNone(result.verified_principal)
        directory.resolve.assert_called_once_with("key://a")

    def test_principal_binding_checks_identity_and_time(self):
        action = deliberation_kwargs()["action"]
        key = self.keypairs["b"]
        psig = b64encode(sign("ml-dsa-65", key.secret_key, canonicalize(action).encode()))
        self.producer.principal["signature"] = {"key_id": "key://b", "sig_alg": "ml-dsa-65",
                                                "signature": psig}
        record = self.make(timestamp="2026-01-02T00:00:00Z")
        self.assertEqual(Verifier(self.keys).verify(record).failure.step, 6)
        principal = record["principal"]["id"]
        for expiry, expected in (("2026-01-01T23:59:59Z", False), ("2026-01-02T00:00:00Z", True),
                                 ("2027-01-01T00:00:00Z", True)):
            directory = StaticKeyDirectory([self.keys.resolve("key://a"), KeyAuthorityRecord(
                "key://b", "ml-dsa-65", key.public_key, principal, authorized_until=expiry)])
            result = Verifier(directory).verify(record)
            self.assertEqual(result.ok, expected)
            if expected:
                self.assertEqual(result.verified_principal, principal)
                self.assertEqual(result.to_dict()["principal_signature_scope"], "action_only")
                from dataclasses import replace
                directory.add(replace(directory.resolve("key://b"), revoked=True))
                self.assertEqual(Verifier(directory).verify(record).failure.step, 6)

    def test_held_policy_card(self):
        record = self.make(policy_card_digest=prefixed_digest("sha-256", b"policy"))
        self.assertTrue(Verifier(self.keys, policy_card=b"policy").verify(record).policy_card_verified)
        self.assertEqual(Verifier(self.keys, policy_card=b"changed").verify(record).failure.step, 6)
        self.assertIsNone(Verifier(self.keys).verify(record).policy_card_verified)

    def test_require_trace_defers_and_refusal_precedes_modification(self):
        record = self.make()
        self.assertEqual(TrustPolicy(require_trace=True).decide(record, tier1_ok=True).decision, "defer")
        record["epistemic"]["confidence"] = 0.1
        record["action"]["target"] = "recipient"
        record["deliberation"]["evaluations"][2]["ground"] = "routine"
        self.assertEqual(TrustPolicy().decide(record, tier1_ok=True).decision, "refuse")

    def test_preamble_and_unknown_scheme_version(self):
        self.assertEqual(rpav_segment("context\nplan:\nnext"),
                         [Segment("reflect", b"context"), Segment("plan", b"next")])
        record = self.make(reasoning_segments=[Segment("plan", b"text")],
                           segmentation={"scheme": "rpav", "scheme_version": "9", "determinism": "rule"})
        result = Verifier(self.keys).verify(record)
        self.assertTrue(result.ok)
        self.assertFalse(result.scheme_recognized)

    def test_strict_json_and_ascii_digest(self):
        for text in ('{"a":1,"a":2}', 'NaN', 'Infinity'):
            with self.assertRaises(ValueError):
                loads(text)
        with self.assertRaises(ValueError):
            parse_prefixed_hash("sha-256:" + "0"*63 + "_")

    def test_cli_keeps_keys_separate_and_requires_named_chain(self):
        public = self.path.with_name("public.json")
        args = ["keygen", "--alg", "ed25519", "--agent-id", "owner", "--out", str(public)]
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main([*args, "--key-id", "first"]), 0)
            private = public.with_suffix(".secret.json")
            original = private.read_bytes()
            if os.name == "posix":
                self.assertEqual(private.stat().st_mode & 0o777, 0o600)
            self.assertNotEqual(main([*args, "--key-id", "second"]), 0)
            self.assertEqual(original, private.read_bytes())
            self.assertIsNone(FileKeyDirectory(public).resolve("second"))
            self.assertEqual(main([*args, "--key-id", "second", "--secret-out",
                                   str(self.path.with_suffix(".secret.json"))]), 0)
            local_record = self.path.with_suffix(".json")
            local_record.write_text(json.dumps(self.make()), encoding="utf-8")
            self.assertNotEqual(main(["verify", str(local_record), "--keys", str(public),
                                      "--chain", str(self.path)]), 0)
