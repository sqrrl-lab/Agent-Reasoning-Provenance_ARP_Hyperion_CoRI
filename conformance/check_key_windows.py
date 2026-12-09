"""Check the inclusive directory window against the existing, signed V01 record."""
import argparse
import json
import subprocess
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from arp import FileKeyDirectory, Ledger, Verifier
from check_vectors import SUITE, read_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", action="store_true", help="check the original Node receiver too")
    args = parser.parse_args()
    suite = SUITE.parent
    inputs = SUITE / "inputs"
    cases = read_json(suite / "key-windows.json")
    record = read_json(inputs / "records/01.json")
    expected = [(c["id"], c["tier1"], c["failed_step"]) for c in cases]
    native = []
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for source, name in (("records/01.json", "record.json"), ("chains/00.jsonl", "chain.jsonl"),
                             ("POLICY.md", "POLICY.md")):
            copyfile(inputs / source, root / name)
        index = []
        for case in cases:
            directory = read_json(inputs / "trust/01.json")
            key = next(k for k in directory["keys"] if k["key_id"] == record["integrity"]["key_id"])
            for bound in ("authorized_from", "authorized_until"):
                key[bound] = case[bound]
            name = case["id"] + ".json"
            (root / name).write_text(json.dumps(directory), encoding="utf-8")
            index.append(dict(id=case["id"], keys=name, record="record.json", chain="chain.jsonl",
                              policy="handoff-example-1"))
            verdict = Verifier(FileKeyDirectory(root / name), Ledger(root / "chain.jsonl")).verify(record)
            native.append((case["id"], verdict.ok, verdict.failure.step if verdict.failure else None))
        if native != expected:
            raise SystemExit(f"Python window results differ: {native}")
        if args.node:
            (root / "index.json").write_text(json.dumps({"cases": index}), encoding="utf-8")
            output = subprocess.check_output(["node", suite / "independent/verify.mjs", root / "index.json",
                                              suite.parent / "agent-reasoning-provenance-0.1.schema.json"], text=True)
            observed = [(v["id"], v["tier1"], v["failed_step"]) for v in json.loads(output)]
            if observed != expected:
                raise SystemExit(f"Node window results differ: {observed}")
    receivers = "Python and Node" if args.node else "Python"
    print(f"{receivers} matched all {len(cases)} key-window cases.")


if __name__ == "__main__":
    main()
