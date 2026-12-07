# Examples

The end-to-end example is the ARP-0002 §7 inter-agent handoff scenario,
implemented as the `arp demo` command (source: `src/arp/demo.py`). It
produces Agent A's signed record (RPAV reasoning trace included), verifies it
at Agent B, runs B's Tier 2 policy (decision: modify), emits B's own chained
verification record per ARP-0002 §5, and demonstrates both tamper paths —
record-level (caught at step 1) and re-signed trace substitution (caught at
step 5, divergence reported by ordinal).

```bash
pip install -r ../requirements.txt
PYTHONPATH=../src python -m arp.demo
```
