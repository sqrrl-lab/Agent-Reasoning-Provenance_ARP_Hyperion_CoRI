"""Prepare the reviewed Rust derivative from its preserved ZIP in a fresh directory."""

import argparse
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "Hyperion_RECHECKED_compile-fixed_DERIVED_2026-09-23.zip"
PREFIX = "Hyperion_RECHECKED_compile-fixed_DERIVED/"
SHA256 = "df36dc87c30917b6575a61b6af624ebab05c3c6063e9d6b4ea2a5494790c7284"


def prepare(destination: Path):
    destination = destination.absolute()
    if destination.exists():
        raise FileExistsError(f"Choose a new directory: {destination}")
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != SHA256:
        raise ValueError("archive digest differs from the reviewed snapshot")
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        crate = Path(work) / "crate"
        crate.mkdir()
        with ZipFile(ARCHIVE) as source:
            for name in source.namelist():
                if not name.startswith(PREFIX) or name.endswith("/"):
                    continue
                path = PurePosixPath(name.removeprefix(PREFIX))
                if path.parts[0] not in {"src", "benches", "Cargo.toml", "Cargo.lock"}:
                    continue
                target = crate.joinpath(*path.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read(name))
        # Keep git apply scoped to the copy even inside a parent Git worktree.
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=work)
        subprocess.run(["git", "apply", str(ROOT / "hyperion/archived-runtime.patch")],
                       cwd=crate, env=env, check=True)
        crate.rename(destination)
    print(f"Prepared Rust research derivative in {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory under an existing parent")
    prepare(parser.parse_args().destination)
