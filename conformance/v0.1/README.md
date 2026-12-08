# ARP v0.1 receiving-agent experiment

On 8 December 2026, the Python reference verifier matched all seven frozen verdicts. A separate Node.js implementation matched six on its first run. After a clarification to ARP-0002 §3.1, it matched all seven on the same inputs. The disagreement identified a decision the original manuscripts left to interpretation: whose chain the receiver should check when the signer changes.

## What the receiver saw

The index specifies a record, a trusted public-key directory, receiver-held history and a named local policy for each case. The records use SHA3-512 and ML-DSA-65. The producer generated fresh demonstration keys and committed the public verification material. The examples use synthetic actions. Tier 1 checks integrity and identity. Tier 2 is the receiving agent’s decision under the published example policy. A Tier 1 failure ends that case before Tier 2.

| Case | What changes | Expected and Python | Independent first run | After clarification |
| --- | --- | --- | --- | --- |
| V01 | Signed proposal to prepare a local draft | Pass, accept | Pass, accept | Pass, accept |
| V02 | Insert the single word “second” in V01’s action and retain the original hash and signature | Fail at 1, hash | Fail at 1 | Fail at 1 |
| V03 | A second enrolled signer acknowledges the draft and links to V01, which the receiver holds | Pass, accept | **Fail at 4** | **Pass, accept** |
| V04 | Present the exact V03 record and keys with an empty held chain | Fail at 4, continuity | Fail at 4 | Fail at 4 |
| V05 | Signed calendar proposal with four intact trace segments and “routine calendar update” as its NI ground | Pass, modify | Pass, modify | Pass, modify |
| V06 | Flip one signature byte in V01 while retaining the valid record hash | Fail at 2, signature | Fail at 2 | Fail at 2 |
| V07 | Present V01 unchanged with its real key enrolled to another agent | Fail at 3, key authority | Fail at 3 | Fail at 3 |

V05 comes from the Python calendar demo. A valid record establishes who signed those grounds. The receiving agent’s example policy asks for grounds addressing the affected participant, so its verdict is `modify`. The experiment reports that decision offline. It sends no calendar invitation. The keyword rule is specified so other implementers can reproduce this example. [Public policy](inputs/POLICY.md)

## How the independent test was run

1. The implementer received the two original manuscript drafts and exact schema from [the baseline revision](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/tree/08a864cd5b648e98a2dad5892f871bd8c280239a). It recorded its interpretations before seeing the records. The producer, Python verifier, project implementation notes and expected verdicts were withheld. The separate session worked in its assigned directory on the same machine. [Pre-fixture interpretations](evidence/interpretations.md)
2. The organizer froze the seven inputs and expected verdicts in Git. The implementer then received only the public inputs, the policy and the required output format. It used Node.js 24.22.3, OpenSSL 3.5.9 and its own verifier. Its first interpretation maintained a separate chain for each agent, so V03 failed when the signer changed. [Frozen expectations](expected.json) · [Original fixtures commit](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/commit/bb5a840c58329dc00378dfc0cef0cfced189f33f) · [First run](evidence/first-pass.json) · [Exact first implementation](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/tree/e469dc4f5fa45a67fc9081232d30da12b147c254/conformance/independent)
3. The organizer froze that result and gave the same implementer one new paragraph. Under the handoff profile the receiver selects one ledger. A subsequent record can have a different authorized signer and must extend that ledger’s head or match its own existing position. A referenced predecessor missing from the receiver’s history, or a conflicting child, still fails at step 4. The implementer received no expected verdicts, reference code or score. Only V03 changed outcome. The written clarification is now in ARP-0002 §3.1. [Exact amendment and version notes](evidence/version-notes.md) · [Second run and input fingerprints](evidence/second-pass.json) · [Exact second implementation](https://github.com/sqrrl-lab/Agent-Reasoning-Provenance_ARP_Hyperion_CoRI/tree/a27ec0cedd048d5ce959aa8b500c7422f076bd13/conformance/independent)

This demonstrates that two software implementations can reproduce these seven receiver verdicts under one policy and one trust model. Both implementers were OpenAI Codex sessions. An unaffiliated team has yet to replicate the experiment. The vectors cannot establish that an agent’s account was sincere, that the entire history was supplied, or that any action was performed. Independent key enrollment, external witnesses, other signature algorithms, and further policies need their own evidence.

## Reproduce the results

From the repository root, install the Python reference as in the [project README](../../README.md#run-a-signed-handoff). Then run:

```sh
python conformance/check_vectors.py
```

For the independent verifier, use Node.js 24.22.3. These commands run its 25 synthetic checks, score the seven public records and save the machine-readable observations in a temporary directory.

```sh
npm ci --prefix conformance/independent --ignore-scripts
node conformance/independent/selftest.mjs agent-reasoning-provenance-0.1.schema.json conformance/v0.1/inputs/POLICY.md
results_dir=$(mktemp -d)
node conformance/independent/verify.mjs conformance/v0.1/inputs/index.json agent-reasoning-provenance-0.1.schema.json > "$results_dir/results.json"
python conformance/check_vectors.py --observed "$results_dir/results.json"
```

For a fresh blind replication, give the implementer only the two specifications, schema and [public inputs](inputs/). Withhold this report, the expected file, implementation notes and both existing verifiers until the candidate’s code and observations are frozen. Record the exact source revision and any assumptions before scoring. Historical run logs refer to the original isolation-directory layout.

Experimental design and editorial record prepared by OpenAI Codex under the direction of Christopher Ryan Evans, 8 December 2026. The separate OpenAI Codex implementation session authored the independent verifier and its observations.
