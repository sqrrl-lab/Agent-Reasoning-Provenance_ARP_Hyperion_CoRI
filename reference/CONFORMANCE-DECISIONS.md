# Conformance decisions of the reference implementation

ARP-0001 v0.1 (draft, revision 3) leaves a small number of serialization
questions open. Two independent implementations that guess differently will
each be "spec-faithful" and unable to verify each other, so this document
pins every choice the reference implementation makes. Each entry names the
specification site it resolves and the revision-history promise it relies on
(any revision of these rules is a new schema `$id`, never a silent change).

This records the choices made against revision 3. ARP-0001 revision 4 now specifies the byte encodings in entries 1–5 for the published v0.1 profile. The 8 December ARP-0002 §3.1 clarification defines how step 4 works for a receiver-selected shared ledger. The frozen cases and both cross-language runs are in the [receiving-agent experiment](../conformance/v0.1/README.md).

## 1. Canonical serialization: RFC 8785, strictly

Spec: ARP-0001 §4.1 / ARP-0002 §3.2 — "sorted keys, no insignificant
whitespace, and UTF-8 (RFC 8785 JCS recommended)".

Decision: JCS is implemented exactly (sorted keys, minimal escaping, UTF-8,
ECMAScript number formatting), and treated as mandatory. "Recommended" is
read as "the only interoperable choice"; a consumer that cannot reproduce
the producer's canonical form cannot verify the hash (ARP-0002 §3.2 says as
much), so the implementation does not offer a second canonical form.

## 2. Record hash input: the §4.1 formula, literally, with empty-string null

Spec: `hash_input = canonical_json(record \ {integrity}) || prev_record`.

Two sub-decisions:

* `prev_record` appears twice in the hashed material — once inside the
  canonical form (it is a top-level field outside `integrity`) and once as
  the explicit tail concatenation. The formula is implemented as written.
  Flagged in the debug review: confirm the double inclusion is intended, or
  scope the canonical form to exclude `prev_record`.
* At genesis, `prev_record` is null; the empty string is appended, matching
  the spec's own precedent for the ordinal-0 segment predecessor ("the empty
  string as the predecessor for ordinal zero", §3.4). Note the produced
  genesis record omits the `prev_record` field entirely rather than carrying
  an explicit JSON `null`; the two encodings hash differently, so producers
  and consumers MUST agree. The reference producer omits it. The verifier preserves the representation it receives.

## 3. Segment-chain concatenation: prefixed strings, decimal ordinal

Spec: `segment_hash = Hash(prev_segment_hash || content_digest || ordinal)`
(§3.4), with hash fields elsewhere in the record carrying `sha3-512:<hex>`
prefixes (§4.1, revision-2 defect fix).

Decision: the chained values are the algorithm-prefixed strings exactly as
they appear in the record; `ordinal` is its decimal ASCII form; the
concatenation is UTF-8 encoded before hashing. Ordinal 0's predecessor is
the empty string. The verifier additionally requires the digest prefixes to
match the record's `integrity.hash_alg`, so a mixed-algorithm trace cannot
smuggle in a foreign digest.

## 4. Signature field encoding: raw base64 on emit, `base64:` tolerated on verify

Spec: the §5 worked example writes `"signature": "base64:MIIB..."`; the
schema description says "base64-encoded" with no pattern (revision 2
deliberately left hash-format patterns off the signature).

Decision: the producer emits raw standard base64 (no prefix), per the schema
description. The verifier strips an optional `base64:` prefix before
decoding, so records following the worked-example convention still verify.
Flagged in the debug review: pin one form in the next revision.

## 5. What is signed: the `integrity.hash` string, verbatim

Spec: `record.integrity.signature = ML-DSA-65.sign(signing_key, record.integrity.hash)`
(§4.1); ARP-0002 step 2 verifies "over integrity.hash".

Decision: the signed message is the exact `integrity.hash` string
(e.g. `sha3-512:4b8d…`) encoded as UTF-8 — the hash field verbatim, prefix
included, not the raw decoded digest bytes.

Revision 5 specifies pure FIPS 204 ML-DSA with a zero-byte context for ML-DSA-65 and ML-DSA-87. The receiver pins the declared algorithm and key identifier to the same trusted public key and identity. Both identifiers sit outside the producer signature. Any change to these signed bytes requires its own version. [FIPS 204](https://doi.org/10.6028/NIST.FIPS.204)

## 6. `principal.signature` message: canonical form of the authorized action

Spec: ARP-0002 step 6 — "verify principal.signature over the authorized
action".

The message is `canonical_json(record.action)` in UTF-8. Step 6 separately checks the enrolled identity, algorithm and inclusive key window. A valid signature authenticates the action bytes under that key. Binding a grant to this record, agent, audience, challenge or time needs a versioned signature format or independent authorization.

## 7. Key authority: pluggable directory, file-based reference

Spec: ARP-0002 step 3 requires resolving `integrity.key_id` to an authority
attestation and checking authorization for the named agent at the record
timestamp; ARP-0001 §10 lists key resolution as an open question.

Decision: the verifier depends on a `KeyDirectory` interface
(`resolve(key_id)` → key material + agent binding + authorization window).
The reference ships `FileKeyDirectory` (JSON) and `StaticKeyDirectory`
(in-memory). Deployments with TPM/KMS/PKD infrastructure substitute their
own resolver; an unresolvable key is a step-3 failure, never a pass-through.

Both optional bounds include the endpoint and refer to RFC 3339 instants. The Python implementation previously excluded the upper bound. It now agrees with the public experiment policy and Node reader, including fractional seconds and equivalent zone offsets. Receiver-local revocation, current-use clock checks and a persistent one-use claim are documented in the [reference guide](README.md#archive-verification-and-current-use).

## 8. Held-chain evidence

ARP-0002 §3.1 requires a known predecessor for every non-genesis record. The verifier fails at step 4 when that chain is unavailable, the record conflicts with an already-held child, or local chain integrity fails. A standalone genesis omits the step and reports `chain_continuity_verified: null`. Given a chain, the verifier can recheck its genesis or any other held link. The consumer chooses and authenticates its chain checkpoint.

The Python reader authenticates each held entry’s schema, hash, enrolled signing key, signature and applicable bindings before accepting its position. Historical entries use their declared time with the selected directory. Current-delivery age limits apply to the candidate. A trusted checkpoint external to the file is needed to detect truncation of an otherwise valid suffix.

## 9. Empty reasoning traces are rejected

Spec: ARP-0001 §3.4 describes the trace as "an ordered, hash-chained
division of the agent's reasoning into segments" — at least one segment by
construction; the v0.1 schema accepts `reasoning_trace: []` with a
`segmentation` present (debug review finding 6).

Decision: the verifier fails step 5 on an empty trace. This is a
schema-level gap the pipeline covers; a future schema revision should add
`minItems: 1`.

## 10. Unsupported signature algorithms fail closed

Spec: ARP-0001 §4.3 names ML-DSA-87 and SLH-DSA as alternatives.

Decision: ML-DSA-65 and ML-DSA-87 (pqcrypto 1.x) and standalone Ed25519 (legacy) are
supported end to end. SLH-DSA has no bundled backend: verification returns
"does not verify" and the producer refuses to sign, rather than
substituting another algorithm silently.


## Compatibility and handoff scope

This implementation uses the RFC 8785 library for UTF-16 property ordering and ECMAScript number formatting. The archived serializer emitted different bytes for some small numbers and non-BMP keys. A historical record using those encodings can fail step 1. Preserve its original bytes and identify the historical serializer for review. A verifier must never silently rewrite or re-sign historical evidence.

The original schema description refers to an agent’s chain. ARP-0001 §4 and ARP-0002 §3.1 now explain that the receiver selects a ledger for the published handoff profile. The demo uses one explicitly shared ledger whose successive records can have different authorized signers. Normative cross-chain references, witnesses and deployment-wide authority remain open. An authenticated declaration alone cannot establish causal fidelity to a model’s computation.

Engineering revision prepared by OpenAI Codex, 8 December 2026.

Editorial and engineering revision prepared by OpenAI Codex under the direction of Christopher Ryan Evans, 9 December 2026.
