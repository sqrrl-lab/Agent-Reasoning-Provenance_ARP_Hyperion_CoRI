# Reference implementation

Reference software for the ARP standard: the **producer library** and the
**verifier**, implementing the contracts in `../spec` (ARP-0001 record
format, ARP-0002 verification procedure) and validating against
`../schema/agent-reasoning-provenance-0.1.schema.json`.

Pure Python 3.11+, no build step. ML-DSA signatures use liboqs (via
`pqcrypto`), cross-checked against an independent pure-Python FIPS 204
implementation during development. See `CONFORMANCE-DECISIONS.md` for the
exact serialization choices where the v0.1 draft leaves interop-relevant
details open.

## Layout

```
src/arp/
├── canonical.py    RFC 8785 JCS serialization (the §4.1 canonical form)
├── crypto.py       SHA3-512/SHA-256, ML-DSA-65/87, ed25519, constant-time compare
├── segments.py     reasoning-trace chaining + the RPAV reference scheme
├── producer.py     four-test harness, canonical hashing, signing, chain linking,
│                   and the §4.2 write-ahead ReleaseGate (sign-then-act)
├── verifier.py     ARP-0002 Tier 1 pipeline, steps 0-6, failure semantics
├── policy.py       Tier 2 trust decision (reference policy, accept/modify/defer/refuse)
├── keys.py         key-authority directory (interface + file-based reference)
├── ledger.py       append-only record ledger with chain continuity
├── cli.py          arp keygen / arp verify / arp demo
└── data/           the packaged v0.1 JSON Schema (step 0)
tests/test_arp.py   26 conformance tests
examples/           see `arp demo` (source: src/arp/demo.py)
```

## Quick start

```bash
pip install -r requirements.txt
export PYTHONPATH=src

# run the conformance suite
python -m unittest discover -s tests -v

# end-to-end: the ARP-0002 §7 handoff scenario, with tamper demonstrations
python -m arp.demo

# CLI: keygen, produce (library), verify
python -m arp.cli keygen --alg ml-dsa-65 --key-id device://tpm/agent-a \
       --agent-id agent-a --out keys.json
python -m arp.cli verify record.json --keys keys.json [--chain chain.jsonl] [--tier2]
```

Producer sketch:

```python
from arp import Evaluation, Ledger, Producer, generate_keypair

kp = generate_keypair("ml-dsa-65")
producer = Producer(
    agent={"id": "agent-a", "model": "m1", "version": "1.0"},
    principal={"id": "op://p", "authority_basis": "interactive_session"},
    key_id="key://a", secret_key=kp.secret_key,
    ledger=Ledger("ledger.jsonl"),          # durable local write
)
gate = producer.deliberate(
    action={"type": "tool_call", "descriptor": "write file",
            "reversible": True, "undo_hint": "delete file"},
    evaluations=[
        Evaluation("UT", "pass", "universalizable"),
        Evaluation("RA", "pass", "reversible; undo recorded"),
        Evaluation("NI", "pass", "no third party affected"),
        Evaluation("RV", "pass", "low severity, high confidence"),
    ],
    confidence=0.9, gap_type="none", outcome="normal",
    explanation="proceeding",
    release_action=execute_the_tool_call,
)
# §4.2: the signed record is already in the ledger here. Sign-then-act:
gate.release()          # only now does the action run
# gate.block()          # or withhold it (defer / refusal paths)
```

Verifier sketch:

```python
from arp import FileKeyDirectory, Ledger, TrustPolicy, Verifier

v = Verifier(FileKeyDirectory("keys.json"), chain=Ledger("ledger.jsonl"))
result = v.verify(record)                 # Tier 1, steps 0-6, first failure halts
if result.ok:
    decision = TrustPolicy().decide(record, tier1_ok=True,
                                     scheme_recognized=result.scheme_recognized)
# result.failure names the failed step and the reason when not ok.
```

## Conformance coverage notes

* The producer enforces the four-evaluation invariant the v0.1 schema cannot
  express (exactly one evaluation per test UT/RA/NI/RV, grounds mandatory).
* The verifier reports reasoning-trace divergence by the ordinal of the
  first mismatching segment, and never treats an unrecognized segmentation
  scheme as a failure (Tier 1 completes regardless).
* SLH-DSA records fail closed (no bundled backend); see
  `CONFORMANCE-DECISIONS.md` §10.

The original roadmap's native-binary and WebAssembly verifier builds are not
part of this Python reference; the pipeline is deliberately backend-shaped
(hash/sign dispatch, pluggable key directory) so those targets can reuse the
same conformance decisions.
