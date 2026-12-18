# ARP Interoperability Research Log

**Scope:** A chronological, non-normative record of external implementations, protocol exchanges, reproducibility work and technical feedback involving ARP. This log records research activity; it does not amend ARP specifications, schemas, conformance expectations or reference implementations.

**Research lead:** Christopher Ryan Evans (sqrrl-lab)

## 16 December 2026 — Initial ARP × BoundaryAttest review

Cullen Meyers opened [BoundaryAttest PR #31](https://github.com/cullenmeyers/BoundaryAttest/pull/31), a synthetic probe exploring the boundary between an ARP write-ahead commitment and a separately operated executor's attributable observation. The discussion began in [AI Lounge: “When should an AI agent system create another signed receipt?”](https://ai.lounge.ai/p/when-should-an-ai-agent-system-create-another-signed-receipt-nov-29-2026).

sqrrl-lab reviewed the probe at BoundaryAttest revision `d205642fcca4be62a53a11addf59589b84691bed`, using ARP revision `52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0`. The review identified that the selected ARP fixture was V06, an intentional Tier 1 signature-negative case, and recommended a positive V01 control, retention of V06 as a negative control, V05 as a receiver-policy modification control, explicit attempt/generation/output expectations, and separate reporting of verification layers.

The full methodology and limitations are recorded in [the initial interoperability review](2026-12-16-boundaryattest-interoperability-review.md).

## 17 December 2026 — Review incorporated into BoundaryAttest

Meyers revised PR #31 to use V01 for the positive path, retain V06 as the signature-negative control, include V05 as a policy-modification control, separate native ARP verification from executor signature and cross-protocol binding, and remove shared synthetic attempt/generation/output defaults.

At the time of the subsequent reproduction, the PR head was `c1578dfe01791c90c64ccbefa30d053ed528fe39`. The PR remained an experimental draft; neither project adopted a specification change.

## 17 December 2026 — Reproducibility package and separate reproduction

Evans supplied a frozen package containing the original review kit, attempt-binding harness, review report, reproduction notes, addendum, manifests and preserved result matrices. The original evidence was retained rather than edited to fit the revised implementation.

Meyers publicly documented a separate reproduction in the AI Lounge discussion and created a separate BoundaryAttest reproduction branch. His report states that:

- both supplied ZIPs matched the supplied SHA-256 manifest;
- the main review kit's internal manifest verified 105/105 files and the attempt package verified 10/10;
- the preserved 54-case matrices and attempt matrices were byte-identical across their original runs;
- native ARP V01, V05 and V06 verification/policy results reproduced;
- receiver-scoped `claim_once` behavior reproduced; and
- the A1/B1/A2 attempt-generation grid produced three matching tuples and six cross-tuple rejections.

The reproduction branch head was `0b7bb2af38890639a3c0844e5491c594654bbd45`, with ARP pinned to `52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0` and the BoundaryAttest implementation baseline at `c1578dfe01791c90c64ccbefa30d053ed528fe39`. Its [reproduction workflow](https://github.com/cullenmeyers/BoundaryAttest/actions/runs/50181160896) completed successfully. The workflow installed the pinned ARP reference, ran the native verification and reservation script, ran the revised BoundaryAttest layer/attempt comparison, and ran the BoundaryAttest test suite.

Meyers independently reimplemented the key comparisons in the separate branch rather than copying the private sqrrl-lab harness into the public repository. This is a developer-run separate reproduction by the BoundaryAttest author, not unaffiliated third-party replication of ARP.

## 17 December 2026 — Runtime outcome-validation gap discovered and corrected

The separate reproduction exposed a runtime validation gap in the revised TypeScript helper: a JavaScript caller could omit `outcome`; the claim constructor accepted the missing value, and the failure occurred later when JCS signing rejected the resulting `undefined` value. This was not a cryptographic or cross-protocol binding failure. It was a mismatch between a compile-time TypeScript requirement and runtime input validation.

Meyers corrected the helper in [BoundaryAttest commit `de1a40325a0934cf94312b1ac4c77aa5861780d1`](https://github.com/cullenmeyers/BoundaryAttest/commit/de1a40325a0934cf94312b1ac4c77aa5861780d1). The helper now checks that `outcome` is one of `succeeded`, `failed` or `unknown` before constructing the claim. A regression test exercises the missing-value case. The PR's full CI run #96 completed successfully.

## 17 December 2026 — sqrrl-lab follow-up review

A focused source and workflow review of the reproduction and corrective commit found:

1. **The runtime guard is correctly placed.** It rejects a missing or non-enumerated outcome before the claim is constructed and before signing can be attempted.
2. **The reproduction supports the reported discrepancy.** Its pre-fix JavaScript call omits the `outcome` property, observes constructor acceptance, and then observes JCS signing rejection. The corrective PR test supplies `undefined` explicitly; the function observes the same missing value in either case.
3. **One test-coverage refinement remains.** The new test is titled “missing or invalid outcome,” but its assertion exercises only `undefined`. The implementation's allowlist check also rejects invalid strings, but a separate invalid-string test would make that branch explicit.
4. **One reproducibility safeguard could be stronger.** The reproduction workflow checks that `c1578dfe` is an ancestor of its branch head, rather than asserting an exact source revision. The reviewed branch comparison shows that the changes after `c1578dfe` add only the workflow and two reproduction scripts; no BoundaryAttest implementation files changed in that reproduction branch. Thus the reviewed run used the intended source baseline, but an exact source-tree or source-path-diff assertion would protect future runs against accidental drift.
5. **Adjacent runtime hardening is outside this correction.** The helper dereferences `options.execution` before checking that it is a non-null record. A malformed untyped JavaScript call could therefore produce a generic TypeError. This is not shown to permit an invalid receipt and is not a defect in the specific `outcome` correction, but could be considered if the helper is intended as a robust JavaScript-facing boundary.

No blocking defect was identified in the narrow outcome-validation correction by this source-level review. The review checked Cullen's published workflow, reproduction scripts, commit diff, current PR state and CI metadata; sqrrl-lab did not independently rerun his reproduction workflow in this follow-up.

Detailed findings: [BoundaryAttest follow-up review (17 December 2026)](2026-12-17-boundaryattest-follow-up-review.md).

## Current disposition at the time of this entry

- BoundaryAttest PR #31 was open and in draft status at `de1a40325a0934cf94312b1ac4c77aa5861780d1`, with 16 commits and eight changed files.
- PR CI run #96 was successful.
- The ARP specification, schema, conformance records and reference implementation were not changed.
- The hybrid local/portable journal architecture and independently preserved checkpoints remain open research questions.
- The next useful technical exchange is to acknowledge the runtime fix, suggest the small regression-test and exact-pin refinements, and invite further criticism without treating the draft probe as a standardized integration.

## Attribution

- **Cullen Meyers / BoundaryAttest:** authored the external-executor probe, conducted the separate reproduction, identified the runtime outcome-validation gap, and implemented the correction.
- **Christopher Ryan Evans / sqrrl-lab:** authored ARP, supplied the frozen reproducibility package, conducted the initial and follow-up reviews, and maintained the ARP research record.
- **AI assistance:** used for analysis, test review and documentation under the research lead's direction.

This record documents reciprocal technical work. It does not imply a formal joint project, co-authorship agreement, endorsement of either protocol in full, or adoption of a shared specification.

## 18 December 2026 — Follow-up refinements incorporated and verified

Meyers responded to Evans's follow-up in the [AI Lounge discussion](https://ai.lounge.ai/p/when-should-an-ai-agent-system-create-another-signed-receipt-nov-29-2026), reported that he had incorporated both non-blocking recommendations, and expressed interest in reviewing a separate independent-checkpoint experiment. A fresh source and GitHub Actions metadata check on 18 December confirmed the following.

| Item | Pinned evidence | Finding |
| --- | --- | --- |
| Unsupported outcome regression | [PR head `69f017581a74a633f5a5d1446a1cd42056778fcc`](https://github.com/cullenmeyers/BoundaryAttest/commit/69f017581a74a633f5a5d1446a1cd42056778fcc); [test source](https://github.com/cullenmeyers/BoundaryAttest/blob/69f017581a74a633f5a5d1446a1cd42056778fcc/tests/arpExternalExecutorInterop.test.ts) | A separate test supplies `"completed"` and expects the runtime allowlist error. The existing undefined-value test remains and its title now describes the missing-outcome case. |
| Reproduction source guard | [Reproduction head `24cdb4b106a96c3057c11dac1695554b4ea47743`](https://github.com/cullenmeyers/BoundaryAttest/commit/24cdb4b106a96c3057c11dac1695554b4ea47743); [workflow source](https://github.com/cullenmeyers/BoundaryAttest/blob/24cdb4b106a96c3057c11dac1695554b4ea47743/.github/workflows/arp-review-reproduction.yml) | The workflow retains the ancestry check and adds a tracked-file diff against `c1578dfe`, excluding only its reproduction workflow and reproduction-script directory. |
| Corrected PR CI | [CI #99 — run 50229112080](https://github.com/cullenmeyers/BoundaryAttest/actions/runs/50229112080) | GitHub reports successful completion at PR head `69f01758`. |
| Hardened reproduction CI | [ARP review reproduction #5 — run 50229111677](https://github.com/cullenmeyers/BoundaryAttest/actions/runs/50229111677) | GitHub reports successful completion at reproduction head `24cdb4b1`. |

The new source-equality guard is:

```sh
BASELINE=c1578dfe01791c90c64ccbefa30d053ed528fe39
git merge-base --is-ancestor "$BASELINE" HEAD
git diff --exit-code "$BASELINE" HEAD -- . \
  ':(exclude).github/workflows/arp-review-reproduction.yml' \
  ':(exclude)reproduction/arp-review-2026-12-17/**'
```

The actual baseline-to-reproduction-head comparison also showed changes only to those three reproduction files. This resolves the specific source-drift safeguard recommendation. It does not establish a fully hermetic build or freeze every external service and toolchain dependency.

**The two runs exercise different revisions for different purposes.** The hardened reproduction continues to use the pre-outcome-fix BoundaryAttest implementation baseline `c1578dfe01791c90c64ccbefa30d053ed528fe39`, with ARP pinned to `52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0`. The corrected PR is tested separately at `69f017581a74a633f5a5d1446a1cd42056778fcc`. The reproduction must not be described as a replay of that corrected head.

The refinement commits were recorded at 05:02 UTC on 18 December (shortly after midnight Eastern). At the time of this check, PR #31 remained open, draft, and unmerged. Both non-blocking recommendations from the 17 December follow-up are now addressed in source. The adjacent malformed-`execution` runtime hardening remains outside the PR's stated scope.

**Verification limit:** This update inspected source, commit comparisons, current PR/branch metadata, and the matching GitHub Actions run conclusions. It did not rerun the tests or inspect full execution logs. Successful runs are attributed to Meyers's published workflows. This is not unaffiliated replication or an approval to merge.

### Revision attribution clarification

The runtime outcome guard was introduced in [`05e722656f1a4323b09c50383f37bcf4a79c1d7b`](https://github.com/cullenmeyers/BoundaryAttest/commit/05e722656f1a4323b09c50383f37bcf4a79c1d7b). Its immediate successor [`de1a40325a0934cf94312b1ac4c77aa5861780d1`](https://github.com/cullenmeyers/BoundaryAttest/commit/de1a40325a0934cf94312b1ac4c77aa5861780d1) added the missing-outcome regression test. References in the 17 December entry and review to correction “in `de1a4032`” identify the reviewed head containing both changes, rather than the individual commit that introduced the guard.

This clarification preserves the original review and does not change its technical conclusions. The earlier “Current disposition” section is a dated historical snapshot, not the latest status.

## 18 December 2026 — Independent-checkpoint experimental protocol drafted

Evans authorized formalizing the next experiment after the reciprocal review. The resulting [ICP-EXP-001 protocol, version 0.1](2026-12-18-independent-checkpoint-experiment-protocol.md) is a **design-review draft**, with hypotheses, trust boundaries, a proposed checkpoint sidecar, required verifier outputs, a case matrix, scoring rules, and a reproducibility plan.

The initial experiment compares:

1. a journal without a checkpoint;
2. a journal plus a producer-held signed checkpoint; and
3. the same original checkpoint retained outside the producer's write authority.

The proposed central fixture follows Meyers's suggestion: two histories that both pass native verification, with only one agreeing with the selected independent checkpoint. The pinned ARP release journal allows at most two receipts, so the fixture uses a shared `dispatch_started` receipt followed by either `callback_returned` or `callback_raised`. A checkpoint after the first receipt is an explicit limited-coverage control; it cannot resolve differences confined to the second receipt.

The protocol isolates agreement with a previously retained commitment. It does not claim latest-history freshness, complete recording of external events, truthful execution reports, or a determination of responsibility. The connection to Computational Accountability is preservation and assessment of evidence within a declared boundary.

The draft received AI-assisted internal methodological and adversarial review. **No checkpoint harness has been implemented or executed, no predicted verdict is reported as an experimental result, and Cullen has not yet reviewed this draft.** The next step is external design criticism, followed by a frozen reviewed revision and a separately versioned implementation. No ARP or BoundaryAttest specification change is adopted.
