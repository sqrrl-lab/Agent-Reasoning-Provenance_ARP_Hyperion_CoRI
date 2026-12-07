"""JSON decoding and atomic local file publication for the reference tools."""

import json
import os
import tempfile
from pathlib import Path


def _object(pairs):
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise ValueError("duplicate JSON object member")
        obj[name] = value
    return obj


def _invalid_number(value):
    raise ValueError(f"invalid JSON number: {value}")


def loads(text):
    return json.loads(text, object_pairs_hook=_object, parse_constant=_invalid_number)


def replace_bytes(path: Path, data: bytes) -> None:
    """Sync the replacement before publishing it in the same directory."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            tmp.close()
            temp_path.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp_path, path)
        if os.name == "posix":
            fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    finally:
        temp_path.unlink(missing_ok=True)
