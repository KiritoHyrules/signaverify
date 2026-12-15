import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]


class AuditCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "dataset"
        for index, (folder, name) in enumerate(
            (("full_org", "original_1_1.png"), ("full_forg", "forgeries_1_1.png"))
        ):
            path = self.data / folder / name
            path.parent.mkdir(parents=True)
            image = Image.new("L", (20, 20), 255)
            ImageDraw.Draw(image).line((1, 2 + index, 17, 10), fill=0, width=2)
            image.save(path)
        config = json.loads((ROOT / "contracts/config.json").read_bytes())
        config.update(expected_writers=1, expected_genuine_per_writer=1, expected_forged_per_writer=1)
        self.config = self.root / "config.json"
        self.config.write_text(json.dumps(config), encoding="utf-8")
        self.out = self.root / "audit"

    def audit(self):
        return subprocess.run(
            [sys.executable, str(ROOT / "main.py"), "--config", str(self.config),
             "audit", "--dataset-root", str(self.data), "--out", str(self.out)],
            cwd=self.root, capture_output=True,
        )

    def test_writes_private_outputs_and_does_not_overwrite(self):
        result = self.audit()
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
        self.assertEqual({p.name for p in self.out.iterdir()}, {"images.csv", "audit.json"})
        images = (self.out / "images.csv").read_bytes()
        report = json.loads((self.out / "audit.json").read_bytes())
        self.assertTrue(report["ok"])
        self.assertEqual(report["images"], 2)
        self.assertEqual(report["manifest_sha256"], hashlib.sha256(images).hexdigest())
        retry = self.audit()
        self.assertEqual(retry.returncode, 2)
        self.assertIn(b"directorio nuevo", retry.stderr)
        self.assertEqual((self.out / "images.csv").read_bytes(), images)
        self.assertEqual(json.loads((self.out / "audit.json").read_bytes()), report)

    def test_quality_failure_exports_report_but_invalid_input_does_not(self):
        (self.data / "full_forg/forgeries_1_1.png").unlink()
        result = self.audit()
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads((self.out / "audit.json").read_bytes())["ok"])
        self.out = self.root / "missing-output"
        self.data = self.root / "missing-input"
        result = self.audit()
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.out.exists())
        self.assertNotIn(str(self.root).encode(), result.stderr)
