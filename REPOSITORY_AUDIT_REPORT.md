# ARP, Hyperion and CoRI repository audit

**7 December 2026 · sqrrl-lab · repair/arp-comprehensive-audit**

## Executive summary

A researcher can now install the Python ARP producer and verifier from a checkout, generate a signed record, and independently check it using public inputs. The repaired handoff demo verifies the exact record that the downstream policy evaluates. The Hyperion draft schemas now resolve offline, and a separate, reproducible engineering patch corrects evidence loss in the archived Rust prototype. The tests establish that these implementations can produce, preserve and verify the specified records. A model’s actual reasoning, ethical correctness and readiness for deployment require independent evidence.

The repairs reached `main` in merge commit `b128309`. GitHub Actions passed all four jobs on the pull request and again after the merge. [Repair pull request #1](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/pull/1) · [Post-merge checks](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/actions/runs/47942874325)

## Initial condition and preservation

The recovery point is `2510512671af6163127390fa47f568f9c28b2883`. At intake the public repository contained 11 tracked files on one branch, eight commits, and no tags, releases, issues, pull requests, CI workflows or workflow runs. Eight relative links in the README had missing targets. Package installation from `./reference` failed, and root test discovery found zero tests.

The ARP ZIP has 57 files. Its nested ZIP repeats the corresponding files byte for byte. The tree under `arp-repo/reference/` contains the actual package and 26 tests. The second snapshot under `work/` predates the implementation. The top-level CoRI manuscript is the 7 December revision, whereas the archived paper is dated April. The repair uses the top-level manuscript and specifications and preserves the historical copies. No baseline file was removed. The two ZIPs, research manuscripts, standalone ARP schema and license files retain their original bytes.

The Hyperion ZIP contains 183 files, including 117 files of embedded Git metadata. Its checksum list matches all 65 listed content files other than the checksum list itself. Its self-entry does not match. The preparation tool therefore checks the independently computed SHA-256 of the complete baseline ZIP, `df36dc87c30917b6575a61b6af624ebab05c3c6063e9d6b4ea2a5494790c7284`. The derived-artifact record identifies the snapshot as noncanonical and credits its original contributor. The new patch applies to an extracted copy and retains that provenance.

## Findings and repairs

| Severity | Finding at intake | Result on the repair branch |
| --- | --- | --- |
| P0 | The archived consumer could report success on a linked record without its predecessor and identify an unsigned principal as verified. Principal signatures lacked an identity and time check. | Linked records require a consistent held chain. A single resolved signing key is used across signature and identity checks. Only an authorized principal signature authenticates the principal field. |
| P0 | A callback could be released from an in-memory ledger or invoked repeatedly. The file ledger updated memory before writing and could fork across independent writers. | A single-use release gate requires a durable commit. File-backed writers lock, recheck the head, and atomically publish synced records. Failed publication withholds release. Returned records are independent of committed history. |
| P1 | Hashes could differ between conforming JCS implementations. Examples include numeric values near zero and object names outside the Unicode basic multilingual plane. | Producer and consumer use the same RFC 8785 encoder. The profile documents the compatibility impact on previously signed noncanonical bytes. |
| P1 | The handoff demo edited its verified input before Tier 2 and printed a chain verdict it had never checked. The verifier omitted the four-test prose invariant. | The combined API evaluates one snapshot. The demo signs and verifies both records through the normal interfaces. Producer and verifier enforce one grounded UT, RA, NI and RV evaluation, including any principal-evaluation group. |
| P1 | Installation admitted incompatible crypto APIs. Development key generation could overwrite an existing private key, and file creation relied on the caller’s default permissions. | The package specifies the tested 1.x backend. Key generation requires a new private file, checks IDs, and uses restrictive POSIX creation permissions. Duplicate JSON members and invalid public-key data are rejected. |
| P1 | The archived Rust model could finish training with non-finite scores. Operator resolution fabricated positive KDD results. In concurrent or failed writes, chain state, SQLite and JSONL could disagree. | The derivative evaluates binary cross-entropy in logit space, checks loss and scores, commits a decision and its pending export in one SQLite transaction, and resumes interrupted JSONL writes. Operator resolutions retain the original verdict. Control requests acknowledge durable decisions. |
| P1 | Hyperion could continue after its control socket failed. A configured path could also name an existing regular file. | The reviewed daemon must bind its control socket before collecting events. Existing regular files are preserved. A fixture-only mode can disable process collection. |
| P1 | The archived Cargo lock matched advisories on 12 package/version pairs. | The reviewed lock updates Candle, SQLite bindings and affected transitive dependencies. Its two remaining matches are maintenance notices, detailed below. |
| P2 | The v0.4 bundle used 65 relative schema references under URN identities. Its own example used a SHA3-384 digest rejected by the shared hash definition. | References use the schemas’ declared URNs. Fixed-width SHA-2 and SHA-3 digests have algorithm-specific lengths. The supplied example passes offline. |
| P2 | The README described the Python package as planned. Supporting documents were archive-only, the citation metadata contained placeholder URLs, and setup and test commands were missing. | The root README identifies each research artifact and provides a tested setup. A file-based example produces usable public inputs. Citation metadata, private reporting guidance and read-only pull-request CI are in place. |

## Architecture and research integrity

CoRI supplies the normative framework and the four PKD tests. Hyperion is an illustrative host-security architecture with its own decision records. ARP generalizes the record of declared deliberation for portable handoffs. A signature supports claims about signed bytes and the signing key under trusted key evidence. The truth, completeness and causal faithfulness of the recorded grounds require other evidence. The sample Tier 2 policy is an illustrative consumer choice.

The ARP v0.1 schema remains the published contract. Its prose places stronger conditions on the four evaluations, grounded outcomes and trace contents. The reference profile enforces those conditions without assigning a new meaning to the published schema ID. The example in ARP-0001 §5 abbreviates two hash strings with ellipses. Those literal strings fail the schema patterns. The archived debug note calls the example valid. The runnable example supplies real digests and signatures while preserving the manuscript illustration as written.

The Rust crate’s v0.2.0 manifest, its eight archived schemas, and the separate twelve-schema v0.4 design bundle identify different artifacts. A passing v0.4 fixture establishes its structural validity. Runtime enforcement of v0.4 attestations, model-promotion rules and all declared governance invariants remains unverified. The original Cargo manifest also carries its own historical license declaration. Both the declaration and the root license texts have been preserved.

## Security and dependency review

The review covered input decoding, signature dispatch, key-authority windows, optional bindings, secret-file creation, ledger concurrency and read/write failure, local socket handling, operator acknowledgments, CI permissions and locked dependencies. Archive checks included textual members, document text and embedded Git objects. The pattern scan found no confirmed credential. One apparent key prefix was part of a bibliographic URL. Pattern coverage cannot establish that every possible secret is absent.

The Python runtime now depends on RFC 8785 canonicalization, local file locking and RFC 3339 format checking, alongside the existing JSON Schema and signature libraries. The 14 resolved Python dependencies have version and distribution hash pins. A pip-audit query found no known advisory match for this environment.

OSV matched 12 of 344 registry package/version pairs in the archived Cargo lock. After dependency repairs it matched 2 of 389 in the derived lock. These were maintenance notices for `chrono 0.4.45` and `paste 1.0.15`. The count includes transitive, optional and target-specific packages. It measures catalog matches and does not establish runtime exploitability. The reviewed derivative preserves the archived model architecture and objective. Updating the numerical libraries does not establish equality of trained weights or calibration. [OSV database](https://osv.dev/) · [Chrono notice](https://osv.dev/vulnerability/RUSTSEC-2026-0543) · [Paste notice](https://osv.dev/vulnerability/RUSTSEC-2024-0436)

## Validation evidence

| Check | Baseline | Repair |
| --- | --- | --- |
| ARP package and test discovery | No installable path or discoverable tests at repository root. Extracted package passed its 26 tests on Python 3.12. | Built a wheel, installed with locked dependencies and ran all 43 tests on Linux CPython 3.11, 3.12 and 3.13. The tests import the installed distribution. |
| Python end to end | Archived demo returned zero even when its decision and chain claims lacked supporting checks. | Installed CLI performed the two-agent handoff and checked its expected failure cases. The separate file example verified with its public directory and JSONL chain, then returned Tier 2 `accept`. |
| Contracts | ARP schema passed its meta-schema. Hyperion v0.4 failed reference resolution and its fixture digest did not match. | Both copies of the ARP schema match byte for byte. All 20 Hyperion schemas pass meta-validation and resolve all their references locally. The v0.4 fixture passes. |
| Rust, Linux x86-64, 1.98.1 | Locked all-target check passed with compiler warnings. All 12 archived tests passed. | The prepared source builds and passes a locked all-target check and 19 tests. Tests cover saturated loss and gradients, full startup training, three synthetic decisions persisted to SQLite and JSONL, interrupted export, preservation of the original operator evidence and occupied socket paths. Seven compiler warnings remain in the binary target. |
| Linux daemon startup | The archived daemon reported ready despite an unavailable control socket. One isolated run logged 22 failed decision writes. A second run with an explicit fixture profile recorded 22 rows. Training initialization varies between runs. | The local sandbox denied the socket bind with `EPERM` and the derivative exited before collecting events. On hosted Ubuntu, the running daemon answered `GET /status` over its Unix socket, recorded a synthetic file event with a matching chain hash in SQLite and JSONL, and exited successfully on termination. A separate in-process test verified three linked fixture decisions. |
| Repository quality | No workflow. Eight broken local resource links. | README resource links resolve. CFF v1.2.0 validation, Ruff, mypy on the ARP source, actionlint, Git whitespace checks and dependency consistency checks passed. |

GitHub Actions passed the ARP jobs on Python 3.11, 3.12 and 3.13 and the Hyperion build, test and daemon job for both the pull-request head `685a101` and the merge commit `b128309`. The daemon check ran with process collection and the proxy disabled and watched only its temporary fixture directory. [Pull-request checks](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/actions/runs/47915499269) · [Merged Hyperion job](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/actions/runs/47942874325/job/147060640060)

`python tools/check_contracts.py` reproduces schema checks. The ARP setup, Rust preparation and fixture-only startup commands are in the two component guides. The CI job checks out with read-only contents permission, does not persist credentials, uses commit-pinned actions and runs pull-request code without access to deployment secrets. [ARP guide](reference/README.md) · [Hyperion guide](hyperion/README.md) · [Workflow](.github/workflows/check.yml)

## File changes

| Paths | Change |
| --- | --- |
| `README.md`, `CITATION.cff`, `hyperion_v0_4_0_FULL_BUNDLE_TEXT.md` | Modified existing files. |
| `reference/src/arp/` and `data/` within it | Restored the Python package and exact schema copy. Repaired canonicalization, CLI, crypto, demo, keys, ledger, policy, producer, segmentation and verifier. Added shared validation and JSON file operations. |
| `reference/pyproject.toml`, `reference/requirements.txt`, `reference/tests/`, `reference/examples/` | Added packaging, a hash-locked environment, the recovered test suite, regressions and a runnable signed-record example. |
| `reference/README.md`, `reference/CONFORMANCE-DECISIONS.md`, `docs/*.docx` | Published the profile and guides. Restored the plain-language introduction and proof-of-concept design note verbatim from the public snapshot. |
| `hyperion/README.md`, `hyperion/archived-runtime.patch`, `tools/*.py` | Added preparation, contract validation, isolated fixture testing and the reviewed source/lockfile patch. |
| `.github/workflows/check.yml`, `.gitignore`, `.gitattributes`, `SECURITY.md`, this report | Added CI, local artifact exclusions, patch handling, reporting guidance and the audit record. |

## Remaining limitations and next research decisions

1. **ARP interoperability.** Decide how to encode genesis, whether the predecessor intentionally appears twice in hash input, the signed principal message and replay scope, and whether handoffs use a shared chain or explicit cross-chain references. Preserve historical evidence. Publish independent canonical byte and signature vectors before claiming cross-implementation conformance.
2. **Trust and deployment.** The consumer supplies trusted keys, history and policy. External witness verification, hardware-backed identity, revocation distribution, native/WASM builds and automatic signed verdicts for every consequential use remain development work. A local JSONL ledger also carries whole-file rewrite costs and relies on filesystem guarantees.
3. **Hyperion semantics.** Select a canonical runtime lineage and settle how to represent a skipped evaluation, a suspended assessment, rejected model data and operator authority. The patch preserves prior evidence but cannot reconstruct missing historical rows. The draft describes different safe outcomes for some gate failures. This audit leaves that policy choice to the author.
4. **Empirical work.** Synthetic tests establish execution paths. They do not measure real-world classifier accuracy, ethics, calibrated confidence, operator identity or autonomous actuation. The archive’s candidate-action dispatch logs proposals, and its public control API depends on local socket access. Migration away from the two unmaintained crates and independent platform testing remain open.

## Commit provenance

| GitHub commit | Change |
| --- | --- |
| `2510512671af6163127390fa47f568f9c28b2883` | Original main and recovery point. |
| `ad8058f` | Exact recovery of the archived Python package and two supporting documents. |
| `bb810e9` | ARP evidence checks, key and persistence changes, dependency lock and regressions. |
| `fffad91` | Offline contracts, executable examples, CI and first Rust derivative. |
| `c8604f8` | Reviewed Candle dependency migration. |
| `432753a` | Consumer policy and integrity checks bound to the same snapshot. |
| `2bb3fde` | Stable training loss, durable control acknowledgments and fixture-only daemon checks. |
| [685a101](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/commit/685a101dd890e6120af9fb2c6c3e13f6b4e7f9c2) | Audit report and component guides. Final head of the implementation pull request. |
| [b128309](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/commit/b1283096a681033b317fc10081d398aa518cd530) | GitHub records `sqrrl-lab` as merging pull request #1. The merged tree matches the reviewed head. |

Engineering provenance signature — OpenAI Codex, 7 December 2026. Repository audit, software changes and validation performed for sqrrl-lab. Christopher Ryan Evans retains attribution for the research. Historical third-party contributions retain the attribution supplied in the source artifacts.

## Receiver review of 9 December 2026

Christopher Ryan Evans supplied a verifier and review probes generated with Anthropic Claude against commit `5f96020`. The submitted ZIP has SHA-256 `014aab76c03b9c16f89efc67e5240b1ec868e58640c690c1a3ac921f07df62b0`. The following results describe the public v0.1 profile, its local reference implementation and the proposed editorial revision. They concern evidence about declared deliberation. Acting on a declaration requires a separate receiver decision.

| Finding | Result and disposition |
| --- | --- |
| 1. Time, replay and revocation | The archived verifier checked the producer's claimed time against the directory. The original audit identified replay scope and revocation distribution, but omitted receiver-clock rules and the backdating implication. The updated Python reader has optional age and future-skew limits, requires current authorization in that mode, honors local enrollment denials and can claim a delivery once in durable receiver state. A live deployment needs trustworthy time and current trust data. Authenticated revocation history, receiver challenges, audience binding and proofs of when a signature existed remain open. |
| 2. Principal signature | Step 6 authenticates UTF-8 JCS of the action only. The updated result explicitly reports that scope. A receiver requiring permission for this particular handoff must obtain it separately. Changing the signed principal message would invalidate existing signatures. |
| 3. Held chain | The old Python reader checked hashes and ordered links in its prefix. The published Node runner already authenticated each held signer. Python now checks each held entry and exposes atomic, idempotent `append_verified` for received records. This establishes continuity against the selected history. Protection against removal or substitution of a whole history requires an independently trusted checkpoint. |
| 4. Key windows | The published fixture policy and Node use inclusive endpoints. Python excluded the upper bound. All six original directory rows had null bounds, although a Python principal unit test exercised the former exclusive behavior. Both specifications now state the inclusive rule. Six supplemental cases cover both edges, fractional precision and equivalent offset times. |
| 5. Write-ahead and release | A proposal can report a decision before dispatch. It cannot report an observed execution result then. New proposals reject historical terminal states. The experimental local journal signs withholding, dispatch and callback observations separately. A missing final receipt leaves the outcome unknown. Independent evidence is needed to establish external effects or detect deletion. |
| 6. Tier 2 and affected parties | V05 identifies a calendar tool. Its historical keyword rule returns modify but cannot identify an invitee or establish consent. The new demonstration obtains people and safeguard status from a separate receiver assessment bound to the proposal hash. A missing assessment defers an otherwise acceptable proposal. A missing safeguard requires modification. |
| 7. Trace commitments | An internally consistent digest chain only verifies commitments. The updated Python API checks exact disclosed bytes by ordinal and reports which matched. v0.1 carries no signed ground-to-segment mapping. Even a future mapping would express a producer's claim about the relationship. |
| 8. ML-DSA and signer metadata | Both specifications now pin pure FIPS 204 ML-DSA, a zero-byte context and the exact UTF-8 prefixed hash as the producer message. The outer key ID and signature algorithm are outside those bytes. The receiver must pin both to the trusted identity and key. Binding them in the signature requires a distinct profile. [FIPS 204](https://doi.org/10.6028/NIST.FIPS.204) |

### Evidence and limits

The submitted Tier 1 function matched the verdict and first failed step on all seven original public cases. V01, V03 and V05 passed. V02 failed at step 1, V04 at step 4, V06 at step 2 and V07 at step 3. This run used the supplied checker directly. It provides no Tier 2 implementation and its step 0 omits schema validation. Its canonicalizer supports a subset of JCS and its signature implementation exercises ML-DSA-65. This is a cross-implementation check within that scope. It does not certify the specification as a whole.

There are 14 submitted case entries across 12 distinct record files. All 14 entries passed the real JSON Schema and reference profile structural validation. All 14 producer signatures verified separately with the cryptography ML-DSA backend. Those two results concern structure and producer signature validity only. The submission's reference wrapper substitutes dependencies, including a no-op schema validator. Its proposed-mode outcomes describe suggested rules. Its witness-time map is pre-trusted test data. It neither authenticates an external witness nor establishes an exact signing time. No source or fixtures from the submitted archive are redistributed here.

On the unmodified native Python reference the five submitted window cases produced fail, pass, pass, fail, fail at step 3 where applicable. The fourth case is the exact expiry instant. After correction, Python and the original Node runner agreed on all six new repository-owned boundary cases. The seven published inputs, verdicts and historical runner source retain their original bytes. The new unit tests also cover concurrent duplicate deliveries, receiver-local denial, selective disclosure, history authentication, the affected-party decision and release observations including incomplete journals. [Supplemental cases](conformance/key-windows.json) · [Executable window check](conformance/check_key_windows.py) · [Receiver API](reference/README.md)

### Decisions for a new wire version

Use separate, domain-separated structured messages for producer signing and principal authorization, each with an explicit profile version and signer role. The producer envelope should bind the record digest, algorithm and key identifier. A per-use principal grant should bind its own signer identifiers, principal, acting agent, audience, record identifier, intended action, expiry and receiver-issued challenge. Specify a noncircular construction and one canonical encoding, then publish test vectors for both roles. Preserve the existing verifier for explicitly identified v0.1 records. Receiver trust in enrolled keys remains necessary under either design.

For retrospective evidence, specify which authority can timestamp or revoke, which exact signed envelope is covered and which trust snapshot the receiver uses. A verified timestamp on the complete signed artifact can establish that it existed by the attested time. It cannot establish the exact time of signing. Receiver-local duplicate suppression, independent signing time and authorization to dispatch answer separate questions. [RFC 3161](https://www.rfc-editor.org/rfc/rfc3161)

Editorial and engineering revision prepared by OpenAI Codex under the direction of Christopher Ryan Evans, 9 December 2026.
