"""RFC 8785 canonicalization used at both ends of an ARP handoff."""

import rfc8785


def canonical_bytes(value) -> bytes:
    """Encode as JCS, rejecting inputs outside its interoperable JSON domain."""
    return rfc8785.dumps(value)


def canonicalize(value) -> str:
    return canonical_bytes(value).decode("utf-8")
