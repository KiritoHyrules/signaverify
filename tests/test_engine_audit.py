from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
import zipfile

from PIL import Image
import main


class CedarAuditTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.root = self.temp / "dataset"
        self.org = self.root / "signatures/full_org/original_1_1.png"
        self.forg = self.root / "signatures/full_forg/forgeries_1_1.png"
        for index, path in enumerate((self.org, self.forg)):
            path.parent.mkdir(parents=True)
            image = Image.new("L", (12, 8), 255)
            image.putpixel((index, 2), 0)
            image.save(path)
        self.config = dict(expected_writers=1, expected_genuine_per_writer=1,
                           expected_forged_per_writer=1, max_image_pixels=1000)

    def audit(self):
        return main.audit_dataset(self.root, self.config)

    def test_directory_and_zip_match_contract(self):
        frame, audit = self.audit()
        self.assertTrue(audit["ok"])
        self.assertEqual(audit["counts_per_writer"], {"CEDAR:001": {"Genuina": 1, "Falsa": 1}})
        self.assertEqual(frame["etiqueta"].tolist(), [0, 1])
        self.assertEqual(frame["id_firma"].tolist(), [1, 2])
        self.assertEqual(frame["cantidad_pixeles"].tolist(), [96, 96])
        self.assertEqual(frame.loc[1, "sha256"], sha256(self.org.read_bytes()).hexdigest())
        for field in ["id_imitador", "id_referencia", "fecha_registro", "descriptor_SIFT"]:
            self.assertTrue(frame[field].isna().all())
        csv = frame.to_csv(index=False, na_rep="", lineterminator="\n").encode("utf-8")
        self.assertEqual(audit["manifest_sha256"], sha256(csv).hexdigest())
        json.dumps(audit, allow_nan=False)
        archive = self.temp / "fixture.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for path in [self.org, self.forg]:
                z.write(path, path.relative_to(self.root))
            z.writestr("signatures/Readme.txt", "fixture")
        zipped, report = main.audit_dataset(archive, self.config)
        self.assertTrue(frame.equals(zipped))
        self.assertEqual(audit, report)

    def test_duplicate_pixels_across_labels(self):
        with Image.open(self.org) as image:
            image.convert("RGB").save(self.forg)
        frame, report = self.audit()
        self.assertFalse(report["ok"])
        self.assertEqual(report["duplicate_groups"]["archivo"], 0)
        self.assertEqual(report["duplicate_groups"]["pixeles"], 1)
        self.assertTrue(frame["motivo_calidad"].str.contains("conflicto_titular_o_clase").all())
        self.forg.write_bytes(self.org.read_bytes())
        self.assertEqual(self.audit()[1]["duplicate_groups"]["archivo"], 1)

    def test_invalid_images_stay_in_manifest(self):
        self.org.write_bytes(b"broken")
        Image.new("L", (10, 8), 255).save(self.forg)
        frame, audit = self.audit()
        self.assertEqual(audit["invalid"], 2)
        self.assertEqual(set(frame["motivo_calidad"]), {"imagen_ilegible", "imagen_uniforme"})
        self.assertFalse(audit["ok"])

    def test_incomplete_or_inconsistent_layout(self):
        self.forg.rename(self.forg.with_name("original_1_1.png"))
        frame, report = self.audit()
        self.assertIn("nombre_invalido", frame["motivo_calidad"].dropna().tolist())
        self.assertFalse(report["counts_match"])
        self.assertFalse(report["ok"])

    def test_missing_input(self):
        with self.assertRaises(FileNotFoundError):
            main.audit_dataset(self.temp / "missing", self.config)
