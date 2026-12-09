"""Hashing and signature dispatch for ARP records.

ARP-0001 §4.3 algorithm agility:
  Hash      SHA3-512 (default), SHA-256 (legacy CHRM ledgers)
  Signature ML-DSA-65 (default, FIPS 204), ML-DSA-87, SLH-DSA (archival),
            ed25519 (hybrid/legacy only)

ML-DSA uses the pqcrypto 1.x backend.
ed25519 uses the `cryptography` package. SLH-DSA has no bundled backend and
raises UnsupportedAlgorithmError rather than silently substituting — a
verifier that cannot verify must fail closed, never pass through.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
from dataclasses import dataclass, field
from importlib import import_module

from .canonical import canonical_bytes
from .errors import UnsupportedAlgorithmError

HASH_ALGORITHMS = {
    "sha3-512": hashlib.sha3_512,
    "sha-256": hashlib.sha256,
}

HASH_DIGEST_LENGTHS = {  # hex characters, for format validation
    "sha3-512": 128,
    "sha-256": 64,
}

SIGNATURE_ALGORITHMS = ("ml-dsa-65", "ml-dsa-87", "slh-dsa-sha2-128s", "ed25519")

_HASH_PREFIX_ERROR = "hash strings must look like 'sha3-512:<hex>' or 'sha-256:<hex>'"


def parse_prefixed_hash(value: str) -> tuple[str, str]:
    """Split 'sha3-512:<hex>' into (algorithm, lowercase hex).

    Validates algorithm name and digest length exactly — stricter than the
    v0.1 schema pattern, which accepts any hex length (see the debug review).
    """
    if not isinstance(value, str) or ":" not in value:
        raise ValueError(_HASH_PREFIX_ERROR)
    alg, _, hexpart = value.partition(":")
    alg = alg.lower()
    if alg not in HASH_ALGORITHMS:
        raise ValueError(f"unsupported hash algorithm prefix: {alg!r}")
    if not hexpart or len(hexpart) != HASH_DIGEST_LENGTHS[alg]:
        raise ValueError(
            f"{alg} digest must be {HASH_DIGEST_LENGTHS[alg]} hex characters, "
            f"got {len(hexpart)}"
        )
    if not re.fullmatch(r"[0-9a-fA-F]+", hexpart):
        raise ValueError("digest is not valid hex")
    return alg, hexpart.lower()


def prefixed_digest(algorithm: str, data: bytes) -> str:
    """Hash data and return the algorithm-prefixed lowercase hex digest."""
    if algorithm not in HASH_ALGORITHMS:
        raise UnsupportedAlgorithmError(f"unknown hash algorithm: {algorithm}")
    return f"{algorithm}:" + HASH_ALGORITHMS[algorithm](data).hexdigest()


def record_digest(record: dict, algorithm: str) -> str:
    """ARP-0001 §4.1 includes the predecessor in the body and as a byte suffix."""
    body = {k: v for k, v in record.items() if k != "integrity"}
    predecessor = record.get("prev_record") or ""
    return prefixed_digest(algorithm, canonical_bytes(body) + predecessor.encode("utf-8"))


def constant_time_equal(a: str, b: str) -> bool:
    """Constant-time string comparison (ARP-0002 §3.2 / conformance item 4)."""
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


# ---------------------------------------------------------------------------
# Signature backends
# ---------------------------------------------------------------------------

def _load_ml_dsa(param: str):
    module = {"ml-dsa-65": "ml_dsa_65", "ml-dsa-87": "ml_dsa_87"}[param]
    return getattr(import_module("pqcrypto.sign"), module)


def generate_keypair(algorithm: str) -> KeyPair:
    """Generate a signing keypair for a supported sig_alg."""
    if algorithm in ("ml-dsa-65", "ml-dsa-87"):
        mod = _load_ml_dsa(algorithm)
        pk, sk = mod.keygen()
        return KeyPair(algorithm=algorithm, public_key=pk, secret_key=sk)
    if algorithm == "ed25519":
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        sk_obj = Ed25519PrivateKey.generate()
        return KeyPair(
            algorithm=algorithm,
            public_key=sk_obj.public_key().public_bytes_raw(),
            secret_key=sk_obj.private_bytes_raw(),
        )
    raise UnsupportedAlgorithmError(
        f"cannot generate keys for {algorithm!r}: no bundled backend "
        "(slh-dsa-sha2-128s requires an external SLH-DSA provider)"
    )


def sign(algorithm: str, secret_key: bytes, message: bytes) -> bytes:
    if algorithm in ("ml-dsa-65", "ml-dsa-87"):
        mod = _load_ml_dsa(algorithm)
        # The provider can exhaust one randomized signing attempt. Retry once
        # on that specific transient failure, before publishing any signature.
        try:
            return mod.sign(secret_key, message)
        except ValueError as exc:
            if str(exc) != "signing failed (rejection sampling exhausted)":
                raise
            return mod.sign(secret_key, message)
    if algorithm == "ed25519":
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        return Ed25519PrivateKey.from_private_bytes(secret_key).sign(message)
    raise UnsupportedAlgorithmError(f"cannot sign with unsupported algorithm {algorithm!r}")


def verify_signature(algorithm: str, public_key: bytes, message: bytes, signature: bytes) -> bool:
    """Return True iff the signature verifies. Never raises on a bad signature."""
    from cryptography.exceptions import InvalidSignature

    try:
        if algorithm in ("ml-dsa-65", "ml-dsa-87"):
            mod = _load_ml_dsa(algorithm)
            # pqcrypto 1.x returns None on success and raises on failure.
            return mod.verify(public_key, message, signature) is None
        if algorithm == "ed25519":
            from cryptography.hazmat.primitives.asymmetric.ed25519 import (
                Ed25519PublicKey,
            )

            Ed25519PublicKey.from_public_bytes(public_key).verify(signature, message)
            return True
    except (ValueError, TypeError, InvalidSignature):
        return False
    # Unknown algorithm (e.g. slh-dsa-sha2-128s without a backend): fail closed.
    return False


def b64encode(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def b64decode(value: str) -> bytes:
    """Decode a base64 signature field.

    Conformance decision: the producer emits raw standard base64 (per the
    schema description "base64-encoded"); the verifier additionally tolerates
    the "base64:" prefix used in the ARP-0001 §5 worked example.
    """
    value = value.removeprefix("base64:")
    return base64.b64decode(value, validate=True)


@dataclass
class KeyPair:
    """A signing keypair plus the metadata needed to register it."""

    algorithm: str
    public_key: bytes
    secret_key: bytes = field(repr=False)

    def public_key_b64(self) -> str:
        return b64encode(self.public_key)
