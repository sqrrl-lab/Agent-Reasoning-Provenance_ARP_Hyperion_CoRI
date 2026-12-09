"""Signed observations from a local release gate. The proposal remains an ARP v0.1 record."""
from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from pathlib import Path

from filelock import FileLock

from .canonical import canonical_bytes
from .crypto import b64decode, b64encode, prefixed_digest, sign, verify_signature
from .errors import ConformanceError
from .jsonio import loads, replace_bytes


def _digest(value):
    return prefixed_digest("sha-256", canonical_bytes(value))


def _binding(proposal):
    integrity = proposal["integrity"]
    return {"profile": "arp-local-release/1", "proposal": _digest(proposal),
            "record_id": proposal["record_id"], "agent_id": proposal["agent"]["id"],
            "sig_alg": integrity["sig_alg"], "key_id": integrity["key_id"]}


def _journal_path(ledger_path, binding):
    path = Path(ledger_path)
    return path.with_name(path.name + ".release-" + binding["proposal"].split(":")[1] + ".json")


def _allowed(prior, state):
    if prior is None:
        return state in ("withheld", "dispatch_started", "released_without_callback")
    return prior == "dispatch_started" and state in ("callback_returned", "callback_raised")


def _read(path):
    try:
        return loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def read_release_receipts(ledger_path, proposal):
    """Read the local journal for the exact signed proposal. An absent journal yields []."""
    return _read(_journal_path(ledger_path, _binding(proposal)))


def verify_release_receipts(proposal, receipts, key_directory):
    """Authenticate local observations against an independently verified proposal."""
    binding = _binding(proposal)
    if not isinstance(receipts, list) or len(receipts) > 2:
        raise ConformanceError("invalid release journal")
    key = key_directory.resolve(binding["key_id"]) if receipts else None
    previous = None
    states = []
    for receipt in receipts:
        if not isinstance(receipt, dict) or set(receipt) != {"event", "signature"}:
            raise ConformanceError("invalid receipt envelope")
        event = receipt["event"]
        if not isinstance(event, dict) or set(event) != (set(binding) | {"state", "observed_at", "previous"}):
            raise ConformanceError("invalid receipt fields")
        if any(event[name] != value for name, value in binding.items()):
            raise ConformanceError("receipt belongs to another proposal or signer")
        state = event["state"]
        if event["previous"] != previous or not _allowed(states[-1] if states else None, state):
            raise ConformanceError("inconsistent release journal")
        if key is None or key.key_id != binding["key_id"] or key.sig_alg != binding["sig_alg"]:
            raise ConformanceError("receipt key does not match enrollment")
        try:
            authorized = key_directory.is_authorized(key, binding["agent_id"], event["observed_at"])
            signature = b64decode(receipt["signature"]) if isinstance(receipt["signature"], str) else b""
        except (TypeError, ValueError, OverflowError) as exc:
            raise ConformanceError("invalid release receipt encoding or timestamp") from exc
        if not authorized:
            raise ConformanceError("receipt signer is not authorized at the declared observation time")
        if not verify_signature(key.sig_alg, key.public_key, canonical_bytes(event), signature):
            raise ConformanceError("invalid receipt signature")
        previous = _digest(receipt)
        states.append(state)
    return tuple(states)


class ReleaseJournal:
    def __init__(self, ledger_path, proposal, signing_key):
        self.binding = _binding(proposal)
        self.path = _journal_path(ledger_path, self.binding) if ledger_path is not None else None
        self._key = signing_key
        self._events = []

    @property
    def receipts(self):
        return copy.deepcopy(self._events)

    def append(self, state):
        last = self._events[-1] if self._events else None
        if not _allowed(last["event"]["state"] if last else None, state):
            raise ConformanceError("invalid release transition")
        event = dict(self.binding, state=state, observed_at=datetime.now(UTC).isoformat(),
                     previous=_digest(last) if last else None)
        signature = sign(self.binding["sig_alg"], self._key, canonical_bytes(event))
        updated = [*self._events, {"event": event, "signature": b64encode(signature)}]
        if self.path is not None:
            with FileLock(str(self.path) + ".lock"):
                if _read(self.path) != self._events:
                    raise ConformanceError("release journal changed on disk")
                replace_bytes(self.path, json.dumps(updated, ensure_ascii=False).encode("utf-8"))
        self._events = updated
