"""Command-line interface for the ARP reference implementation.

    arp keygen --alg ml-dsa-65 --key-id device://tpm/agent-a \
               --agent-id agent-a --out keys.json
    arp verify RECORD.json --keys keys.json [--chain chain.jsonl] [--tier2]
    arp demo   # produce, tamper, and verify demo records end to end
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .crypto import generate_keypair
from .keys import FileKeyDirectory, KeyAuthorityRecord
from .ledger import Ledger
from .policy import TrustPolicy
from .verifier import Verifier


def _cmd_keygen(args) -> int:
    kp = generate_keypair(args.alg)
    record = KeyAuthorityRecord(
        key_id=args.key_id,
        sig_alg=args.alg,
        public_key=kp.public_key,
        agent_id=args.agent_id,
        authorized_from=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        authorized_until=None,
    )
    if Path(args.out).exists():
        directory = FileKeyDirectory(args.out)
        records = list(directory._by_id.values()) + [record]
    else:
        records = [record]
    FileKeyDirectory.create(args.out, records)
    # The secret key is written to a sibling file with restrictive handling;
    # in production this lives in a TPM/HSM and never on disk beside the
    # public directory.
    import base64

    secret_path = Path(args.out).with_suffix(".secret.json")
    secret_path.write_text(
        json.dumps(
            {"key_id": args.key_id, "sig_alg": args.alg,
             "secret_key_b64": base64.b64encode(kp.secret_key).decode("ascii")},
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"wrote public key directory: {args.out}")
    print(f"wrote secret key (dev only): {secret_path}")
    return 0


def _cmd_verify(args) -> int:
    record = json.loads(Path(args.record).read_text(encoding="utf-8"))
    directory = FileKeyDirectory(args.keys)
    chain = Ledger(args.chain) if args.chain else None
    verifier = Verifier(directory, chain=chain)
    result = verifier.verify(record)
    print(json.dumps(result.to_dict(), indent=2))
    if args.tier2 and result.ok:
        decision = TrustPolicy().decide(record, tier1_ok=True,
                                        scheme_recognized=result.scheme_recognized)
        print(json.dumps({"tier2": decision.to_dict()}, indent=2))
    return 0 if result.ok else 1


def _cmd_demo() -> int:
    from .demo import run_demo

    return run_demo()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="arp", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_keygen = sub.add_parser("keygen", help="generate a signing keypair")
    p_keygen.add_argument("--alg", default="ml-dsa-65",
                          choices=["ml-dsa-65", "ml-dsa-87", "ed25519"])
    p_keygen.add_argument("--key-id", required=True)
    p_keygen.add_argument("--agent-id", required=True)
    p_keygen.add_argument("--out", required=True, help="public key directory (JSON)")
    p_keygen.set_defaults(func=_cmd_keygen)

    p_verify = sub.add_parser("verify", help="verify an ARP record (Tier 1, optional Tier 2)")
    p_verify.add_argument("record", help="record JSON file")
    p_verify.add_argument("--keys", required=True, help="key directory JSON")
    p_verify.add_argument("--chain", help="held chain ledger (JSONL)")
    p_verify.add_argument("--tier2", action="store_true", help="also run the reference Tier 2 policy")
    p_verify.set_defaults(func=_cmd_verify)

    p_demo = sub.add_parser("demo", help="end-to-end produce/tamper/verify demo")
    p_demo.set_defaults(func=lambda args: _cmd_demo())

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
