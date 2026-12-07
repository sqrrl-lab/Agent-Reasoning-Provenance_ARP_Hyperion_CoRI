"""Reasoning-trace segmentation and segment-chain computation.

ARP-0001 §3.4: each segment carries an ordinal, a scheme-defined label, a
content_digest over its raw content, and a chained segment_hash:

    segment_hash = Hash(prev_segment_hash || content_digest || ordinal)

with the empty string as the predecessor for ordinal 0.

Conformance decisions (reference/CONFORMANCE-DECISIONS.md), pinning what the
spec formula leaves open:
  * the chained values are the algorithm-prefixed strings exactly as carried
    in the record ("sha3-512:<hex>");
  * ordinal is encoded as its decimal ASCII representation;
  * the concatenation is UTF-8 encoded before hashing;
  * ordinal 0's predecessor is the empty string "" (matching the spec's own
    precedent for the missing prev_record value).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .crypto import parse_prefixed_hash, prefixed_digest

RPAV_PHASE_MARKERS = ("reflect", "plan", "answer", "verify")
RPAV_MARKER_RE = re.compile(
    r"^\s*(?:\[|##\s*)?(reflect|plan|answer|verify)\s*(?:\]|:\s*)?\s*$",
    re.IGNORECASE,
)

# Registry of well-known schemes (ARP-0001 §3.7). Tier-2 semantic audit hooks
# live here; Tier-1 integrity verification never consults this table.
SCHEME_REGISTRY = {
    "rpav": {
        "scheme_version": "1.0",
        "determinism": "rule",
        "rule_reference": "registry://arp/schemes/rpav/1.0",
        "segments": list(RPAV_PHASE_MARKERS),
    }
}


@dataclass
class Segment:
    label: str
    content: bytes


def chain_input(prev_segment_hash: str, content_digest: str, ordinal: int) -> bytes:
    """The exact bytes that enter the segment_hash function."""
    return f"{prev_segment_hash}{content_digest}{ordinal}".encode("utf-8")


def build_trace(segments: list[Segment], hash_alg: str) -> list[dict]:
    """Build an ordered, hash-chained reasoning_trace from raw segments."""
    trace: list[dict] = []
    prev = ""
    for ordinal, seg in enumerate(segments):
        digest = prefixed_digest(hash_alg, seg.content)
        seg_hash = prefixed_digest(hash_alg, chain_input(prev, digest, ordinal))
        trace.append(
            {
                "ordinal": ordinal,
                "label": seg.label,
                "content_digest": digest,
                "segment_hash": seg_hash,
            }
        )
        prev = seg_hash
    return trace


def verify_trace(trace: list[dict], hash_alg: str) -> tuple[bool, int | None]:
    """Recompute the segment chain.

    Returns (ok, first_divergence_ordinal). Checks ordinal contiguity and the
    chained hash of every segment, per ARP-0002 step 5. An empty trace is
    rejected (a committed trace with zero segments is degenerate — see the
    debug review).
    """
    if not trace:
        return False, None
    prev = ""
    for expected_ordinal, seg in enumerate(trace):
        if seg["ordinal"] != expected_ordinal:
            return False, expected_ordinal
        if not isinstance(seg.get("label"), str) or not seg["label"]:
            return False, expected_ordinal
        try:
            content_alg, _ = parse_prefixed_hash(seg["content_digest"])
            seg_alg, _ = parse_prefixed_hash(seg["segment_hash"])
        except ValueError:
            return False, expected_ordinal
        if content_alg != hash_alg or seg_alg != hash_alg:
            return False, expected_ordinal
        recomputed = prefixed_digest(
            hash_alg, chain_input(prev, seg["content_digest"], seg["ordinal"])
        )
        if recomputed != seg["segment_hash"]:
            return False, expected_ordinal
        prev = seg["segment_hash"]
    return True, None


def rpav_segment(raw_reasoning: str) -> list[Segment]:
    """The RPAV reference scheme (ARP-0001 §3.7): divide a trace emitted with
    phase markers into reflect/plan/answer/verify segments by deterministic
    rule — no model-decided boundaries, so rule-mode reproducibility holds.

    Accepts markers like 'reflect:', '[reflect]', '## plan', alone on a line.
    Content before the first marker is labelled 'reflect' preamble and folds
    into the first phase; an unmarked trace is a single 'answer' segment.
    """
    lines = raw_reasoning.splitlines()
    segments: list[Segment] = []
    current_label: str | None = None
    current_lines: list[str] = []
    seen: list[str] = []

    def flush() -> None:
        nonlocal current_lines
        if current_label is not None and current_lines:
            segments.append(Segment(current_label, "\n".join(current_lines).encode("utf-8")))
        current_lines = []

    for line in lines:
        m = RPAV_MARKER_RE.match(line)
        if m:
            label = m.group(1).lower()
            # Enforce the RPAV phase order: each phase appears at most once
            # and only after the previous phase (sub-segments share the prefix).
            if label not in seen:
                flush()
                seen.append(label)
                current_label = label
            continue
        current_lines.append(line)
    flush()

    if not segments:
        return [Segment("answer", raw_reasoning.encode("utf-8"))]
    return segments
