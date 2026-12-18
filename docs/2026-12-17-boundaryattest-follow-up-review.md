# ARP × BoundaryAttest: follow-up reproduction and runtime-validation review

**Research record — 17 December 2026**

**Status:** Focused source and workflow review of Cullen Meyers's separate reproduction and the corrective commit in BoundaryAttest PR #31. No ARP or BoundaryAttest specification change is proposed or adopted here.

## 1. Purpose and provenance

After sqrrl-lab supplied the frozen review and attempt-binding packages, Meyers conducted a separate reproduction against the revised BoundaryAttest fixture and publicly documented the results in [the AI Lounge discussion](https://ai.lounge.ai/p/when-should-an-ai-agent-system-create-another-signed-receipt-nov-29-2026).

This follow-up has two purposes:

1. assess the reproducibility method and the new evidence reported by Meyers; and
2. review the runtime-validation correction he added to PR #31 before considering the experimental probe ready for merge.

### Pinned revisions and runs

| Item | Revision / result |
| --- | --- |
| ARP source | [`52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0`](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/tree/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0) |
| BoundaryAttest baseline used by the separate reproduction | [`c1578dfe01791c90c64ccbefa30d053ed528fe39`](https://github.com/cullenmeyers/BoundaryAttest/tree/c1578dfe01791c90c64ccbefa30d053ed528fe39) |
| Separate reproduction branch head | [`0b7bb2af38890639a3c0844e5491c594654bbd45`](https://github.com/cullenmeyers/BoundaryAttest/tree/0b7bb2af38890639a3c0844e5491c594654bbd45) |
| Reproduction workflow | [Run #4 — ARP review reproduction](https://github.com/cullenmeyers/BoundaryAttest/actions/runs/50181160896) |
| Corrective PR head | [`de1a40325a0934cf94312b1ac4c77aa5861780d1`](https://github.com/cullenmeyers/BoundaryAttest/commit/de1a40325a0934cf94312b1ac4c77aa5861780d1) |
| PR status at review | [PR #31](https://github.com/cullenmeyers/BoundaryAttest/pull/31), open and draft; 16 commits, eight changed files |
| PR CI | Run #96, completed successfully |

## 2. What the separate reproduction reports

Meyers states that he verified the supplied handoff before running the comparison:

- both supplied ZIPs matched the entries in `SHA256SUMS.txt`;
- the main review kit's internal manifest verified 105/105 files;
- the attempt package verified 10/10 files; and
- both preserved 54-case matrices and both preserved attempt matrices were byte-identical across their original runs.

He reports that he independently reimplemented the key comparisons in a separate public reproduction branch rather than copying the private sqrrl-lab harness into BoundaryAttest.

The fresh run reported:

| ARP fixture | Native Tier 1 | Receiver policy |
| --- | --- | --- |
| V01 | Pass | Accept |
| V05 | Pass | Modify |
| V06 | Fail at signature step 2 | Not evaluated |

It also reproduced the receiver-scoped `claim_once` distinction: repeated V01 reservation was refused for the same receiver using the shared store, while a different receiver or separate store could accept it.

On the BoundaryAttest side, the A1/B1/A2 attempt-generation comparison produced three matching tuples and six cross-tuple substitutions rejected with `execution_binding_mismatch`. Multiple individually valid receipts did not establish whether multiple attempts were authorized.

These results are reported by Meyers and recorded in his successful [GitHub Actions reproduction run](https://github.com/cullenmeyers/BoundaryAttest/actions/runs/50181160896). They are a separate developer-run reproduction by the BoundaryAttest author, not unaffiliated third-party replication of ARP or production evidence of external execution.

## 3. Reproduction-method review

The workflow uses a separate branch, checks out the pinned ARP commit, sets up Node.js 24 and Python 3.12, installs/builds BoundaryAttest, installs the pinned ARP reference with hash-checked requirements, runs the native ARP/claim-once comparison, runs the revised BoundaryAttest layer/attempt comparison, and runs the BoundaryAttest test suite. The workflow requests read-only repository contents permission. All recorded steps in run #4 completed successfully.

The reproduction branch was six commits ahead of `c1578dfe`. A GitHub comparison of those revisions showed exactly three added files:

- `.github/workflows/arp-review-reproduction.yml`;
- `reproduction/arp-review-2026-12-17/arp_native.py`; and
- `reproduction/arp-review-2026-12-17/ba_revised.mjs`.

No BoundaryAttest implementation source files changed between the pinned baseline and that reproduction branch head. This supports the conclusion that the run tested the intended `c1578dfe` implementation while keeping the reproduction scripts separate.

**Reproducibility hardening opportunity:** the workflow's current guard runs `git merge-base --is-ancestor c1578dfe... HEAD`. That proves the pinned commit is an ancestor, not that the implementation source remains identical to it. The `BA_PIN` constant in the script is printed as metadata but is not itself enforced. The reviewed run is supported by the source comparison above; future runs would be stronger if the workflow also asserted that relevant implementation paths are unchanged from the pinned revision, or built from a separate checkout of the exact source commit.

## 4. Runtime outcome-validation issue

### Observed pre-fix behavior

The separate JavaScript reproduction omitted the `outcome` property when calling `createArpExecutorClaim()`. The TypeScript declaration required an outcome, but JavaScript does not enforce that type annotation at runtime. Before the correction, the constructor accepted the missing value and returned a claim containing `undefined`. The later JCS signing operation rejected that value because it is not a JSON value.

This was a runtime input-validation gap, not a cryptographic signature failure or cross-protocol binding failure.

### Corrective change

In [commit `de1a4032`](https://github.com/cullenmeyers/BoundaryAttest/commit/de1a40325a0934cf94312b1ac4c77aa5861780d1), `createArpExecutorClaim()` now checks the value against the runtime allowlist before constructing the assertion:

```typescript
if (!(OUTCOMES as readonly unknown[]).includes(options.outcome)) {
  throw new Error("outcome must be succeeded, failed, or unknown");
}
```

The check appears after the ARP fixture and execution identity checks but before the assertion object is constructed and before the receipt-signing function can be called. It rejects `undefined`, `null`, and values outside the three allowed strings. The output rules for known and unknown outcomes remain separate and follow this guard.

### Regression-test review

The new test deliberately bypasses the TypeScript type system using:

```typescript
outcome: undefined as unknown as "succeeded"
```

It confirms that claim construction throws the expected runtime validation error. This is an appropriate way to exercise a runtime boundary from a TypeScript test; property access observes `undefined` whether the property is absent or explicitly set to `undefined`.

One small coverage mismatch remains: the test title says “missing or invalid outcome,” but the test body only exercises the missing/undefined case. The allowlist implementation also rejects an unsupported non-empty string, but a separate assertion such as `"completed" as unknown as "succeeded"` would directly test that invalid-enum branch. This is a non-blocking test-coverage refinement; the implementation check itself is correctly structured.

### Adjacent, out-of-scope hardening

The helper dereferences `options.execution.attempt_id` before checking that `options.execution` is a non-null record. A malformed untyped JavaScript call that omits or nulls `execution` would therefore produce a generic TypeError rather than the helper's explicit validation message. This is separate from the outcome issue and is not shown to permit creation or signing of an invalid claim. It is a possible future runtime-contract improvement if this fixture helper is intended to serve as a robust JavaScript-facing API.

## 5. Assessment

The outcome-validation correction is appropriate for the reported failure:

- it validates the runtime value against an explicit allowlist;
- it fails before claim construction and signing;
- it preserves the existing outcome semantics; and
- the PR's CI run #96 completed successfully after the change.

No blocking defect was identified in this narrow correction by source inspection. The two recommended refinements are to test an unsupported non-empty outcome string explicitly and to strengthen the separate reproduction workflow's source-pin guard. The adjacent `execution` object check is outside the scope of this correction.

The follow-up review inspected the current source, the two reproduction scripts, the reproduction workflow, the GitHub comparison between the reproduction branch and its declared baseline, and the recorded GitHub Actions results. **sqrrl-lab did not independently rerun the reproduction workflow in this follow-up.** The execution results described above remain attributed to Meyers's run.

## 6. Disposition and remaining questions

- Retain the corrected outcome validation in the experimental PR.
- Consider the invalid-string regression test and stronger exact-source pin assertion before treating the reproduction machinery as durable.
- Do not interpret a passing executor signature or cross-protocol binding as native ARP verification, receiver authorization, or proof of external effects.
- Keep proposal reservation, attempt identity, authorization/count policy, and actual execution evidence as distinct questions.
- Preserve the original ARP and BoundaryAttest revisions and all original result matrices.
- Continue to treat independent checkpointing and history completeness as a separate research direction.
- Make no ARP specification, schema or reference-implementation change on the basis of this follow-up alone.

## 7. Attribution

Cullen Meyers authored the BoundaryAttest probe, performed the separate reproduction, identified the runtime outcome-validation gap, and implemented the correction. Christopher Ryan Evans supplied the frozen review package and conducted the follow-up source/workflow review. AI assistance was used for analysis and documentation under Evans's direction.

This review is a focused technical assessment, not a formal GitHub approval, independent human replication, production audit, or endorsement of the entire BoundaryAttest protocol.
