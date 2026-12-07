"""Append-only record ledger with chain continuity.

Implements the consumer side of ARP-0002 step 4 (chain continuity) and gives
the producer the durable local write ARP-0001 §4.2 requires BEFORE the action
is released: sign-then-act, never act-then-sign.
"""

from __future__ import annotations

import json
from pathlib import Path


class Ledger:
    """A sequence of signed ARP records with hash chaining.

    In-memory by default; pass a path for a JSONL-backed ledger that persists
    every record at write time (the §4.2 durable local write).
    """

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else None
        self._records: list[dict] = []
        if self.path and self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line:
                    self._records.append(json.loads(line))

    def __len__(self) -> int:
        return len(self._records)

    def __iter__(self):
        return iter(self._records)

    def __getitem__(self, index: int) -> dict:
        return self._records[index]

    @property
    def head(self) -> dict | None:
        return self._records[-1] if self._records else None

    def head_hash(self) -> str | None:
        """The prev_record value for the next record: null at genesis."""
        head = self.head
        return head["integrity"]["hash"] if head else None

    def append(self, record: dict) -> None:
        if self._records:
            expected_prev = self._records[-1]["integrity"]["hash"]
            if record.get("prev_record") != expected_prev:
                raise ValueError(
                    "record does not chain to ledger head: "
                    f"prev_record={record.get('prev_record')!r}, expected {expected_prev!r}"
                )
        self._records.append(record)
        if self.path:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def hashes(self) -> list[str]:
        return [r["integrity"]["hash"] for r in self._records]

    def find_gap(self, prev_record: str | None) -> str | None:
        """Return a description of the chain problem for prev_record, or None.

        Mirrors ARP-0002 step 4: the referenced predecessor must be known, and
        the held chain must show no gap or reorder. Two healthy cases:
          * prev_record is the chain head (the usual new-record case), or
          * prev_record is an ancestor and every record after it chains
            contiguously to the head (re-verifying a record already held).
        """
        if prev_record is None:
            return None if not self._records else "genesis record received on a non-empty chain"
        hashes = self.hashes()
        if prev_record not in hashes:
            return "referenced predecessor is unknown"
        index = hashes.index(prev_record)
        for j in range(index + 1, len(self._records)):
            if self._records[j].get("prev_record") != hashes[j - 1]:
                return (
                    f"chain is inconsistent after ordinal {j}: record does not "
                    "reference its predecessor (gap or reorder detected)"
                )
        return None
