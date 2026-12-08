# Independent runner versions

**0.1.0, blind first pass.** A separate OpenAI Codex session implemented the signature, hashing, trace, schema, authority and policy interpretations in `interpretations.md`. For step 4 it selected the last held record for the same agent and rejected an already-held record. Seventeen independently generated smoke cases passed before running the public set. The exact source and result fingerprints are in `first-pass.json`.

**0.1.1, proposed step 4 clarification.** The same implementer received the following text after freezing the first pass, without the reference source, expected answers, or scoring feedback.

> The receiver explicitly selects the history against which it verifies a record. In the published handoff profile, the supplied held chain is one ordered ledger. A record may extend its current head even when the signer changes, provided its own identity and key pass the preceding checks. An already-held link may be verified in its recorded position. Report step 4 failure for an unknown predecessor, a conflicting link or inconsistent held history. This rule does not join separate ledgers or establish global completeness.

The runner now verifies each line of the selected ledger, maintaining its current head and an index of verified positions. A new candidate must extend that head. A known candidate may match its existing position, while duplicate or conflicting entries in the held history still fail. Each signer's registry enrollment, key validity and signature are checked on the record it signed. The record hash and identifier identify an existing position, together with its predecessor. Re-verifying that position only yields a verification result.

The revised synthetic suite covers a transition between two independently generated enrolled keys, interior and head membership, unknown predecessors, an alternative child of an older link, identifier conflict, and damaged, duplicated or reversed history. All 25 synthetic cases passed before rerunning the public input. This release changes step 4, its documentation, the smoke tests and the runner version. The public inputs, dependency versions, and the original blind interpretation are held fixed.

From the experiment directory install dependencies with `npm ci --prefix implementation --ignore-scripts`. Reproduce the public stdout with:

```sh
node implementation/verify.mjs inputs/index.json specifications/agent-reasoning-provenance-0.1.schema.json
```

Run the synthetic suite separately with:

```sh
node implementation/selftest.mjs specifications/agent-reasoning-provenance-0.1.schema.json inputs/POLICY.md
```
