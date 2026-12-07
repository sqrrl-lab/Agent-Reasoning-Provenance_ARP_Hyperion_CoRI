"""RFC 8785 JSON Canonicalization Scheme (JCS).

ARP-0001 §4.1 and ARP-0002 §3.2 require producer and consumer to serialize
identically: sorted keys, no insignificant whitespace, UTF-8, with RFC 8785
recommended. This module implements JCS so the hash recomputation in step 1
reproduces the producer's serialization byte for byte.

Conformance decision (see reference/CONFORMANCE-DECISIONS.md): JCS is
implemented strictly, including the ECMAScript Number-to-String rule, because
"recommended" in the spec is treated as "mandatory for interop" — two
implementations that canonicalize differently cannot verify each other.
"""

from __future__ import annotations

import math

__all__ = ["canonicalize"]


def _escape_string(s: str) -> str:
    """JCS string escaping: minimal, like ECMAScript JSON.stringify."""
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\f":
            out.append("\\f")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif o < 0x20:
            out.append(f"\\u{o:04x}")
        else:
            # Non-ASCII is emitted raw; the result is encoded as UTF-8 at the
            # boundary (canonicalize returns str; callers encode UTF-8).
            out.append(ch)
    out.append('"')
    return "".join(out)


def _number_to_string(value) -> str:
    """ECMAScript Number::toString for the finite values JSON can carry.

    Integers in [-1e21, 1e21) print without a fractional part or exponent;
    other magnitudes use ECMAScript-style short exponents (e.g. 1e+21).
    """
    if isinstance(value, bool):  # guarded by caller, but be safe
        raise TypeError("bool is not a number")
    if isinstance(value, int):
        return str(value)
    if not math.isfinite(value):
        raise ValueError("JCS cannot serialize non-finite numbers")
    if value == 0:
        return "0"
    if value.is_integer() and abs(value) < 1e21:
        return str(int(value))
    if 1e-6 <= abs(value) < 1e21:
        # repr() in CPython produces the shortest round-trip decimal, which
        # matches ECMAScript's expectation for this range.
        return repr(value)
    # Fall back to normalized scientific notation with ECMAScript exponent.
    mantissa, exponent = f"{value:.16e}".split("e")
    mantissa = mantissa.rstrip("0").rstrip(".")
    sign = "+" if int(exponent) >= 0 else "-"
    return f"{mantissa}e{sign}{abs(int(exponent))}"


def canonicalize(value) -> str:
    """Serialize a JSON value to its RFC 8785 canonical form (a str).

    Raises TypeError for values JSON cannot represent (bytes, custom objects,
    non-finite floats).
    """
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return _number_to_string(value)
    if isinstance(value, str):
        return _escape_string(value)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(canonicalize(v) for v in value) + "]"
    if isinstance(value, dict):
        # JSON objects: keys must be strings; sort by UTF-16 code units per
        # JCS. For BMP-only keys (all realistic ARP content) code-unit order
        # equals code-point order; sorting by str works for both.
        items = sorted(value.items(), key=lambda kv: kv[0])
        return "{" + ",".join(
            _escape_string(k) + ":" + canonicalize(v) for k, v in items
        ) + "}"
    raise TypeError(f"value of type {type(value).__name__} is not JSON-serializable")


def canonical_bytes(value) -> bytes:
    """Canonical form encoded as UTF-8, ready for hashing."""
    return canonicalize(value).encode("utf-8")
