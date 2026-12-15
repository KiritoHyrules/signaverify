"""Build the reproducible code-only preliminary package from a Git commit."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = (
    "README.md", "main.py", "requirements.txt", "constraints-windows-py312.txt",
    "contracts/COMMON.md", "contracts/config.json", "docs/ENTREGA_R00.md",
    "web/README.md", "web/static/dashboard.css", "web/static/fixture.css",
    "web/static/fixture.js", "web/static/mark.svg", "web/templates/dashboard.html",
    "web/templates/fixture.html",
)
INPUTS = {path: path for path in RUNTIME} | {"demo/metrics.json": "tests/fixtures/metrics_example.json"}


def git(*args):
    result = subprocess.run(["git", "--no-replace-objects", *args], cwd=ROOT,
                            capture_output=True, check=False)
    if result.returncode:
        raise ValueError(f"Git {args[0]} failed for the selected source commit.")
    return result.stdout


def snapshot(sha):
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or git("cat-file", "-t", sha) != b"commit\n":
        raise ValueError("Expected an exact Git commit SHA.")
    records = git("ls-tree", "-rz", sha, "--", *INPUTS.values()).split(b"\0")
    entries = {}
    for record in filter(None, records):
        metadata, name = record.split(b"\t", 1)
        mode, kind, blob = metadata.decode("ascii").split()
        if mode == "100644" and kind == "blob":
            entries[name.decode("utf-8")] = blob
    members = {}
    for name, path in INPUTS.items():
        if path not in entries:
            raise ValueError(f"Missing or non-regular runtime member: {path}")
        members[name] = git("cat-file", "blob", entries[path])
    return members


def build(sha):
    payload = snapshot(sha)
    manifest = {"kind": "preliminary-fixture", "source_sha": sha,
                "files_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in payload.items()}}
    payload["release-manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, content in sorted(payload.items()):
            member = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, content)

    destination = ROOT / "delivery"
    if destination.is_symlink() or destination.is_junction():
        raise ValueError("delivery/ must be a local directory, not a link.")
    destination.mkdir(exist_ok=True)
    path = destination / f"signaverify-preliminary-{sha[:12]}.zip"
    if os.path.lexists(path):
        raise FileExistsError(path)
    data = stream.getvalue()
    with tempfile.TemporaryDirectory(dir=destination, prefix=".signaverify-") as temporary:
        pending = Path(temporary) / "archive.tmp"
        with pending.open("xb") as output:
            if output.write(data) != len(data):
                raise OSError("Incomplete ZIP write.")
            output.flush()
            os.fsync(output.fileno())
        # A same-volume hard link publishes a complete file without replacing a winner.
        os.link(pending, path)
    return path, hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-sha", required=True, help="full reviewed Git commit SHA to package")
    args = parser.parse_args()
    try:
        output, digest = build(args.source_sha)
    except FileExistsError:
        parser.exit(1, "Package already exists; preserve it before rebuilding.\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"{output.relative_to(ROOT).as_posix()}\nSHA-256: {digest}")


if __name__ == "__main__":
    main()
