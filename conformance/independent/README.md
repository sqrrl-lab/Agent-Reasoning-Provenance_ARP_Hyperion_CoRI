# Independent ARP interoperability runner

A separate OpenAI Codex session implemented this Node.js research probe from the two original ARP manuscripts, their Draft 2020-12 schema, and the experiment's public input contract. The session had no reference implementation, producer profile, expected results, or fixture signing keys. The implementers share a model family and experimental environment. The [experiment report](../v0.1/README.md) links the blind interpretations, both sets of observations and the original implementation snapshots.

## Run

Use Node.js 24.22.3 with its OpenSSL 3.5.9 backend. Install the pinned dependencies from this directory with `npm ci --ignore-scripts`. Then run the CLI with the public index and the original schema as its two arguments.

```sh
node verify.mjs ../v0.1/inputs/index.json ../../agent-reasoning-provenance-0.1.schema.json
```

The synthetic smoke tests use fresh in-memory signing keys and check all seven failure stages, all four policy decisions, and unsupported policy handling. Run them independently of the public score.

```sh
node selftest.mjs ../../agent-reasoning-provenance-0.1.schema.json ../v0.1/inputs/POLICY.md
```

Each stdout row has a case identifier, a boolean `tier1`, the first numeric `failed_step` or null, and the policy decision or null. The CLI writes JSON Lines diagnostics to stderr, including the zero-based trace position when it can localize a break. A completed batch exits 0 even if some records fail verification. A malformed batch control file or schema exits 2. An unrecognized or changed receiver policy produces a null Tier 2 result and a diagnostic after a successful Tier 1 result. The reusable synchronous entry point `runIndex(indexPath, schemaPath)` returns both arrays.

The index directory contains `POLICY.md`, with the exact public text associated with `handoff-example-1`. The implementation pins that document's SHA-256 fingerprint. Paths for each record, public-key registry, and held JSONL history resolve relative to the index directory. Each file must be a regular UTF-8 file of at most 4 MiB. The runner rejects duplicate JSON members, unpaired surrogates, invalid Base64 and unsupported integer ranges. It accepts finite binary64 numbers and requires integral results to be safe ECMAScript integers.

## Supported evidence

- The record uses SHA3-512 and pure ML-DSA-65 with the default empty context. The implementation uses RFC 8785 `canonicalize`, the actual supplied schema through Ajv 2020 with format checks, and Node's OpenSSL-backed signature verifier.
- The public-key registry is an input trusted by the receiver. It supplies raw 1,952-byte public keys, agent enrollments and inclusive optional time bounds. An absent or null endpoint is open. Timestamps use RFC 3339 with explicit numeric offset or Z. Leap seconds are outside this runner's time representation.
- Under the proposed ARP-0002 clarification, the receiver selects one ordered ledger, starting at genesis. Each held entry is independently verified before advancing its head. A new record may extend that head across a change of authorized signer. An already-held record can be verified in its recorded position. Conflicting identifiers, unknown predecessors, out-of-order or repeated history entries, and branches from older positions fail. The selected history does not establish whether a third party withheld records outside it.
- A trace verifies the links between signed content digests, with the first mismatch reported by ordinal. The input format supplies no raw segment text to authenticate. A schema-valid unfamiliar scheme receives the same integrity checks.
- The local registry enrolls agent signing keys. The public experiment supplies no principal-role keys, authority-token verifier, producer policy cards, or external witness proofs. A record presenting any of these verification requirements fails at step 6. A plain authority-basis string remains an authenticated producer claim. Agent attestation is noted without making a runtime-identity claim.
- Tier 2 implements only the published receiver policy. The output is an unsigned observation for an offline experiment. It does not authorize actions or attest to runtime ordering, private model computation or real-world consent.

Preserve the public data, schema, frozen run, interpretive notes and dependency lockfile when reproducing a result.
