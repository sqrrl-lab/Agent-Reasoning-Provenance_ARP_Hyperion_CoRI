"""A local JSONL chain of signed records, or an in-memory chain for simulation."""

import copy
import json
from pathlib import Path
from threading import RLock

from filelock import FileLock

from .crypto import record_digest
from .errors import ConformanceError
from .jsonio import loads, replace_bytes


def _check_entry(record: dict, expected_prev: str | None) -> str:
    if not isinstance(record, dict) or record.get("prev_record") != expected_prev:
        raise ValueError("record does not chain to the ledger head")
    try:
        integrity = record["integrity"]
        if record_digest(record, integrity["hash_alg"]) != integrity["hash"]:
            raise ValueError("stored record hash disagrees with its content")
        return integrity["hash"]
    except (KeyError, TypeError) as exc:
        raise ValueError("invalid ledger entry") from exc


class Ledger:
    """A small single-host ledger. File-backed writers serialize on a sidecar lock.

    A caller whose head moved while it was signing must prepare a fresh record.
    Reading a chain checks links and content hashes. Its owner supplies the trust
    anchor and verifies signing authority before accepting an external record.
    """

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else None
        self._records: list[dict] = []
        self._lock = RLock() if self.path is None else FileLock(str(self.path) + ".lock")
        if self.path is not None and self.path.exists():
            self._snapshot()

    def _read(self) -> tuple[list[dict], bytes]:
        if self.path is None:
            return self._records, b""
        try:
            data = self.path.read_bytes()
        except FileNotFoundError:
            return [], b""
        records = []
        head = None
        for number, line in enumerate(data.split(b"\n"), 1):
            if not line.strip():
                continue
            try:
                entry = loads(line.decode("utf-8"))
                head = _check_entry(entry, head)
            except (ValueError, TypeError) as exc:
                raise ValueError(f"invalid ledger at line {number}: {exc}") from exc
            records.append(entry)
        return records, data

    def _snapshot(self) -> list[dict]:
        with self._lock:
            records, _ = self._read()
            return copy.deepcopy(records) if self.path is None else records

    def __len__(self) -> int:
        return len(self._snapshot())

    def __iter__(self):
        return iter(self._snapshot())

    def __getitem__(self, index: int) -> dict:
        return self._snapshot()[index]

    @property
    def head(self) -> dict | None:
        records = self._snapshot()
        return records[-1] if records else None

    def head_hash(self) -> str | None:
        head = self.head
        return head["integrity"]["hash"] if head else None

    def append(self, record: dict) -> None:
        """Store a locally produced record after structural link/hash checks."""
        entry = copy.deepcopy(record)
        with self._lock:
            records, data = self._read()
            _check_entry(entry, records[-1]["integrity"]["hash"] if records else None)
            if self.path is None:
                self._records.append(entry)
                return
            line = json.dumps(entry, ensure_ascii=False, allow_nan=False).encode("utf-8")
            separator = b"\n" if data and not data.endswith(b"\n") else b""
            replace_bytes(self.path, data + separator + line + b"\n")

    def append_verified(self, record, verifier):
        """Verify a received record against this ledger and store it once."""
        if verifier.chain is not self:
            raise ValueError("the verifier must use the destination ledger")
        entry = copy.deepcopy(record)
        # The same reentrant lock covers verification, duplicate detection
        # and append, including across cooperating file-backed writers.
        with self._lock:
            result = verifier.verify(entry)
            if not result.ok:
                raise ConformanceError(str(result.failure))
            if entry["integrity"]["hash"] not in self.hashes():
                self.append(entry)
            return result

    def hashes(self) -> list[str]:
        return [record["integrity"]["hash"] for record in self._snapshot()]

    def find_gap(self, prev_record: str | None, record_hash: str | None = None,
                 *, check_held=None) -> str | None:
        """Accept an extension of the head or the exact already-held link."""
        hashes = []
        for line, entry in enumerate(self._snapshot(), 1):
            if check_held is not None:
                result = check_held(entry)
                if not result.ok:
                    return f"held entry {line}: {result.failure}"
            hashes.append(entry["integrity"]["hash"])
        if prev_record is None:
            child = 0
        else:
            if prev_record not in hashes:
                return "referenced predecessor is unknown"
            child = hashes.index(prev_record) + 1
        if child == len(hashes) or hashes[child] == record_hash:
            return None
        return "record conflicts with the held chain"
