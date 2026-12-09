# ARP Python reference

This experimental package implements a local profile of the ARP-0001 record and ARP-0002 verification drafts. The profile specifies exactly which bytes to hash and sign. A consumer verifies a record and then applies its own policy to the same record. [Profile decisions](CONFORMANCE-DECISIONS.md)

## Install and run

Follow the virtual-environment commands in the root README. The package requires Python 3.11 or later and a supported platform wheel for the ML-DSA backend. The locked environment was tested on Linux. The installed command is named `arp`. It shares its name with a networking utility on some systems. Activate the virtual environment, or run `python -m arp.cli` in that environment. [Setup and first handoff](../README.md#run-a-signed-handoff)

For a record, public keys and JSONL chain you can inspect, run the file-based example. It creates its signing key in memory. [Runnable example](examples/README.md)

## Producer, ledger and release

Construct a `Producer` with an agent, principal, signing key and `Ledger(path)`. Supply one grounded evaluation for each of UT, RA, NI and RV. `deliberate()` validates the complete record and commits it to the ledger before returning a gate. Calling `release()` permits one callback attempt. A failed callback consumes that gate as its external effects may be uncertain. `block()` withholds the callback. In-memory ledgers support simulation and verification. A callback release requires file-backed persistence.

Write-ahead proposals accept `normal`, `defer` and `constructive_defiance`. Only `normal` permits release. The archival reader also accepts the existing `executed` and `failed` values. The gate records a separate signed local receipt for withholding or release. With a callback it writes `dispatch_started` before invoking the callback, followed by `callback_returned` or `callback_raised`. Calling `release()` without a callback records `released_without_callback`. A pending proposal has no receipt. Dispatch with no final observation leaves the outcome unknown. A callback's return or exception says only what this process observed.

Keep the ledger and its sibling `*.release-*.json` files together. Call `read_release_receipts(ledger_path, proposal)` and then `verify_release_receipts(proposal, receipts, trusted_keys)` after verifying the proposal. Each event signs its state, declared observation time, signing identifiers, digest of the complete signed proposal and predecessor receipt. This local receipt format is experimental. Missing or truncated journals need an independent checkpoint to detect removal. In-memory simulation exposes the same receipts on `gate.receipts` for the lifetime of the gate.

The reference ledger stores UTF-8 JSON Lines on a trusted local filesystem. Readers validate content hashes and links. Cooperative writers take a sidecar lock. A write syncs and replaces the file atomically and, on POSIX, syncs the parent directory. A writer that loses a race to advance the head receives an error and must construct a fresh record. Replacing the complete file costs time proportional to chain size. Access control, backups, trusted checkpoints and distributed replication belong to the deployment. A file lock provides neither protection against a malicious local administrator nor an external witness.

## Verification results

| Evidence | Behavior in this profile |
| --- | --- |
| Agent key | The signer must match the trusted directory entry, algorithm, agent identity and time window. |
| Principal | `verified_principal` identifies the enrolled key holder. `principal_signature_scope: "action_only"` means the signature covers UTF-8 JCS of the action. Per-record permission, audience, signing time and delegation need separate evidence. An absent signature yields null for both fields. |
| Predecessor | A linked record needs the held chain. A standalone genesis can pass with `chain_continuity_verified: null`. Step 4 authenticates held signers and records, then checks the candidate’s position. Use `held.append_verified(record, verifier)` with `Verifier(keys, chain=held)` for received records. Local producers use structural `append`. |
| Trace | `trace_intact` reports the consistency of the digest chain. Pass `revealed_segments={ordinal: exact_bytes}` to `verify` or `verify_and_decide` to check individual disclosures. `verified_segment_ordinals` lists the matches. v0.1 has no signed ground-to-segment reference. |
| Policy card | Pass trusted raw bytes as `Verifier(..., policy_card=...)` to compare a declared digest. `policy_card_verified` reports whether that comparison succeeded. |
| Tier 2 | `verify_and_decide(record, policy)` checks both tiers on the same snapshot. `TrustPolicy()` and CLI `--tier2` replay the original keyword example. `ReceiverEffectPolicy(assessment)` takes a receiver-owned `EffectAssessment(record_hash, affected_parties, safeguarded_parties)`. For an otherwise acceptable proposal it defers if the assessment is absent or belongs to another hash, and requests modification if any identified person lacks a safeguard. Obtain party identities and safeguards from trusted application data. |

## Archive verification and current use

The default reader checks the producer-declared timestamp against the supplied enrollment. Both bounds are inclusive. The JSON directory supports a receiver-local Boolean `revoked` (default false) that denies that enrollment even for archive reads. The file is loaded at construction. Supply a current trusted snapshot for a live decision. For historical conclusions, identify the trust snapshot used. This package does not fetch revocation history.

When a receiver must screen a current delivery, configure its own clock limits. Both endpoints of its acceptable interval are included. For example, the following illustrative policy allows five minutes of declared age and five seconds of future skew. Supply the limits appropriate to your application.

```python
from datetime import timedelta
from arp import ReceiverTimePolicy, Verifier

timing = ReceiverTimePolicy(maximum_age=timedelta(minutes=5), future_skew=timedelta(seconds=5))
receiver = Verifier(trusted_keys, chain=held, time_policy=timing)
integrity, decision = receiver.claim_once(record, receiver_policy,
                                         receiver_id="calendar-receiver", database="claims.sqlite")
```

The receiver takes one clock reading, checks the declared timestamp and requires current authorization of the agent and any signing principal. The CLI exposes the clock check with `--max-age-seconds 300 --future-skew-seconds 5`. The CLI reports a verdict without consuming a delivery.

`claim_once` is for a normal proposal that passes Tier 1 and the receiver's own Tier 2 policy. Every worker for that receiver must share a persistent database. A committed claim permits one caller to proceed for that receiver, verified agent and record identifier. A repeated identifier is refused, even if its digest differs. Failure to persist a claim defers dispatch. A crash after claiming requires reconciliation. The store must survive restarts and restores. Other receivers and new record IDs have independent scope. A receiver needing per-operation consent, a challenge response, trusted signing time or exactly-once external effects must establish those separately.

The file key directory is local trust configuration. Its `agent_id` identifies the key holder, including a principal when registering a principal’s signing key. CLI key generation is for development. It creates a new private file with exclusive creation and POSIX mode 0600. To add a second key in the same directory, choose a new private filename with `--secret-out`. Use a private directory with suitable OS access controls.

The ML-DSA-65 and ML-DSA-87 backends use `pqcrypto` 1.x. Ed25519 is a legacy option. The reference has no SLH-DSA, combined hybrid signature, hardware attestation or transparency-witness verifier. The audit records our test coverage and the specific questions that remain open. [Repository audit](../REPOSITORY_AUDIT_REPORT.md)

Engineering documentation prepared by OpenAI Codex, 7 December 2026, for the CoRI / CHRM-HyperionAI Project.

Editorial and engineering revision prepared by OpenAI Codex under the direction of Christopher Ryan Evans, 9 December 2026.
