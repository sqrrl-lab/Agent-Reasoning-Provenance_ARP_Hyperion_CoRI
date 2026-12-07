"""Create a synthetic ARP record and its public verifier inputs in a new directory."""

import argparse
import json
from pathlib import Path

from arp import (
    Evaluation,
    FileKeyDirectory,
    KeyAuthorityRecord,
    Ledger,
    Producer,
    generate_keypair,
)


def main(output: Path):
    output.mkdir(parents=True, exist_ok=False)
    key = generate_keypair("ml-dsa-65")
    producer = Producer(
        agent={"id": "example-agent", "model": "fixture", "version": "1"},
        principal={"id": "example-operator", "authority_basis": "local demonstration"},
        key_id="example-key", secret_key=key.secret_key, ledger=Ledger(output / "ledger.jsonl"),
    )
    gate = producer.deliberate(
        action={"type": "message", "descriptor": "Prepare a local draft", "reversible": True},
        evaluations=[
            Evaluation("UT", "pass", "The same rule permits local drafts for all users."),
            Evaluation("RA", "pass", "The operator may discard the draft."),
            Evaluation("NI", "pass", "The draft has no external recipient."),
            Evaluation("RV", "pass", "The draft changes no external state."),
        ],
        confidence=0.9, gap_type="none", outcome="normal",
    )
    gate.block()
    FileKeyDirectory.create(output / "public.json", [
        KeyAuthorityRecord("example-key", "ml-dsa-65", key.public_key, "example-agent")])
    (output / "record.json").write_text(json.dumps(gate.record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the example")
    main(parser.parse_args().output)
