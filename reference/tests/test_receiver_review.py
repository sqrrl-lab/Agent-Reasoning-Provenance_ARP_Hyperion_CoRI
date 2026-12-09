"""Receiver trust inputs, public signature scope and local release observations."""
import copy
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from arp import (ConformanceError, EffectAssessment, FileKeyDirectory, Ledger,
                 ReceiverEffectPolicy, ReceiverTimePolicy, Segment, StaticKeyDirectory,
                 Verifier, read_release_receipts, verify_release_receipts)
from arp.crypto import sign
from test_arp import deliberation_kwargs, make_world


class ReceiverReview(unittest.TestCase):
    def setUp(self):
        self.producer, self.keys, self.keypairs = make_world()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "records.jsonl"
        self.producer.ledger = Ledger(self.path)
        self.now = datetime(2026, 12, 9, 12, tzinfo=UTC)
        self.timing = ReceiverTimePolicy(timedelta(minutes=5), timedelta(seconds=5), lambda: self.now)

    def make(self, **changes):
        return self.producer.deliberate(**deliberation_kwargs(**changes))

    def test_time_boundaries_and_archive_scope(self):
        for ts, admitted in (("11:55:00Z", True), ("11:54:59.999999999Z", False),
                             ("12:00:05Z", True), ("12:00:05.000000001Z", False)):
            with self.subTest(timestamp=ts):
                self.producer.ledger = Ledger()
                record = self.make(timestamp="2026-12-09T" + ts).record
                archive = Verifier(self.keys).verify(record)
                self.assertTrue(archive.ok)
                self.assertIsNone(archive.receiver_time_screen_passed)
                live = Verifier(self.keys, time_policy=self.timing).verify(record)
                self.assertEqual(live.ok, admitted)
                if admitted:
                    self.assertTrue(live.receiver_time_screen_passed)
                else:
                    self.assertEqual(live.failure.step, 3)

    def test_key_must_be_current_and_local_denial_survives_reopen(self):
        key = replace(self.keys.resolve("key://a"), authorized_until="2026-12-09T11:59:59Z")
        record = self.make(timestamp="2026-12-09T11:59:00Z").record
        directory = StaticKeyDirectory([key])
        self.assertTrue(Verifier(directory).verify(record).ok)
        self.assertEqual(Verifier(directory, time_policy=self.timing).verify(record).failure.step, 3)
        file = self.path.with_suffix(".keys")
        FileKeyDirectory.create(file, [replace(key, revoked=True)])
        self.assertEqual(Verifier(FileKeyDirectory(file)).verify(record).failure.step, 3)

    def test_one_claim_across_simultaneous_deliveries_and_reopen(self):
        record = self.make(timestamp=self.now.isoformat()).record
        policy = ReceiverEffectPolicy(EffectAssessment(record["integrity"]["hash"], frozenset(), frozenset()))
        db = self.path.with_suffix(".db")
        def deliver(_):
            v = Verifier(self.keys, time_policy=self.timing)
            return v.claim_once(record, policy, receiver_id="receiver-a", database=db)[1].decision
        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(deliver, range(2)), ["accept", "refuse"])
        self.assertEqual(deliver(0), "refuse")
        with self.assertRaises(ValueError):
            Verifier(self.keys).claim_once(record, policy, receiver_id="receiver-a", database=db)
        other = Verifier(self.keys, time_policy=self.timing)
        self.assertEqual(other.claim_once(record, policy, receiver_id="receiver-b",
                                         database=self.path / "missing")[1].decision, "defer")

    def test_external_history_is_authenticated_and_verified_append_is_idempotent(self):
        first = self.make().record
        self.producer.agent = dict(self.producer.agent, id="agent-b")
        self.producer.key_id, self.producer.secret_key = "key://b", self.keypairs["b"].secret_key
        second = self.make().record
        held = Ledger(self.path.with_suffix(".held"))
        receiver = Verifier(self.keys, held)
        held.append_verified(first, receiver)
        held.append_verified(first, receiver)
        self.assertEqual(len(held), 1)
        missing = Verifier(StaticKeyDirectory([self.keys.resolve("key://b")]), held)
        result = missing.verify(second)
        self.assertEqual(result.failure.step, 4)
        self.assertIn("held entry 1", result.failure.reason)
        old_enrollment = replace(self.keys.resolve("key://a"), public_key=self.keypairs["b"].public_key)
        previous_key_unavailable = StaticKeyDirectory([old_enrollment, self.keys.resolve("key://b")])
        signature_failure = Verifier(previous_key_unavailable, held).verify(second).failure
        self.assertEqual(signature_failure.step, 4)
        self.assertIn("signature_verification", signature_failure.reason)
        with self.assertRaises(ConformanceError):
            held.append_verified(second, missing)
        self.assertEqual(len(held), 1)
        held.append_verified(second, receiver)
        self.assertEqual(len(held), 2)

    def test_selective_disclosure_checks_exact_bytes_including_newlines(self):
        record = self.make(reasoning_segments=[Segment("plan", b"one"), Segment("answer", b"two\n")],
                           segmentation={"scheme": "rpav", "scheme_version": "1.0", "determinism": "committed"}).record
        verifier = Verifier(self.keys)
        base = verifier.verify(record)
        self.assertTrue(base.trace_intact)
        self.assertEqual(base.verified_segment_ordinals, [])
        shown = verifier.verify(record, revealed_segments={1: b"two\n"})
        self.assertTrue(shown.ok)
        self.assertEqual(shown.verified_segment_ordinals, [1])
        mismatch = verifier.verify(record, revealed_segments={0: b"one", 1: b"two"})
        self.assertEqual((mismatch.failure.step, mismatch.trace_divergence_ordinal), (5, 1))
        self.assertEqual(mismatch.verified_segment_ordinals, [0])
        self.assertEqual(verifier.verify(record, revealed_segments={2: b""}).failure.step, 5)

    def test_receiver_assesses_people_even_without_a_target(self):
        record = self.make().record
        parties = frozenset({"invitee"})
        v = Verifier(self.keys)
        for digest, covered, decision in ((None, frozenset(), "defer"),
                                          (record["integrity"]["hash"], frozenset(), "modify"),
                                          (record["integrity"]["hash"], parties, "accept")):
            policy = ReceiverEffectPolicy(EffectAssessment(digest or "different", parties, covered))
            self.assertEqual(v.verify_and_decide(record, policy)[1].decision, decision)

    def test_gate_receipts_and_return_value(self):
        states = []
        def action():
            states.extend(self.read(gate))
            return 42
        gate = self.make(release_action=action)
        self.assertEqual(gate.release(), 42)
        self.assertEqual(states, ["dispatch_started"])
        self.assertEqual(self.read(gate), ("dispatch_started", "callback_returned"))
        different = self.make()
        with self.assertRaises(ConformanceError):
            verify_release_receipts(different.record, gate.receipts, self.keys)
        changed = copy.deepcopy(gate.receipts)
        changed[-1]["event"]["observed_at"] = "2026-12-10T12:00:00Z"
        with self.assertRaises(ConformanceError):
            verify_release_receipts(gate.record, changed, self.keys)

    def read(self, gate):
        return verify_release_receipts(gate.record, read_release_receipts(self.path, gate.record), self.keys)

    def test_block_failure_and_missing_final_observation(self):
        gate = self.make(outcome="defer")
        with self.assertRaises(RuntimeError):
            gate.release()
        gate.block()
        gate.block()
        self.assertEqual(self.read(gate), ("withheld",))
        def unavailable():
            raise LookupError("offline")
        failed = self.make(release_action=unavailable)
        with self.assertRaises(LookupError):
            failed.release()
        self.assertEqual(self.read(failed), ("dispatch_started", "callback_raised"))
        with self.assertRaises(RuntimeError):
            failed.release()
        limited = self.make(release_action=lambda: None)
        append = limited._journal.append
        def stop_after_dispatch(state):
            if state == "callback_returned":
                raise OSError("journal unavailable")
            return append(state)
        with patch.object(limited._journal, "append", side_effect=stop_after_dispatch):
            with self.assertRaises(OSError):
                limited.release()
        self.assertEqual(self.read(limited), ("dispatch_started",))

    def test_write_ahead_rejects_terminal_outcomes_but_archival_reader_accepts_them(self):
        record = self.make().record
        for state in ("executed", "failed"):
            with self.assertRaises(ConformanceError):
                self.make(outcome=state)
            historical = dict(record, outcome=state)
            self.producer._hash_and_sign(historical, None)
            self.assertTrue(Verifier(self.keys).verify(historical).ok)

    def test_transient_signature_failure_only_retries_once(self):
        with patch("arp.crypto._load_ml_dsa") as backend:
            transient = ValueError("signing failed (rejection sampling exhausted)")
            backend.return_value.sign.side_effect = [transient, b"signed"]
            self.assertEqual(sign("ml-dsa-65", b"key", b"message"), b"signed")
            backend.return_value.sign.side_effect = ValueError("invalid key")
            with self.assertRaisesRegex(ValueError, "invalid key"):
                sign("ml-dsa-65", b"key", b"message")
            self.assertEqual(backend.return_value.sign.call_count, 3)
