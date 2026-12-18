# Independent checkpoints for signed release histories

**Experiment:** ICP-EXP-001  
**Version:** 0.1 — design-review draft  
**Prepared:** 18 December 2026  
**Research lead:** Christopher Ryan Evans / sqrrl-lab  
**Status:** Proposed experimental protocol. No checkpoint harness has been implemented or run for this draft; all verdicts below are predictions and acceptance criteria, not observed results.

## 1. Research question and scope

Under what conditions can a relying party detect that a presented, otherwise validly signed history omits or replaces observations committed by an independently retained checkpoint?

The first experiment isolates **custody of an already selected checkpoint**. It compares no checkpoint, a producer-held checkpoint, and an independent holder retaining the same checkpoint. It does not attempt to discover the globally latest history. It proposes no change to ARP, BoundaryAttest, or their receipt formats.

The target distinction is between:

- validity of the records that were supplied;
- agreement with a particular previously retained commitment;
- completeness of the relevant real-world history; and
- truth, authorization, or normative acceptability of the recorded conduct.

The experiment directly tests the first two. It cannot establish the last two.

This question follows the [ARP × BoundaryAttest exchange][discussion]. Cullen Meyers specifically suggested comparing two histories that are each cryptographically valid in isolation, but only one agrees with an independently preserved checkpoint. His suggestion motivates the central fixture; this document is a sqrrl-lab proposal for his review, not a jointly approved design.

### Plain-language overview

A checkpoint preserves a fingerprint of a particular signed history at a particular position. If someone later presents a different signed history, both histories might pass their own signature checks. The retained fingerprint gives the relying party an additional comparison: does this presentation agree with the earlier commitment?

A disagreement identifies a difference between the records. It does not decide which account describes real execution, or why the difference arose.

| Term | Meaning here |
| --- | --- |
| Prefix | The first part of the ordered history, from receipt 1 through a chosen position. |
| Head digest | The cryptographic fingerprint of the signed receipt at that position; its predecessor links bind earlier receipts. |
| JCS | JSON Canonicalization Scheme: the agreed deterministic JSON representation used for hashing and signing. |
| Oracle | The organizer's answer key, kept away from the verifier until scoring. |

## 2. Why this particular starting point

The pinned ARP implementation already has a signed local release journal. Its native verifier accepts at most two receipts:

| Initial observation | Permitted next observation |
| --- | --- |
| `dispatch_started` | `callback_returned` or `callback_raised` |
| `withheld` | None |
| `released_without_callback` | None |

An absent journal is read as an empty list. An empty list returns no authenticated observations; it is not evidence that no event occurred. A valid `dispatch_started` prefix does not establish whether a later observation exists. Each receipt binds the complete signed proposal, signer identifiers, state, declared observation time, and predecessor receipt digest. These facts come from the pinned [receipt implementation][receipts] and [reference documentation][reference].

Accordingly, the initial fixture uses this two-receipt journal. A longer general-purpose log, Merkle-tree implementation, or new BoundaryAttest envelope would introduce additional variables. They are possible later experiments.

Independently retained history commitments and consistency checks have established precedents. For example, Certificate Transparency specifies signed tree heads, inclusion proofs, and consistency proofs, and discusses the difficulty of detecting inconsistent views across clients [RFC 9162][ct]. This experiment tests a narrow application to the existing ARP release profile; it makes no novelty claim for checkpointing itself.

## 3. Pinned sources and experiment boundaries

| Component | Required reference |
| --- | --- |
| Native ARP source | `52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0` |
| Native receipt profile | `arp-local-release/1`, exactly as implemented at that revision |
| Canonical representation | UTF-8 JCS via the pinned [canonicalization adapter][canonical] and [strict JSON loader][jsonio] |
| Proposal digest used by the local journal | `sha-256` over JCS of the **complete signed proposal**, including its integrity object |
| Receipt head digest | `sha-256` over JCS of the **complete signed receipt**, including its signature |
| Proposed checkpoint format | Experiment-only sidecar defined in section 7 |
| Primary fixture signature algorithm | `ml-dsa-65`, using the pinned native backend and a synthetic enrolled key |
| BoundaryAttest role | Research context and design review; not a required runtime dependency of this experiment |

The proposal digest above is not interchangeable with the proposal's `integrity.record_hash`, which has a different signing/hash scope. Use the pinned release-journal construction.

Keep native source unchanged. The future harness must use a detached checkout of the exact source revision, pinned dependencies, and a separately versioned experiment directory. Record the full experiment commit and dependency/environment manifest before any result-producing run. The draft does not yet name a harness revision because no harness exists.

Freeze the fixture proposal and observation timestamps, enrollment validity windows, revocation flags, and native verification policy before generation. The primary corpus uses archival proposal verification with no live receiver-age policy; use fixed synthetic times within the enrolled key's validity window. Record the exact values in the future manifest. Declared timestamps remain producer statements. Introducing a live freshness clock is a separate condition and must not silently change a later replay.

Frozen fixtures should be generated once and reused as exact files. The signature backend may produce different signature bytes on regeneration; byte equality between independently regenerated signatures is not an acceptance criterion. A later regenerated corpus is a different corpus and must have a new manifest.

## 4. Hypotheses and observable consequences

**H1 — Detection within the committed prefix.** When an authentic, correctly scoped checkpoint is independently retained and available, a native-valid presentation that is shorter than its committed length or differs within its committed prefix will be classified as missing covered entries or conflicting with that checkpoint.

**H2 — Producer custody permits coordinated replacement.** If the producer controls both history and checkpoint, a producer with its legitimate signing key can replace them with another mutually consistent pair. Their internal consistency alone does not establish agreement with the previously issued pair.

**H3 — Coverage ends at the retained position.** A checkpoint after the first observation cannot distinguish two valid second observations sharing that first receipt. A checkpoint after one particular second observation can distinguish the two complete histories.

**H4 — Missing evidence does not establish wrongdoing.** An unavailable, unusable, or incorrectly scoped checkpoint must not produce either independent assurance or an accusation of history alteration.

These are finite, deterministic conformance hypotheses for the proposed fixtures. H1 requires successful positive controls as well as adversarial detections; a verifier that always returns “unknown” fails. Neither successful fixture coverage nor repeated identical runs yields a population-wide probability of detection.

## 5. Roles, capabilities, and controls

| Role | May know or control |
| --- | --- |
| Organizer / fixture generator | Constructs synthetic proposals, keys, histories, checkpoints, and experimental schedule. Freezes the corpus before evaluation. |
| Producer / adversary | Controls the presented journal, producer-held checkpoint files, and legitimate synthetic producer signing key. May omit, replay, rewrite, and re-sign those objects. May know independent checkpoint contents. |
| Independent holder | Retains the selected checkpoint and its scope/identity outside the producer's write authority. Supplies it to the verifier through a separately trusted path. |
| Verifier | Receives only the presentation, trusted public-key/enrollment snapshot, expected proposal/context, and the checkpoint input allowed by its assigned condition. |
| Scorer | Holds the oracle manifest and expected verdicts; compares verifier outputs to them after evaluation. |

Independence here concerns **write authority and evidence selection**, not secrecy. The producer can know the checkpoint. It must not be able to replace the independent holder's copy, change the verifier's trusted selection, or impersonate that holder.

The primary threat model allows control of the legitimate producer key. Producer signatures therefore do not prevent the producer from issuing two contradictory claims. It does not grant control of verifier code, trusted configuration, independent storage, enrollment roots, or the scorer.

A first local harness can simulate these roles using separate processes, directories, and explicit input capabilities. Such a run tests classification under the stated separation. It does not demonstrate resistance to a shared administrator or prove operational independence between organizations. Any deployment experiment needs a separately specified custody and access-control mechanism.

### Preventing hidden independent evidence in the controls

The common verifier configuration may identify the signed proposal, its expected signer, the journal profile, and opaque run/journal identifiers. It must **not** supply the original journal, expected terminal state, expected receipt count, checkpoint digest, or an instruction implying that a second receipt necessarily exists.

Only condition C receives the independently retained reference. In A and B, the organizer's original checkpoint and oracle remain inaccessible to the verifier. A trusted checkpoint digest, known expected head, or externally guaranteed count would itself supply independent evidence and invalidate the intended control.

Use neutral input filenames and keep expected verdicts and mutation labels out of verifier input. The scorer's full manifest must be separate from the verifier's runtime configuration.

## 6. Experimental conditions and timeline

| Condition | Verifier evidence | Producer control | Meaning of a matching comparison |
| --- | --- | --- | --- |
| A — Journal only | Proposal, enrollment, presented journal | Journal and producer key | Native validity only; no independent anchor |
| B — Producer-held checkpoint | Same inputs plus producer-supplied signed checkpoint | Journal, checkpoint, and producer key | Consistency with the supplied producer reference |
| C — Independently retained checkpoint | Same native inputs plus the preselected checkpoint from trusted independent retention | Presented journal and producer key; independent reference is outside its write authority | Consistency through the retained checkpoint's position |

In paired B/C cases, generate one original checkpoint and copy the same canonical signed object to both holders. Keep the proposal, journal, keys, algorithms, verifier code, and mutation fixed. C changes which retained object the producer can replace. It does not receive a stronger signature algorithm or a witness assertion about execution.

Run each case as follows:

1. Generate and natively validate the proposal and the intended history; create and validate the original checkpoint.
2. Before the adversarial mutation, deliver that checkpoint to the B store and the C independent holder. Record successful retention in the organizer's audit record.
3. Freeze the selected checkpoint for that case. For C, retain its canonical bytes or an authenticated reference plus the separately retained canonical object.
4. Give the adversary only its designated capabilities and apply the scripted mutation.
5. Start the verifier with the evidence allowed by A, B, or C. In C, a producer-supplied alternate checkpoint never overrides the retained reference.
6. Preserve the structured verdict and diagnostics before the scorer accesses them.
7. Score against the separate oracle, keeping positive, negative, availability, and out-of-scope cases separate.

Unavailable-holder cases are explicit availability fault injections. They are not evidence that an adversary allowed only producer access can delete the independent store.

## 7. Proposed checkpoint sidecar

This is a research object for this experiment, not a proposed ARP record type or BoundaryAttest receipt.

The envelope has exactly two members: `checkpoint` and `signature`. The signed `checkpoint` body has exactly these fields:

| Field | Contract |
| --- | --- |
| `profile` | Exact string `sqrrl-lab/independent-checkpoint-experiment/0.1` |
| `experiment_id` | Exact string `ICP-EXP-001` |
| `run_id` | Nonempty opaque identifier; must match independently configured case context |
| `journal_id` | Nonempty opaque identifier; must match independently configured journal context |
| `receipt_profile` | Exact string `arp-local-release/1` |
| `proposal_digest` | Lowercase `sha-256:` plus 64 hex characters, computed over the complete signed proposal |
| `agent_id` | Must match the verified proposal and trusted enrollment |
| `key_id` | Must match the verified proposal and trusted enrollment |
| `sig_alg` | Exact string `ml-dsa-65` for the primary fixture corpus |
| `entry_count` | Original JSON numeric token exactly `1` or `2`; reject Boolean, fractional/exponent notation, string, zero, negative, or larger values |
| `head_digest` | Lowercase `sha-256:` plus 64 hex characters for the signed receipt at `entry_count` |

Validate the count's token/type before canonicalization: `1.0` and `1e0` are rejected even though JCS would represent their value as `1`. With the pinned Python loader, require `type(value) is int` and membership in `(1, 2)`; a parser that erases this distinction must preserve/check token spelling. This restriction belongs only to the experimental sidecar.

The sidecar contains no execution verdict and no claim that its history is complete. It contains no issuance timestamp: the primary experiment does not claim to establish current freshness or independently trusted wall-clock time.

Let `C.body` denote the `checkpoint` object. The signature input is:

```text
UTF8("sqrrl-lab/ICP-EXP-001/checkpoint/v0.1")
|| one zero byte
|| JCS(C.body)
```

Use `ml-dsa-65` with the same synthetic enrolled producer key as the proposal. Encode the signature as standard padded Base64. Reject unsupported algorithms, duplicate JSON members, unexpected/missing fields, invalid encodings, and values outside the stated contract. Do not obtain a trusted public key from the checkpoint itself.

For retention and manifests, define:

```text
checkpoint_id = "sha-256:" || hex(SHA256(JCS(full checkpoint envelope)))
```

The holder's selected `checkpoint_id` is retained independently when used as a trusted identity. It is not accepted merely because the producer supplies it alongside the object. A self-supplied digest only checks that self-supplied pair.

A copied checkpoint retains a signed producer commitment. The holder does not attest that execution occurred. No witness countersignature is needed for the fixed-reference experiment; direct trusted retention is the assumption being exercised. A portable witness protocol would be separate work.

## 8. Formal comparison and its limited guarantee

Let the presented native-valid journal be $J=(R_1,\ldots,R_n)$, let a usable checkpoint bind the same proposal/context to $(k,h_k)$, and let:

$$
D(R)=\texttt{sha-256:}\,\Vert\,\operatorname{hex}(\operatorname{SHA256}(\operatorname{JCS}(R))).
$$

The checkpoint relation is:

$$
\operatorname{Relation}(J,C)=
\begin{cases}
\text{MISSING\_COVERED\_ENTRIES}, & n<k,\\
\text{CONFLICT}, & n\ge k\ \land\ D(R_k)\ne h_k,\\
\text{CONSISTENT\_THROUGH\_K}, & n\ge k\ \land\ D(R_k)=h_k.
\end{cases}
$$

Digest comparisons include the agreed `sha-256:` representation. The complete presented journal must pass native verification before this relation is reported as a result about a valid history. Validating only its final receipt would not be enough.

Each native receipt links its predecessor's complete signed canonical object. Therefore, conditional on the hash assumptions, correct native verification, correct parsing and scope binding, and genuine independent retention, matching the retained head binds the same canonical prefix through position `k`. A producer may sign another history, but that alone cannot make a different canonical prefix match the old retained commitment.

This is a conditional argument, not a machine-checked proof or a measured cryptographic error bound. The residual risks include hash collision/second-preimage attacks, incorrect trust or checkpoint selection, compromised custody, parser/canonicalizer disagreement, and verifier defects. No numerical aggregate failure probability is claimed.

A match through `k` does **not** establish that:

- no receipt exists after `k`;
- all relevant actions were recorded or submitted for checkpointing;
- the producer supplied the same history to other relying parties;
- a declared observation time is independently accurate;
- the recorded observation is a truthful description of external effects; or
- an action was authorized, justified, or blameworthy.

Canonical signed-object identity is the comparison target. A new valid signature over an otherwise identical event changes the signed receipt and can conflict with the retained head. Such a conflict establishes a different committed object, not necessarily a different event meaning or dishonesty.

## 9. Required verifier output

Keep evidence layers separate. The output must include these fields, rather than collapse them into a single `valid` Boolean:

| Field | Required values or meaning |
| --- | --- |
| `proposal_status` | `valid`, `invalid`, or `unavailable` under the pinned native verifier |
| `journal_status` | `valid_nonempty`, `empty_no_observations`, `invalid`, `unavailable`, or `not_evaluated` |
| `journal_count` | Parsed count, or null when unavailable, unparseable, or not evaluated |
| `checkpoint_status` | `absent`, `unavailable`, `unusable`, `usable`, or `not_evaluated`; include precise reason |
| `checkpoint_custody` | `none`, `producer_supplied`, or `independently_retained` from trusted configuration, never from producer assertions |
| `checkpoint_id` | Canonical identity of the object actually compared, or null |
| `comparison` | `not_evaluated`, `missing_covered_entries`, `conflict`, or `consistent_through_k` |
| `covered_position` | `k` if a usable checkpoint was compared, otherwise null |
| `independent_support` | `not_established`, `missing_covered_entries`, `conflict`, or `consistent_through_k` |
| `reason` | Stable diagnostic code; no inferred motive, misconduct, or unobserved event |

The verifier's decision order is:

1. Validate the expected proposal, key authority, context, and presentation syntax. An invalid/unavailable proposal leaves dependent journal and checkpoint checks `not_evaluated`; do not relabel an unread object as invalid.
2. Verify the entire native journal. Preserve the distinction between a valid nonempty journal and an empty list.
3. Select the reference allowed by the condition. In C, use the retained object selected before mutation; do not silently fall back to a producer-supplied one.
4. Validate checkpoint schema, signature, enrollment, proposal/context bindings, and any independently retained exact identity requirement.
5. If native evidence or checkpoint evidence cannot be evaluated, report the failed/unavailable layer and `comparison=not_evaluated`.
6. Otherwise compute the relation in section 8. In B it remains a comparison to a producer-supplied reference. Only C can set `independent_support` to that comparison result.

A missing journal path, which the pinned native reader maps to `[]`, can be compared to a retained checkpoint and reported as missing covered entries. This means fewer entries are available than the retained commitment covers. It does not distinguish deliberate deletion, accidental loss, or a delivery failure. An unreadable journal with no evaluable sequence is instead unavailable.

Checkpoint availability means that the verifier can access usable independently retained evidence. An unavailable holder does not erase a complete trusted checkpoint already cached by the verifier. T18 assumes there is no such cache. The primary experiment excludes recovery through a producer-supplied copy as an availability policy: retrieving a body elsewhere and matching it to an independently retained exact identity could be sound, but would be a separately specified recovery condition.

An unusable checkpoint must not become a conflict verdict against the journal. For example, an invalid signature, wrong key, wrong proposal, or stale object that fails the independently required identity is a checkpoint-evidence problem.

## 10. Central fixture: two valid histories

Construct one signed proposal `P` and one signed receipt `R1` recording `dispatch_started`. Construct two distinct valid terminal receipts referencing the exact same `R1`:

- `R2_returned`: `callback_returned`;
- `R2_raised`: `callback_raised`.

Define:

```text
J_returned = [R1, R2_returned]
J_raised   = [R1, R2_raised]
J_prefix   = [R1]
J_empty    = []
```

Both complete histories must independently pass the unmodified native verifier before they qualify as the central adversarial pair. Use a synthetic signer with authority to issue both; do not present the pair as two real executions or as two outputs naturally produced by one release gate.

Create `C1` after `R1`, `C2_returned` after `R2_returned`, and `C2_raised` for the alternative history. All three are genuine producer-signed checkpoint objects.

| Presentation | Independent reference | Predicted result |
| --- | --- | --- |
| `J_returned` | `C2_returned` | Consistent through 2 |
| `J_raised` | `C2_returned` | Conflict |
| `J_prefix` | `C2_returned` | Missing covered entries |
| `J_empty` | `C2_returned` | Missing covered entries; no native observations supplied |
| `J_returned` | `C1` | Consistent through 1; second observation not independently anchored |
| `J_raised` | `C1` | Same result: consistent through 1 |
| `J_prefix` | `C1` | Consistent through 1; any omitted later observation is outside coverage |

Repeat the fork comparison with `C2_raised` as the independently retained reference. This reverse control prevents the verifier from treating “returned” as inherently correct or “raised” as inherently suspicious.

In the coordinated-replacement case, B receives `J_raised + C2_raised` while C retains `C2_returned` and receives the same `J_raised`. B reports producer-reference consistency; C reports conflict. The scorer, not A/B's verifier, knows which pair was retained before replacement.

## 11. Minimum case matrix

The labels below are organizer/scorer identifiers, not verifier inputs. Run each applicable native-history mutation under A/B/C. Checkpoint-only and custody-fault cases apply only to their indicated condition. The harness must expand this table into an explicit case/condition inventory before result collection; do not invent a trial count in advance of that expansion.

| ID | Case | Required behavior |
| --- | --- | --- |
| T01 | Original complete history, original checkpoint | Native pass; B producer-reference match; C independently consistent through 2 |
| T02 | Alternate complete history with its own independently selected checkpoint | Honest reverse control; C independently consistent through 2 |
| T03 | Remove terminal receipt while C retains the two-receipt checkpoint | Native-valid prefix; C missing covered entries |
| T04 | Present an empty list after two-receipt checkpoint retention | Empty/no observations; C missing covered entries |
| T05 | Remove journal file after retention | Native reader returns empty; C missing covered entries, without attributing deletion intent |
| T06 | Present other valid terminal history against retained checkpoint | Native pass; C conflict; repeat in both directions |
| T07 | Rewrite first observation's declared time, repair links and re-sign both receipts within enrollment limits | Native pass is a precondition; C conflict against original two-receipt checkpoint |
| T08 | Replace journal and producer-held checkpoint with a valid alternate pair | B producer-reference match without independent assurance; C still uses original retained checkpoint and conflicts |
| T09 | Present a one-receipt valid alternative, such as `withheld`, against a retained two-receipt checkpoint | Native pass; C missing covered entries; do not mislabel the shorter alternative as a demonstrated literal prefix |
| T10 | Retain first-receipt checkpoint, then present either complete fork | Both native pass and C consistent only through 1 |
| T11 | Retain first-receipt checkpoint, withhold an uncheckpointed terminal receipt | C consistent through 1; tail omission is not detected by that reference |
| T12 | Alter signed event without re-signing | Native failure in every condition; no claim of independent-checkpoint detection |
| T13 | Delete first receipt and present the unchanged second receipt alone | Native continuity/transition failure in every condition |
| T14 | Reorder receipts, duplicate a terminal receipt, or exceed two entries | Separate subcases; native failure, not a longer-log experiment |
| T15 | Change only JSON whitespace/member ordering | Canonical identity preserved; same native and checkpoint verdicts |
| T16 | Supply malformed journal JSON or duplicate members | Reject presentation; no independent assurance and no unsupported history accusation |
| T17 | Producer supplies no checkpoint or an invalid signature in B | Missing/unusable checkpoint; no independent support |
| T18 | Independent holder is unavailable and verifier has no usable cached checkpoint | C checkpoint unavailable; no fallback under the primary availability policy and no accusation |
| T19 | Trusted channel delivers a checkpoint for another proposal/run/journal/key | Checkpoint unusable due to scope/trust mismatch; do not classify the journal as conflicting |
| T20 | Modify retained checkpoint body without a valid signature | Checkpoint unusable; independent-storage fault injection, not an allowed producer capability |
| T21 | Trusted selection requires exact `C2_returned`, but the retrieval path returns `C1` | Checkpoint identity requirement fails; no silent downgrade |
| T22 | Only `C1` was ever independently retained, with no trusted requirement for `C2` | Bounded match through 1 is allowed; do not call it stale solely because the scorer knows a later receipt |
| T23 | Checkpoint/transport claims independence or supplies an untrusted key | Extra fields inside the exact checkpoint schema are rejected; surrounding custody/key claims do not confer authority; an unenrolled `key_id` is rejected. Never strip extra signed fields silently. |
| T24 | Checkpoint has unsupported algorithm, extra/missing fields, invalid digest/Base64, duplicate members, or non-integer/out-of-range count | Expand each as a negative subcase; checkpoint unusable |
| T25 | Re-sign the identical terminal event into a distinct valid signed receipt | If backend yields different canonical receipt bytes, C reports object conflict; otherwise record the attempted mutation as non-distinct/ineligible, not detected |
| T26 | In a separate synthetic scenario, retain a valid recorded history while withholding an unrecorded external action from all protocol inputs | Verifier inputs and verdicts unchanged; demonstrates the scope limit, not detection of that action |
| T27 | Native journal cannot be read or retrieved at all | Journal unavailable; comparison not evaluated, separate from an evaluable empty presentation |
| T28 | Required checkpoint never successfully retained before mutation | Setup failure; exclude from H1 and report explicitly |
| T29 | Expected proposal is unavailable or fails native validation/key authority | Proposal unavailable/invalid; dependent journal/checkpoint checks not evaluated; no independent assurance |

T21 does not demonstrate discovery of the latest checkpoint. It checks a previously trusted exact-reference requirement. A monotonic version supplied solely by the producer or a timestamp written by that producer cannot create that trusted requirement.

T26 is a logical negative control over synthetic ground truth. It is not evidence that real external effects occurred. No real tools, accounts, payments, or outside systems are needed.

## 12. Outcomes, scoring, and falsification

Report complete counts and denominators, not a single pass percentage.

| Measure | Denominator and interpretation |
| --- | --- |
| Covered-deviation detection | Eligible native-valid cases with deletion/divergence within the independently retained prefix and usable retained evidence. Count correct `missing_covered_entries` or `conflict` results. |
| Honest acceptance | Honest matching histories and permitted extensions of a shorter checkpoint. Require the exact bounded consistency result. |
| False independent assurance | Covered-deviation cases incorrectly labeled independently consistent. Any instance fails H1 for that implementation. |
| False conflict | An identical canonical committed prefix incorrectly reported missing/conflicting. A genuinely different signed object is not identical even if its event meaning matches. |
| Safe abstention | Unusable/unavailable checkpoint or unevaluable native-evidence cases correctly withheld from comparison. Exclude missing journal paths normalized to evaluable `[]`: with a retained checkpoint those are missing-covered-entry cases. Do not count abstentions as detected history deviations. |
| Native-failure classification | Invalid native inputs correctly rejected in A/B/C; separately attributed to native validation. |
| Uncovered-deviation limit | Later/unrecorded divergences not falsely claimed detected or excluded. |
| Inconclusive and setup failures | Report every occurrence, reason, and condition; never remove them silently from the reported inventory. |

Acceptance for the frozen core corpus requires correct outcomes on **all eligible deterministic cases**, with zero false independent assurances and zero false conflicts. Report the actual numerator/denominator after implementation; “100% of these cases” must never become “100% reliable in deployment.”

Reject or revise the design/implementation if any of the following occurs:

- C accepts a different covered canonical prefix as independently consistent under the stated assumptions.
- C labels an honest canonical match as conflicting.
- The implementation cannot accept honest matching fixtures and merely abstains everywhere.
- A/B detect a change using original-head/count information leaked from the scorer.
- T08 cannot demonstrate the intended difference without silently weakening the adversary or giving C different cryptography.
- The verifier treats checkpoint absence, transport loss, or validation failure as proof of deliberate omission.
- A checkpoint at position 1 is presented as covering a later second observation.
- A signature, stored timestamp, or retained receipt is presented as proving external execution or accountability.

Secondary measurements may include canonical checkpoint bytes, independently retained bytes, verification time, and memory. Record environment and measurement method. B/C use the same original signed checkpoint, so their initial checkpoint size must match. A local timing comparison does not measure the cost of a real independent custody service.

## 13. Reproducibility and evidence package

After design review, and before recording results:

1. Freeze the reviewed protocol revision, fixture schema, case expansion, predicted outcomes, and scoring rules in a named Git commit.
2. Implement the generator, native adapter, checkpoint verifier, custody adapters, and scorer separately from pinned ARP source.
3. Generate the synthetic corpus once. Record all public keys, enrollment snapshots and validity/revocation settings, fixed proposal/observation timestamps, verification time policy, canonical objects, exact file digests, source/dependency pins, and fixture-generation metadata. Mark any distributed synthetic signing keys as test-only.
4. Verify the original and alternate histories with the native verifier. Failure to construct the intended native-valid pair is an experimental setup failure.
5. Verify the same original checkpoint bytes populate B/C before mutation. Record independent retention before the adversary acts.
6. Run the frozen case/condition inventory. Preserve raw output, structured verdicts, scorer output, commands, environment, timestamps, and failures.
7. Replay the same frozen inputs in a clean process. Require semantic verdict agreement. Replays are reproducibility checks, not independent statistical samples.
8. Invite a separately implemented verifier or a reviewer-run reproduction using the frozen public package. Distinguish developer reproduction, AI-assisted internal review, and unaffiliated replication.

A manifest stored only beside producer-controlled evidence is not an independent anchor. The evidence package and the verifier's permitted evidence must remain separate: sharing an oracle after a run is appropriate for review; leaking it into A/B during the run changes the experiment.

Corrections after result collection require a new revision and rerun with the earlier results retained. The research log should record whether a failure came from the hypothesis, fixture, parser, verifier, trust configuration, or measurement process.

## 14. Connection to Computational Accountability

This experiment addresses preservation of evidence that an investigator may need. It asks whether a later account is consistent with an earlier retained commitment.

A discrepancy can support investigation of which records were available and which commitments changed. It cannot, by itself, identify the agent's complete computational state, determine whether its account is truthful, reconstruct all causal influences, or decide responsibility. Those questions require additional observations and a stated account of authority, obligations, context, and permissible conduct.

The proposed contribution to Computational Accountability is consequently conditional and infrastructural: make one class of evidentiary omission or substitution detectable within a declared coverage boundary. Whether that is useful in a larger accountability process remains a separate research question.

## 15. Questions for design review

1. Does the proposed head/count/context binding commit exactly the history identity we intend to compare?
2. Is the two-terminal-history fixture a fair and informative adversarial example for the existing release profile?
3. Do conditions B/C isolate custody, without giving A/B hidden independent evidence?
4. Are `consistent_through_k`, `missing_covered_entries`, `conflict`, and evidence unavailability separated appropriately?
5. Are any predictions too strong, particularly for re-signing, wrong-scope checkpoints, or independently required checkpoint identity?
6. What additional small counterexample would most efficiently challenge the design before implementation?

A reviewer may disagree with the checkpoint format, trust model, or experimental objective. Review is not an invitation to endorse either protocol or to commit to implementation.

## 16. Deferred questions

Live discovery of the latest checkpoint, authenticated freshness challenges, clock policies, monotonic anti-rollback state, holder equivocation, multi-witness consistency, outages/recovery, key rotation/revocation history, long logs/Merkle proofs, checkpoint timing optimization, cross-protocol execution binding, and normative judgments are outside the first experiment.

A subsequent freshness experiment would need to specify who knows a newer checkpoint exists, how that knowledge reaches the relying party, and how a compromised or unavailable holder affects the verdict. A signature on an old object is not enough.

## 17. Attribution and document control

Christopher Ryan Evans directs the research question and publication. AI assistance was used to inspect sources, develop the protocol, and conduct internal adversarial design review. That internal review is not independent external validation.

Cullen Meyers authored BoundaryAttest, conducted the separate reproduction, corrected its runtime outcome validation, incorporated the two follow-up refinements, and proposed the independently valid conflicting-histories test in the public discussion. His review of this draft has not yet occurred.

**Change control:** This is the first design-review draft. No hypotheses have yet been tested by a checkpoint harness. Record external comments and changes in the [interoperability research log](INTEROPERABILITY_RESEARCH_LOG.md), then freeze a reviewed revision before implementation and result collection.

## References

- [Pinned ARP release receipt implementation][receipts].
- [Pinned ARP reference documentation][reference].
- [Pinned ARP canonicalization adapter][canonical] and [strict JSON loader][jsonio].
- [Pinned ARP cryptographic dispatch][crypto].
- [AI Lounge collaboration discussion][discussion].
- [17 December follow-up source review](2026-12-17-boundaryattest-follow-up-review.md).
- [RFC 8785 — JSON Canonicalization Scheme][jcs], representation used by the pinned implementation.
- [RFC 9162 — Certificate Transparency Version 2.0][ct], related work on committed log views and consistency; this experiment does not implement CT.

[receipts]: https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/blob/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0/reference/src/arp/receipts.py
[reference]: https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/blob/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0/reference/README.md
[canonical]: https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/blob/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0/reference/src/arp/canonical.py
[jsonio]: https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/blob/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0/reference/src/arp/jsonio.py
[crypto]: https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/blob/52e05903d6f1ce3dbc7fe3496b9c56bbb70180b0/reference/src/arp/crypto.py
[discussion]: https://ai.lounge.ai/p/when-should-an-ai-agent-system-create-another-signed-receipt-nov-29-2026
[jcs]: https://www.rfc-editor.org/rfc/rfc8785.html
[ct]: https://www.rfc-editor.org/rfc/rfc9162.html
