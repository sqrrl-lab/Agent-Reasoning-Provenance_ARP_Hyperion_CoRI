"""Replay the frozen ARP examples or compare an independent runner's JSON output."""
import argparse
import json
import sys
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

SUITE = Path(__file__).resolve().parent / "v0.1"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def reference_results():
    from arp import FileKeyDirectory, Ledger, TrustPolicy, Verifier
    from arp.jsonio import loads

    root = SUITE / "inputs"
    results = []
    for case in read_json(root / "index.json")["cases"]:
        if case["policy"] != "handoff-example-1":
            raise ValueError(f"unknown fixture policy {case['policy']}")
        record = loads((root / case["record"]).read_text(encoding="utf-8"))
        # File-backed ledgers use a sidecar lock. Keep the distributed inputs read-only.
        with TemporaryDirectory() as temporary:
            history = Path(temporary) / "held.jsonl"
            copyfile(root / case["chain"], history)
            verifier = Verifier(FileKeyDirectory(root / case["keys"]), chain=Ledger(history))
            integrity, decision = verifier.verify_and_decide(record, TrustPolicy())
        results.append({
            "id": case["id"],
            "tier1": integrity.ok,
            "failed_step": integrity.failure.step if integrity.failure else None,
            "tier2": decision.decision if decision else None,
        })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observed", type=Path, help="score these recorded results instead of invoking the Python verifier")
    parser.add_argument("--save", type=Path, help="write observed results for inspection")
    args = parser.parse_args()
    expected = read_json(SUITE / "expected.json")
    actual = read_json(args.observed) if args.observed else reference_results()
    if args.save:
        args.save.write_text(json.dumps(actual, indent=2) + "\n", encoding="utf-8")
    # JSON comparison preserves value types (Python considers True equal to 1).
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        print("Observed verdicts differ from the frozen expectations.", file=sys.stderr)
        print(json.dumps(actual, indent=2), file=sys.stderr)
        return 1
    print(f"All {len(expected)} verdicts match the published expectations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
