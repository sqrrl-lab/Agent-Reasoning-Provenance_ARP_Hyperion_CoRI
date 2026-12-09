"""Command-line interface for the ARP reference implementation.

    arp keygen --alg ml-dsa-65 --key-id device://tpm/agent-a \
               --agent-id agent-a --out keys.json
    arp verify RECORD.json --keys keys.json [--chain chain.jsonl] [--tier2]
    arp demo   # produce, tamper, and verify demo records end to end
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from filelock import FileLock

from .crypto import generate_keypair
from .errors import ArpError
from .jsonio import loads
from .keys import FileKeyDirectory, KeyAuthorityRecord, ReceiverTimePolicy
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
        authorized_from=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        authorized_until=None,
    )
    public_path = Path(args.out)
    secret_path = Path(args.secret_out) if args.secret_out else public_path.with_suffix(".secret.json")
    if public_path.resolve() == secret_path.resolve():
        raise ValueError("public and secret outputs must be separate files")
    with FileLock(str(public_path) + ".lock"):
        records = FileKeyDirectory(public_path).records() if public_path.exists() else []
        if any(r.key_id == record.key_id for r in records):
            raise ValueError("key identifier already exists")
        # Exclusive creation preserves existing secrets, even across processes.
        fd = os.open(secret_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump({"key_id": args.key_id, "sig_alg": args.alg,
                           "secret_key_b64": base64.b64encode(kp.secret_key).decode("ascii")},
                          stream, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
        except BaseException:
            secret_path.unlink(missing_ok=True)
            raise
        # Publish the directory only after the secret is safely created.
        # Keep the secret recoverable on ambiguous filesystem errors.
        try:
            FileKeyDirectory.create(public_path, [*records, record])
        except OSError as exc:
            raise OSError(f"check public directory; generated key is saved at {secret_path}") from exc
    print(f"wrote public key directory: {args.out}")
    print(f"wrote secret key (dev only): {secret_path}")
    return 0


def _cmd_verify(args) -> int:
    record = loads(Path(args.record).read_text(encoding="utf-8"))
    directory = FileKeyDirectory(args.keys)
    if args.chain and not Path(args.chain).is_file():
        raise ValueError("specified chain file does not exist")
    chain = Ledger(args.chain) if args.chain else None
    if (args.max_age_seconds is None) != (args.future_skew_seconds is None):
        raise ValueError("supply both receiver clock limits")
    timing = None
    if args.max_age_seconds is not None:
        timing = ReceiverTimePolicy(timedelta(seconds=args.max_age_seconds), timedelta(seconds=args.future_skew_seconds))
    verifier = Verifier(directory, chain=chain, time_policy=timing)
    decision = None
    if args.tier2:
        result, decision = verifier.verify_and_decide(record, TrustPolicy())
    else:
        result = verifier.verify(record)
    print(json.dumps(result.to_dict(), indent=2))
    if decision is not None:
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
    p_keygen.add_argument("--secret-out", help="new private key file (default: sibling .secret.json)")
    p_keygen.set_defaults(func=_cmd_keygen)

    p_verify = sub.add_parser("verify", help="verify an ARP record (Tier 1, optional Tier 2)")
    p_verify.add_argument("record", help="record JSON file")
    p_verify.add_argument("--keys", required=True, help="key directory JSON")
    p_verify.add_argument("--chain", help="held chain ledger (JSONL)")
    p_verify.add_argument("--max-age-seconds", type=int, help="receiver's maximum declared age")
    p_verify.add_argument("--future-skew-seconds", type=int, help="receiver's permitted future clock skew")
    p_verify.add_argument("--tier2", action="store_true", help="score the published handoff-example-1 demo policy")
    p_verify.set_defaults(func=_cmd_verify)

    p_demo = sub.add_parser("demo", help="end-to-end produce/tamper/verify demo")
    p_demo.set_defaults(func=lambda args: _cmd_demo())

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ArpError, OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        print(f"arp: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
