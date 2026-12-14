import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "ops" / "build_release.py"
PAYLOAD = {
    "README.md", "main.py", "requirements.txt", "constraints-windows-py312.txt",
    "contracts/COMMON.md", "contracts/config.json", "docs/ENTREGA_R00.md",
    "web/README.md", "web/static/dashboard.css", "web/static/fixture.css",
    "web/static/fixture.js", "web/static/mark.svg", "web/templates/dashboard.html",
    "web/templates/fixture.html", "tests/fixtures/metrics_example.json",
}


class ReleaseBuildTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        for name in PAYLOAD | {"src/engine.py", ".local/private.txt", "data/fixture.png"}:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"Synthetic test bytes for {name}\n".encode())
        self.git("add", "-A")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "synthetic candidate")
        self.sha = self.git("rev-parse", "HEAD").stdout.strip()
        (self.root / "ops").mkdir()
        shutil.copyfile(SCRIPT, self.root / "ops/build_release.py")
        self.output = self.root / "delivery" / f"signaverify-preliminary-{self.sha[:12]}.zip"

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=True)

    def build(self, sha=None):
        return subprocess.run([sys.executable, str(self.root / "ops/build_release.py"),
                               "--source-sha", sha or self.sha],
                              cwd=self.root.parent, capture_output=True, text=True)

    def test_snapshot_is_reproducible_allowlisted_and_independent_of_working_files(self):
        (self.root / "main.py").write_bytes(b"Uncommitted local bytes")
        first = self.build()
        self.assertEqual(first.returncode, 0, first.stderr)
        archive_bytes = self.output.read_bytes()
        self.assertIn(hashlib.sha256(archive_bytes).hexdigest(), first.stdout)
        members = (PAYLOAD - {"tests/fixtures/metrics_example.json"}) | {"demo/metrics.json"}
        with zipfile.ZipFile(self.output) as archive:
            self.assertCountEqual(archive.namelist(), members | {"release-manifest.json"})
            self.assertEqual(archive.read("main.py"), b"Synthetic test bytes for main.py\n")
            manifest = json.loads(archive.read("release-manifest.json"))
            self.assertEqual(manifest, {"kind": "preliminary-fixture", "source_sha": self.sha,
                                       "files_sha256": {name: hashlib.sha256(archive.read(name)).hexdigest()
                                                        for name in members}})
        self.output.unlink()
        self.assertEqual(self.build().returncode, 0)
        self.assertEqual(self.output.read_bytes(), archive_bytes)

    def test_existing_output_is_not_overwritten(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b"existing")
        result = self.build()
        self.assertEqual(result.returncode, 1)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(self.output.read_bytes(), b"existing")

    def test_missing_runtime_member_fails_without_an_archive(self):
        self.git("rm", "-q", "web/static/fixture.js")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "missing asset")
        result = self.build(self.git("rev-parse", "HEAD").stdout.strip())
        self.assertEqual(result.returncode, 1)
        self.assertIn("web/static/fixture.js", result.stderr)
        self.assertFalse(self.output.parent.exists())
