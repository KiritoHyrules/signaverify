from contextlib import contextmanager, redirect_stderr, redirect_stdout
import errno
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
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
        first = self.build()
        self.assertEqual(first.returncode, 0, first.stderr)
        original = self.output.read_bytes()
        result = self.build()
        self.assertEqual(result.returncode, 1)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(self.output.read_bytes(), original)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_existing_package_keeps_collision_diagnostic_when_disk_is_full(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        before = hashlib.sha256(self.output.read_bytes()).hexdigest()
        main = runpy.run_path(str(self.root / "ops/build_release.py"))["main"]
        actual_open = Path.open
        stdout, stderr = StringIO(), StringIO()

        @contextmanager
        def fail_after_exclusive_open(path, mode="r", *args, **kwargs):
            with actual_open(path, mode, *args, **kwargs) as stream:
                if mode == "xb":
                    stream.write(b"PK\x03\x04")
                    stream.flush()
                    raise OSError(errno.ENOSPC, "simulated disk full")
                yield stream

        with (
            patch.object(sys, "argv", [str(SCRIPT), "--source-sha", self.sha]),
            patch.object(Path, "open", fail_after_exclusive_open),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
            self.assertRaises(SystemExit) as failure,
        ):
            main()

        self.assertEqual(failure.exception.code, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "Package already exists; preserve it before rebuilding.\n")
        self.assertEqual(hashlib.sha256(self.output.read_bytes()).hexdigest(), before)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_write_failure_leaves_no_final_zip_or_temporary_files(self):
        build = runpy.run_path(str(self.root / "ops/build_release.py"))["build"]
        actual_open = Path.open

        @contextmanager
        def fail_after_prefix(path, *args, **kwargs):
            with actual_open(path, *args, **kwargs) as stream:
                def write_prefix(data):
                    stream.write(data[:32])
                    stream.flush()
                    self.assertEqual(path.stat().st_size, 32)
                    raise OSError(errno.ENOSPC, "simulated disk full")

                output = Mock(wraps=stream)
                output.write.side_effect = write_prefix
                yield output

        with patch.object(Path, "open", fail_after_prefix):
            with self.assertRaisesRegex(OSError, "simulated disk full"):
                build(self.sha)
        self.assertFalse(self.output.exists(), "a partially written ZIP was exposed")
        self.assertEqual(list(self.output.parent.iterdir()), [])
        self.assertEqual(self.build().returncode, 0)
        self.assertTrue(zipfile.is_zipfile(self.output))

    def test_publish_keeps_a_package_created_by_a_concurrent_build(self):
        build = runpy.run_path(str(self.root / "ops/build_release.py"))["build"]
        actual_link = os.link

        def publish_first(source, destination):
            self.assertFalse(destination.exists())
            self.assertTrue(zipfile.is_zipfile(source))
            with zipfile.ZipFile(destination, "x") as competing:
                competing.writestr("winner.txt", b"another completed package")
            actual_link(source, destination)

        with patch.object(os, "link", side_effect=publish_first):
            with self.assertRaises(FileExistsError):
                build(self.sha)
        with zipfile.ZipFile(self.output) as archive:
            self.assertEqual(archive.read("winner.txt"), b"another completed package")
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_missing_runtime_member_fails_without_an_archive(self):
        self.git("rm", "-q", "web/static/fixture.js")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "missing asset")
        result = self.build(self.git("rev-parse", "HEAD").stdout.strip())
        self.assertEqual(result.returncode, 1)
        self.assertIn("web/static/fixture.js", result.stderr)
        self.assertFalse(self.output.parent.exists())

    def test_replacement_ref_does_not_change_exact_commit_snapshot(self):
        first = self.build()
        self.assertEqual(first.returncode, 0, first.stderr)
        original = self.output.read_bytes()
        self.output.unlink()

        (self.root / "main.py").write_bytes(b"replacement payload\n")
        self.git("add", "main.py")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "replacement snapshot")
        self.git("replace", self.sha, "HEAD")

        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.read_bytes(), original)

    def test_symlink_and_gitlink_runtime_members_are_rejected(self):
        path = "web/static/fixture.js"
        link_blob = self.git("rev-parse", f"{self.sha}:README.md").stdout.strip()
        for mode, obj in (("120000", link_blob), ("160000", self.sha)):
            with self.subTest(mode=mode):
                self.git("update-index", "--cacheinfo", f"{mode},{obj},{path}")
                self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                         "commit", "-qm", f"runtime member mode {mode}")
                result = self.build(self.git("rev-parse", "HEAD").stdout.strip())
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr,
                                 f"Missing or non-regular runtime member: {path}\n")
                self.assertFalse(self.output.parent.exists())
