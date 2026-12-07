# ARP Python reference

This experimental package implements a local profile of the ARP-0001 record and ARP-0002 verification drafts. The profile specifies exactly which bytes to hash and sign. A consumer verifies a record and then applies its own policy to the same record. [Profile decisions](CONFORMANCE-DECISIONS.md)

## Install and run

Follow the virtual-environment commands in the root README. The package requires Python 3.11 or later and a supported platform wheel for the ML-DSA backend. The locked environment was tested on Linux. The installed command is named `arp`. It shares its name with a networking utility on some systems. Activate the virtual environment, or run `python -m arp.cli` in that environment. [Setup and first handoff](../README.md#run-a-signed-handoff)

For a record, public keys and JSONL chain you can inspect, run the file-based example. It creates its signing key in memory. [Runnable example](examples/README.md)

## Producer, ledger and release

Construct a `Producer` with an agent, principal, signing key and `Ledger(path)`. Supply one grounded evaluation for each of UT, RA, NI and RV. `deliberate()` validates the complete record and commits it to the ledger before returning a gate. Calling `release()` permits one callback attempt. A failed callback consumes that gate as its external effects may be uncertain. `block()` withholds the callback. In-memory ledgers support simulation and verification. A callback release requires file-backed persistence.

The reference ledger stores UTF-8 JSON Lines on a trusted local filesystem. Readers validate content hashes and links. Cooperative writers take a sidecar lock. A write syncs and replaces the file atomically and, on POSIX, syncs the parent directory. A writer that loses a race to advance the head receives an error and must construct a fresh record. Replacing the complete file costs time proportional to chain size. Access control, backups, trusted checkpoints and distributed replication belong to the deployment. A file lock provides neither protection against a malicious local administrator nor an external witness.

## Verification results

| Evidence | Behavior in this profile |
| --- | --- |
| Agent key | The signer must match the trusted directory entry, algorithm, agent identity and time window. |
| Principal | With no principal signature, the verifier returns `verified_principal: null`. A present signature must bind the claimed principal to the action at the record timestamp. Delegation or legal authority requires separate evidence. |
| Predecessor | A linked record needs the held chain. A standalone genesis can pass with `chain_continuity_verified: null`. With a chain, the record must extend the head or match an existing link. The consumer establishes trust in the held history. |
| Trace | An unfamiliar scheme or version can pass integrity checks. At the first inconsistent segment the verifier reports its ordinal. |
| Policy card | Pass trusted raw bytes as `Verifier(..., policy_card=...)` to compare a declared digest. `policy_card_verified` reports whether that comparison succeeded. |
| Tier 2 | Use `verifier.verify_and_decide(record, policy)` to give both tiers the same snapshot. The method returns the integrity result and an optional decision. The example policy uses simple rules, including a keyword check for third-party effects. Deployments supply their own policy. |

The file key directory is local trust configuration. Its `agent_id` identifies the key holder, including a principal when registering a principal’s signing key. CLI key generation is for development. It creates a new private file with exclusive creation and POSIX mode 0600. To add a second key in the same directory, choose a new private filename with `--secret-out`. Use a private directory with suitable OS access controls.

The ML-DSA-65 and ML-DSA-87 backends use `pqcrypto` 1.x. Ed25519 is a legacy option. The reference has no SLH-DSA, combined hybrid signature, hardware attestation or transparency-witness verifier. The audit records our test coverage and the specific questions that remain open. [Repository audit](../REPOSITORY_AUDIT_REPORT.md)

Engineering documentation prepared by OpenAI Codex, 7 December 2026, for the CoRI / CHRM-HyperionAI Project.
