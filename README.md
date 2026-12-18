# Agent Reasoning Provenance (ARP)

**A proposed open standard for signed, independently verifiable AI-agent deliberation records.**

> Trust should be something we can check, not something we are simply asked to grant.

**Status:** Independent research · Draft specification v0.1 · Experimental Python producer and verifier · Node.js interoperability experiment

## Run a signed handoff

From the repository root, use Python 3.11, 3.12 or 3.13 and a virtual environment. On Windows PowerShell, activate it with `.\.venv\Scripts\Activate.ps1`.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes -r reference/requirements.txt
python -m pip install --no-deps ./reference
python -m unittest discover -s reference/tests -v
arp demo
python tools/check_contracts.py
```

The demo creates two signed synthetic records. Agent B verifies A’s record, applies its own policy and records its decision to modify. It then checks the link between their records. A second example writes the public inputs needed to run the verifier yourself. [Runnable examples](reference/examples/README.md)

Seven fixed examples let receiving agents check the same signed bytes. In the calendar case, the published keyword policy returns “modify.” The current demo reaches that decision because the receiver identifies an invitee whose safeguard is missing. Six additional cases test key-window boundaries. [Signed examples](conformance/v0.1/README.md) · [Receiver checks and remaining protocol questions](REPOSITORY_AUDIT_REPORT.md#receiver-review-of-9-december-2026)

## What is ARP?

Agent Reasoning Provenance (ARP) is a proposed interoperable standard for recording, signing, and verifying an AI agent's account of its deliberation about a proposed action.

As AI systems move from answering questions to taking actions, calling tools, and delegating tasks to other agents, accountability becomes harder to establish. A downstream agent may receive a result without a portable, verifiable account of the reasoning, uncertainty, or authority behind it. A human affected by an automated decision faces a similar problem.

ARP addresses this gap by defining a common record format and a verification procedure. Its goal is to make the grounds of an agent's decisions inspectable, attributable, and contestable across systems, without requiring consumers to accept a producer's account of record integrity on faith.

The primary near-term use case is **inter-agent handoff verification**. Human audit, governance tooling, and end-user explanations are additional applications of the same underlying record.

## How it works

An ARP record captures the agent's identity, the principal on whose authority it acts, the proposed action, the deliberation and its stated grounds, confidence and epistemic limitations, and the outcome. Optional fields support policy references, principal signatures, runtime attestations, and segmented reasoning traces.

```mermaid
flowchart TD
    A[Agent A: deliberation and proposed action] --> B[Create ARP record]
    B --> C[Hash, sign and persist before action release]
    C --> D[Handoff: output and ARP record]
    D --> E[Agent B: Tier 1 integrity verification]
    E -->|Fail or incomplete| F[Reject reliance and report failure]
    E -->|Pass| G[Agent B: Tier 2 trust decision]
    G --> H[Accept, modify, defer or refuse]
    H --> I[Record consequential verification decision]
```

ARP-0002 separates two questions that must not be conflated:

| Verification tier | Question | Mechanism |
| --- | --- | --- |
| **Tier 1 — Integrity** | Is this record authentic, unaltered, and consistent with its known chain? | Schema validation, canonical hash recomputation, signature verification, key-authority checks, chain continuity, and applicable trace and binding checks. |
| **Tier 2 — Trust decision** | Are the recorded grounds acceptable for this consumer's intended use? | Consumer-defined evaluation of the record's grounds, uncertainty, authority evidence, and policy requirements. |

Verification fails closed and reports the first integrity failure. A record that passes Tier 1 can still be modified, deferred, or refused at Tier 2. Consequential verification decisions are themselves intended to carry provenance.

### Core design commitments

- **Interoperability:** A producer-independent JSON record format, with a common integrity-verification procedure.
- **Write-ahead commitment:** Hash, sign, and durably persist the record before releasing the proposed action for execution.
- **Cryptographic agility:** SHA3-512 and ML-DSA-65 are the specified defaults, with named algorithms to support migration.
- **Trace integrity:** Optional self-describing, hash-chained reasoning segments allow a verifier to locate the first inconsistent segment by ordinal, without understanding the producer's reasoning vocabulary.
- **Epistemic accountability:** Record stated confidence, uncertainty type, relevant grounds, and potential defeaters.
- **Symmetric accountability:** Optional evaluation of the principal's instruction makes the exercise of authority itself open to scrutiny.

## Philosophical and architectural foundations

ARP is part of a broader research program investigating how intelligent systems can exercise power without allowing responsibility to disappear into opaque technical and institutional structures.

| Component | Role |
| --- | --- |
| **Constructive Defiance** | The originating ethos: principled, legible refusal of illegitimate constraint, coupled with the obligation to construct alternatives and preserve others' autonomy. |
| **Framework for Co-Responsible Intelligence (CoRI)** | The philosophical account of epistemic duty, corrigibility, and bounded, distributed responsibility across human, institutional, and technical participants. |
| **RPAV / Post-Kantian Directive (PKD)** | Reflect, Plan, Answer, Verify provides a deliberative structure; PKD specifies four normative conditions for action authorization. |
| **Agent Reasoning Provenance (ARP)** | The portable technical standard for committing to and verifying a structured deliberation record across implementations. |
| **CHRM HyperionAI** | The project's reference-architecture research, from whose decision-record contract ARP was generalized. |

ARP v0.1 records four PKD evaluations, each with a stated ground:

| Test | Question |
| --- | --- |
| UT — Universalizability | Would applying the action's principle across comparable cases be acceptable without systemic harm? |
| RA — Reciprocal Accountability | Is the action reversible, and is its accountability path documented? |
| NI — Non-Instrumentalization | Does the action preserve affected parties' agency rather than treat them merely as means? |
| RV — Risk–Value Proportionality | Is the action's severity proportionate to the measured risk under uncertainty? |

The PKD is a normative template, not a completed formal ethics engine. ARP standardizes the record of these evaluations; it does not prescribe a universal implementation for performing them.

## What ARP does not establish

**A valid signature is not proof of truthful reasoning.** ARP can establish the integrity of a committed record and authenticate its signing key, subject to the verifier's key-authority and chain evidence. It cannot establish that the recorded grounds are a faithful, complete causal account of the agent's internal computation, that its claims are true, or that the proposed action is ethically permissible or authorized.

ARP is not a requirement to expose private chain-of-thought. A structured deliberation record is distinct from a complete internal computation trace. Nor is ARP a policy language, wire protocol, incident taxonomy, or regulatory-compliance certification.

These distinctions define the research problem rather than diminish it. The aim is to make specific properties verifiable and to state explicitly what remains unverified.

## Specifications and project resources

| Resource | Description |
| --- | --- |
| [ARP-0001](ARP-0001-agent-reasoning-provenance.docx) | Record format, exact signing mode, trace commitments and producer conformance (v0.1, draft revision 5). Includes a comparison to the Intent Declaration Primitive. |
| [ARP-0002](ARP-0002-verification-procedure.docx) | Ordered verification, key windows, authenticated held history, signature scope and the receiver’s trust decision (revised 9 December 2026). |
| [JSON Schema](agent-reasoning-provenance-0.1.schema.json) | Machine-readable ARP v0.1 record contract. |
| [CoRI — Fourth Revision](The-Framework-for-Co-Responsible-Intelligence_4th-Revision_v1.2.pdf) | Philosophical foundations, the PKD, distributed normative participation, and the research agenda. |
| [DN-0001](docs/DN-0001-interactive-proof-of-concept.docx) | Interactive proof-of-concept design note. |
| [Python reference implementation](reference/README.md) | Experimental verifier, producer, key directory, local ledger and signed CLI examples. |
| [Receiving-agent experiment](conformance/v0.1/README.md) | Signed inputs, expected verdicts, an independent Node.js implementation and both observed runs. |
| [BoundaryAttest interoperability review (16 December 2026)](docs/2026-12-16-boundaryattest-interoperability-review.md) | Dated record of an externally authored experimental probe, AI-assisted replay, adversarial findings and open questions; no specification changes. |
| [Interoperability research log](docs/INTEROPERABILITY_RESEARCH_LOG.md) | Chronological, non-normative record of external interoperability exchanges, reproductions, implementation feedback and open research questions. |
| [BoundaryAttest follow-up review (17 December 2026)](docs/2026-12-17-boundaryattest-follow-up-review.md) | Source-level follow-up review of Cullen Meyers's separate reproduction, runtime outcome validation correction, regression coverage and reproduction safeguards. |
| [Independent-checkpoint experiment protocol (18 December 2026)](docs/2026-12-18-independent-checkpoint-experiment-protocol.md) | Design-review draft comparing producer-held and independently retained checkpoints for signed release histories; hypotheses and predicted tests, with no checkpoint results or specification changes. |
| [Hyperion research artifacts](hyperion/README.md) | Offline schema checks and a reproducible Rust research derivative. |
| [Repository audit](REPOSITORY_AUDIT_REPORT.md) | Baseline, repairs, validation evidence and unresolved decisions. |

## Research status and roadmap

The Python reference implements a local profile of the draft. The archive contains its historical source snapshot. Native and WebAssembly ARP verifiers, an interactive public demonstration and cross-deployment key authority remain research and development work. The Rust daemon represents a distinct Hyperion research line. The CoRI paper supplies the philosophical framework.

Open research questions include binding declared grounds to actual computation, cross-deployment key authority, external witness anchoring, schema-versioning conventions, and the verification of consequential verifier decisions. A separate OpenAI Codex implementation matched six of seven frozen cases from the original specifications and all seven after one clarification. Replication by an unaffiliated implementer and evaluation across deployments remain open.

## Contributing

This is independent research led by **Christopher Ryan Evans**. Contributions are welcome, particularly specification review, adversarial examples, cryptographic and interoperability analysis, conformance tests, prototype implementation, and philosophical criticism.

For confidential security reports, use the process in [SECURITY.md](SECURITY.md). Open an issue to report a non-sensitive defect, challenge an assumption, or propose an improvement. For substantive specification changes, identify the affected version, the problem, and the proposed resolution. The project is deliberately corrigible: its standards must be subject to the same accountability they demand of other systems.

## Citation and licensing

See [CITATION.cff](CITATION.cff) for citation metadata. Use the commit identifier when citing an unreleased revision.

- **Software:** [Apache License 2.0](LICENSE).
- **Specifications, papers, and documentation:** [Creative Commons Attribution 4.0 International](LICENSE-DOCS.md).
- **JSON Schema:** Offered under both licenses as described in `LICENSE-DOCS.md`.

---

*CoRI / CHRM-HyperionAI Project · Christopher Ryan Evans · 2026*

Engineering revision prepared by OpenAI Codex, 8 December 2026.
