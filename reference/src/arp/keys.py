"""Key-authority directory for ARP-0002 Tier 1 step 3.

Step 3 resolves integrity.key_id to a key-authority attestation and confirms
the key was authorized to sign for the named agent at the record timestamp.
ARP-0001 §10 leaves key_id resolution as an open question; this file-based
directory is the reference implementation's answer: a JSON document mapping
key_id to a public key, an agent binding, and an authorization window.

A deployment replaces this with its own resolver (TPM attestation, KMS, PKD
gate) behind the same KeyDirectory interface — the verifier only ever calls
resolve().
"""

from __future__ import annotations

import base64
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from rfc3339_validator import validate_rfc3339

from .errors import KeyResolutionError
from .jsonio import loads, replace_bytes


@dataclass(frozen=True)
class KeyAuthorityRecord:
    key_id: str
    sig_alg: str
    public_key: bytes
    agent_id: str
    authorized_from: str | None = None  # RFC 3339 UTC, inclusive
    authorized_until: str | None = None  # RFC 3339 instant, inclusive
    revoked: bool = False                # receiver-local denial for this enrollment

    def __post_init__(self):
        if type(self.revoked) is not bool:
            raise ValueError("revoked must be a JSON boolean")


class KeyDirectory:
    """Interface: resolve(key_id) -> KeyAuthorityRecord | None."""

    def resolve(self, key_id: str) -> KeyAuthorityRecord | None:
        raise NotImplementedError

    def is_authorized(self, record: KeyAuthorityRecord, agent_id: str, timestamp: str) -> bool:
        if record.revoked or record.agent_id != agent_id:
            return False
        ts = _parse_rfc3339(timestamp)
        if record.authorized_from is not None and ts < _parse_rfc3339(record.authorized_from):
            return False
        return record.authorized_until is None or ts <= _parse_rfc3339(record.authorized_until)


def _parse_rfc3339(value: str) -> tuple[datetime, str]:
    if not isinstance(value, str) or not validate_rfc3339(value.upper()):
        raise ValueError("authority timestamps must be RFC 3339 with a zone")
    # datetime alone truncates fractions after six digits. Compare the UTC
    # whole second and normalized fraction separately, as the Node reader does.
    parts = re.fullmatch(
        r"(.{19})(?:\.(\d+))?(Z|[+-]\d\d:\d\d)", value.upper()
    )
    if parts is None:
        raise ValueError("authority timestamps must be RFC 3339 with a zone")
    whole, fraction, zone = parts.groups()
    instant = datetime.fromisoformat(whole + zone).astimezone(UTC)
    return instant, (fraction or "").rstrip("0")


@dataclass(frozen=True)
class ReceiverTimePolicy:
    """Optional local screen for present use. The receiver supplies both limits."""

    maximum_age: timedelta
    future_skew: timedelta
    clock: Callable[[], datetime] = lambda: datetime.now(UTC)

    def __post_init__(self):
        if self.maximum_age < timedelta(0) or self.future_skew < timedelta(0):
            raise ValueError("receiver time limits must be nonnegative")

    def snapshot(self):
        now = self.clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("receiver clock must supply a timezone-aware datetime")
        return now.astimezone(UTC)

    def problem(self, timestamp: str, now: datetime) -> str | None:
        instant = _parse_rfc3339(timestamp)
        if instant < _parse_rfc3339((now - self.maximum_age).isoformat()):
            return "declared timestamp exceeds the receiver's maximum age"
        if instant > _parse_rfc3339((now + self.future_skew).isoformat()):
            return "declared timestamp exceeds the receiver's permitted future skew"
        return None


class FileKeyDirectory(KeyDirectory):
    """A JSON key directory:

    {
      "keys": [
        {
          "key_id": "device://tpm/hyperion-local-01",
          "sig_alg": "ml-dsa-65",
          "public_key_b64": "...",
          "agent_id": "hyperion-local-01",
          "authorized_from": "2026-01-01T00:00:00Z",
          "authorized_until": null
        }
      ]
    }
    """

    def __init__(self, path: str | Path):
        self._by_id: dict[str, KeyAuthorityRecord] = {}
        data = loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("keys"), list):
            raise TypeError("expected a public key directory with a keys array")
        for entry in data["keys"]:
            rec = KeyAuthorityRecord(
                key_id=entry["key_id"],
                sig_alg=entry["sig_alg"],
                public_key=base64.b64decode(entry["public_key_b64"], validate=True),
                agent_id=entry["agent_id"],
                authorized_from=entry.get("authorized_from"),
                authorized_until=entry.get("authorized_until"),
                revoked=entry.get("revoked", False),
            )
            if rec.key_id in self._by_id:
                raise ValueError("duplicate key identifier in directory")
            self._by_id[rec.key_id] = rec

    @classmethod
    def create(cls, path: str | Path, records: list[KeyAuthorityRecord]) -> FileKeyDirectory:
        if len({r.key_id for r in records}) != len(records):
            raise ValueError("duplicate key identifier in directory")
        payload = {
            "keys": [
                {
                    "key_id": r.key_id,
                    "sig_alg": r.sig_alg,
                    "public_key_b64": base64.b64encode(r.public_key).decode("ascii"),
                    "agent_id": r.agent_id,
                    "authorized_from": r.authorized_from,
                    "authorized_until": r.authorized_until,
                    **({"revoked": True} if r.revoked else {}),
                }
                for r in records
            ]
        }
        replace_bytes(Path(path), json.dumps(payload, indent=2).encode("utf-8"))
        return cls(path)

    def records(self) -> list[KeyAuthorityRecord]:
        return list(self._by_id.values())

    def resolve(self, key_id: str) -> KeyAuthorityRecord | None:
        return self._by_id.get(key_id)


class StaticKeyDirectory(KeyDirectory):
    """In-memory directory, handy for tests and embedded consumers."""

    def __init__(self, records: Iterable[KeyAuthorityRecord] = ()):
        self._by_id = {r.key_id: r for r in records}

    def add(self, record: KeyAuthorityRecord) -> None:
        self._by_id[record.key_id] = record

    def resolve(self, key_id: str) -> KeyAuthorityRecord | None:
        return self._by_id.get(key_id)


__all__ = [
    "FileKeyDirectory",
    "KeyAuthorityRecord",
    "KeyDirectory",
    "ReceiverTimePolicy",
    "KeyResolutionError",
    "StaticKeyDirectory",
]
