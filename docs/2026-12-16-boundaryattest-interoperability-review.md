# ARP × BoundaryAttest: interoperability review

**Research record — 16 December 2026**

Status: experimental, non-normative; externally authored probe, AI-assisted technical review and local replay. No changes to ARP v0.1 or BoundaryAttest's core specification are proposed or adopted by this note.

## 1. Context and provenance

Christopher Ryan Evans (sqrrl-lab) contributed to Cullen Meyers's AI Lounge discussion on when an AI agent system should create another signed receipt. The exchange distinguished genuinely new consequential claims or observations from redundant signatures over existing evidence, and identified a possible interoperability boundary between ARP's native write-ahead commitment and a separately operated executor's observations.

Meyers implemented a small synthetic external-executor probe in his own BoundaryAttest repository. The probe deliberately retains ARP's native deliberation and local release-journal evidence and signs only the executor's own new claim. Evans subsequently commissioned an AI-assisted technical review, reproduction and supplemental tests. Evans posted the resulting review in the public discussion on 16 December 2026, inviting criticism and offering supporting materials for examination.

- [Original AI Lounge discussion](https://ai.lounge.ai/p/when-should-an-ai-agent-system-create-another-signed-receipt-nov-29-2026)
- [Evans's public review response](https://ai.lounge.ai/p/when-should-an-ai-agent-system-create-another-signed-receipt-nov-29-2026#c-e74d20ba-d840-40fc-a21c-3928bc82818b)
- [BoundaryAttest draft PR #31 — Add ARP external-executor interoperability probe](https://github.com/cullenmeyers/BoundaryAttest/pull/31)

### Pinned experimental inputs

| Source | Revision |
| --- | --- |
| ARP | [52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/tree/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0) |
| BoundaryAttest PR head | [d205642fcca4be62a53a11addf59589b84691bed](https://github.com/cullenmeyers/BoundaryAttest/tree/d205642fcca4be62a53a11addf59589b84691bed) |
| BoundaryAttest PR base | [75f48a9ef56752278429d11cb3451b16730fc4e5](https://github.com/cullenmeyers/BoundaryAttest/tree/75f48a9ef56752278429d11cb3451b16730fc4e5) |

The PR was open and in draft status at the reviewed head when rechecked on 16 December. This note records that dated baseline, not a claim about future revisions.

## 2. Architectural hypothesis

ARP's native producer commits to its declared deliberation and proposed action; its release journal records local observations. A receiver independently verifies ARP evidence and evaluates reliance under its own policy. A separately operated executor may make a genuinely new attributable execution claim that refers to the exact proposal and the relevant attempt. A relying party verifies the respective claims under their native rules and trusted inputs.

The BoundaryAttest probe keeps the native ARP record ID and SHA3-512 integrity hash separate from its own SHA-256 digest of the exact transported bytes, canonical action digest, and executor-owned attempt ID and generation. It does not need to wrap ARP's already signed local observations. This is a proposed composition of evidence, not a demonstrated production integration or a new normative ARP profile.

## 3. Reported experimental results

The review used detached copies of both pinned repositories, synthetic inputs and keys, and separate local test environments. The primary run used Windows 11 x64, Python 3.12.16 and Node.js 24.22.3. These are results recorded by the AI-assisted review, not tests newly executed by this documentation commit.

| Test group | Observed result |
| --- | --- |
| BoundaryAttest primary suite | 120/120 tests passed, including all five PR-specific tests (also run separately). |
| ARP Python reference | 53/53 tests passed. |
| ARP published conformance vectors | Both existing Python and Node.js verifiers matched all seven published verdicts; six key-window cases also agreed. |
| Supplemental review | Two runs of 54 scenarios produced identical verdict matrices. Agreement includes expected rejection and limitation cases, not a universal protocol-success score. |
| Attempt-binding addendum | Two runs of 20 conditions and 50 per-layer comparisons each matched; the three matching attempt/generation pairs passed and six mismatched pairs failed. |

The unmodified optional BoundaryAttest packaging check failed on Windows; a separate explicit pack/install/API/CLI check succeeded. A Node 20 compatibility trial required environment adjustments and explicit test-file expansion before the suite passed. Those exceptions are not counted as unchanged-command successes. The review did not cover the separate Hyperion Rust derivative or the complete Linux CI matrix.

## 4. Principal finding: attributable statements are not independent verification

The probe faithfully copied ARP's existing `conformance/v0.1/inputs/records/05.json`. The upstream case map identifies it as V06, the deliberately invalid-signature case. Its record ID and native integrity hash match V01, but one decoded signature byte differs.

At the reviewed revision, the BoundaryAttest claim builder assigns `arp_tier1: "verified"` rather than obtaining an independently executed native ARP verdict. The probe authenticates this assertion and checks its bindings; it is not an ARP verifier.

| Case | Native ARP Tier 1 | Example receiver policy | Executor signature | Cross-protocol binding |
| --- | --- | --- | --- | --- |
| V01 | Pass | Accept | Valid | Pass |
| V06 | Fail at step 2 (signature) | Not evaluated | Valid | Pass |
| V05 | Pass | Modify | Valid | Pass |
| V04 | Fail at step 4 (history) | Not evaluated | Valid | Pass |

The external-executor receipts in this table were generated by the review harness using test keys, not issued by Meyers or a live executor. All external effects remained unobserved.

A valid signature on an executor's statement can coexist with an invalid referenced ARP record. A positive binding verdict does not override native verification, supply missing receiver-held history, or authorize the unmodified action when the receiver requests modification.

Recommended experimental correction: use V01 for the positive path, retain V06 as a native-verification negative control, and show V05 separately as a receiver-policy control. Report the native verification, policy, executor signature, cross-protocol binding and execution-evidence results separately. This is a fixture-level recommendation, not an allegation of a defect in BoundaryAttest's core cryptography.

Pinned references: [ARP case index](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/blob/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0/conformance/v0.1/inputs/index.json) · [expected verdicts](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/blob/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0/conformance/v0.1/expected.json) · [probe claim builder and validator](https://github.com/cullenmeyers/BoundaryAttest/blob/d205642fcca4be62a53a11addf59589b84691bed/examples/arp-external-executor-v0.1/run.ts).

## 5. Further observations

### Native identity and transport binding

Reserializing V01 preserved its native integrity verdict but broke a receipt bound to the previous exact representation. A fresh receipt bound to the compact representation passed. This supports distinguishing native canonical record identity from the digest of a particular transported artifact. Explicit expected attempt, generation and output values should replace shared synthetic defaults in tests claiming an independently supplied comparison.

### Proposal reservation versus execution-attempt identity

ARP's reference `claim_once` reserves a proposal under a receiver-scoped persistent database key. Repeated delivery, including reserialization of the same record, was refused by the same receiver sharing the original store. A different receiver or a receiver with a separate empty store could reserve the proposal. In a separate offline comparison, BoundaryAttest distinguished three signed attempt/generation pairs referring to identical proposal and output evidence.

These mechanisms address complementary questions: whether a receiver has already reserved a proposal, and which reported execution attempt a receipt describes. A rule limiting attempts must be separately established under an applicable trusted authorization scope. Neither mechanism alone demonstrates exactly-once execution, concurrent safety, global replay protection, or actual external effects.

### Integrity versus completeness

The local release-journal experiments showed that removing a final observation can leave the retained authenticated prefix valid. Removing all observations can produce an empty view rather than proof that no execution occurred. Editing or reordering observations, or removing a required predecessor while retaining its successor, was rejected in the tested conditions.

Portability, local persistence and independent preservation are distinct properties. The next checkpoint/witness experiment should measure what history omissions become detectable relative to an independently retained head and what events remain unobserved. The proposed hybrid local/portable journal remains an open research direction, not an adopted specification change.

## 6. Evidence status and limitations

The review report, reproduction records, original 54-case review kit and separate attempt-test archive are retained privately by sqrrl-lab. The archived results are available for potential review or reproduction by arrangement; this public note does not distribute the private archives or represent a complete standalone replication kit.

The tested implementations and expected verdicts were already known. The work is AI-assisted replay and controlled testing of an externally authored probe, not blinded or independent human replication, independent academic peer review, production readiness, evidence of truthful deliberation, proof of real-world execution, or proof of complete histories. The external actor's identity and authority must still be established by appropriately trusted evidence.

## 7. Current disposition

- Preserve ARP's existing specification, schema, conformance inputs and reference implementation.
- Treat the BoundaryAttest PR as a promising experimental artifact and invite reciprocal review of the results.
- Keep fixture corrections and additional controls separate from a decision about the protocols' future architecture.
- Investigate independent checkpoints and independent execution evidence as distinct research questions.
- Await Meyers's response to the posted review before sharing detailed supporting materials or assuming further collaboration.

Research lead: Christopher Ryan Evans, sqrrl-lab. Probe author: Cullen Meyers, BoundaryAttest. Review and documentation prepared with AI assistance under Evans's direction.
