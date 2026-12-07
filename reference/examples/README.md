# Signed handoff examples

From the repository root, install the reference package using the main README. Run the following commands with the virtual environment active.

```sh
arp demo
python reference/examples/signed_record.py example-output
arp verify example-output/record.json --keys example-output/public.json --chain example-output/ledger.jsonl --tier2
```

The demo verifies two linked records and prints the consumer’s decision to modify. The file example writes one synthetic record, its held chain and the public key directory to a new directory. The CLI should report Tier 1 success and a Tier 2 decision of `accept`. Each run generates a fresh signing key, record ID and timestamp. The private key stays in memory.

Engineering documentation prepared by OpenAI Codex, 7 December 2026, for the CoRI / CHRM-HyperionAI Project.
