"""Run a Linux fixture-only startup, evidence and shutdown check against a built binary."""

import argparse
import json
import os
import socket
import sqlite3
import subprocess
import tempfile
import time
from pathlib import Path


def status(control_socket):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(3)
        client.connect(str(control_socket))
        client.sendall(b"GET /status HTTP/1.0\r\nHost: localhost\r\n\r\n")
        with client.makefile("rb") as stream:
            headers, body = stream.read().split(b"\r\n\r\n", 1)
            if b" 200 " not in headers.splitlines()[0]:
                raise RuntimeError("control status request failed")
            return json.loads(body)


def smoke(binary: Path):
    with tempfile.TemporaryDirectory(prefix="chrm-") as work:
        root = Path(work)
        watched = root / "fixtures"
        watched.mkdir()
        config = root / "config/chrm"
        config.mkdir(parents=True)
        state = root / "state"
        (config / "config.toml").write_text(f"""
[daemon]
state_dir = "{state}"
[ledger]
db_path = "{state}/decisions.db"
jsonl_path = "{state}/records.jsonl"
[proxy]
enabled = false
[sensors]
process_enabled = false
watched_paths = ["{watched}"]
[reasoning]
alert_threshold = 0.0
quarantine_threshold = 1.0
""", encoding="utf-8")
        env = {"XDG_CONFIG_HOME": str(config.parent), "PATH": os.defpath,
               "RAYON_NUM_THREADS": "2", "TOKIO_WORKER_THREADS": "2"}
        with (root / "run.log").open("w+") as log:
            process = subprocess.Popen([str(binary.resolve())], cwd=root, env=env,
                                       stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 90
                control = state / "control.sock"
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        log.seek(0)
                        raise RuntimeError(f"early daemon exit:\n{log.read()[-1500:]}")
                    if control.exists() and "version" in status(control):
                        # Repeat the benign write until the filesystem watcher is attached.
                        (watched / "record.txt").write_text("fixture\n", encoding="utf-8")
                        with sqlite3.connect(state / "decisions.db") as db:
                            rows = db.execute("SELECT chain_hash FROM decisions WHERE source='file'").fetchall()
                        export = state / "records.jsonl"
                        if rows and export.exists():
                            # SQLite commits before the durable JSONL export.
                            lines = export.read_bytes().splitlines(keepends=True)
                            hashes = {json.loads(line)["chain_hash"] for line in lines if line.endswith(b"\n")}
                            if any(value in hashes for (value,) in rows):
                                break
                    time.sleep(0.15)
                else:
                    raise RuntimeError("timed out waiting for matching SQLite and JSONL evidence")
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
            if process.returncode != 0:
                raise RuntimeError(f"shutdown returned {process.returncode}")
        print("Control status, synthetic file evidence in SQLite and JSONL, and shutdown passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    smoke(parser.parse_args().binary)
