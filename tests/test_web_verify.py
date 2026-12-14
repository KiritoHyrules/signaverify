import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

import main


ROOT = Path(__file__).resolve().parents[1]


class WebVerifyTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config_bytes = (ROOT / "contracts/config.json").read_bytes()
        self.config_hash = hashlib.sha256(self.config_bytes).hexdigest()
        self.config = json.loads(self.config_bytes)
        self.model_path = self.work / "model.json"
        self.catalog_path = self.work / "catalog.json"
        self.model = dict(
            schema_version="1.0", config_sha256=self.config_hash, feature_names=[
                f"{kind}_{name}" for kind in self.config["descriptors"]
                for name in self.config["feature_components"]
            ], scaler_mean=[0]*12, scaler_scale=[1]*12, coef=[.05]*12,
            intercept=.5, threshold=.4, baseline_threshold=.5, source_commit="1"*40,
            training_manifest_sha256="2"*64, split_sha256="3"*64, frozen=False,
        )
        self.write_model()
        self.refs = []
        for index in range(5):
            file = self.work / f"ref-{index}.png"
            file.write_bytes(self.image(index))
            self.refs.append(dict(id_firma=str(index + 1), path=file.name,
                                  sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
        self.write_catalog(self.refs)

    @staticmethod
    def image(index, fmt="PNG"):
        img = Image.new("RGB", (180, 100), "white")
        draw = ImageDraw.Draw(img)
        draw.polygon([(8, 58), (36 + index, 12), (76, 62), (126, 22)], outline="black", width=3)
        draw.ellipse((81, 35, 148, 76 + index), outline="black", width=4)
        stream = io.BytesIO()
        img.save(stream, format=fmt)
        return stream.getvalue()

    def write_model(self):
        self.model_path.write_text(json.dumps(self.model), encoding="utf-8")
        self.model_path.with_suffix(".json.sha256").write_text(
            hashlib.sha256(self.model_path.read_bytes()).hexdigest(), encoding="utf-8",
        )

    def write_catalog(self, refs):
        self.catalog_path.write_text(json.dumps(dict(schema_version="1.0", source="CEDAR", owners=[
            dict(owner_id="CEDAR:private-fixture-id", references=refs),
        ])), encoding="utf-8")

    def client(self, *, catalog=True, **options):
        return main.create_app(self.config, self.work / "capture", self.model_path,
                               self.work / "results", reference_catalog=self.catalog_path if catalog else None,
                               **({"config_sha256": self.config_hash} | options)).test_client()

    def post(self, client, payload=None, owner="CEDAR:demo-1"):
        data = self.image(6) if payload is None else payload
        return client.post("/api/verify", data={"owner_id": owner, "image": (io.BytesIO(data), "candidate")},
                           content_type="multipart/form-data")

    def test_engine_web_parity_and_no_private_ids_or_candidate_persistence(self):
        client = self.client()
        page = client.get("/verify").get_data(as_text=True)
        self.assertIn("desarrollo calibrado pre-freeze", page.lower())
        self.assertIn("CEDAR:demo-1", page)
        self.assertNotIn("private-fixture-id", page)
        self.assertNotIn("ref-0.png", page)
        before = set(self.work.rglob("*"))
        candidate = self.image(6, "JPEG")
        result = self.post(client, candidate)
        self.assertEqual(result.status_code, 200, result.json)
        with Image.open(io.BytesIO(candidate)) as pixels:
            expected = main.verify_claim(np.asarray(pixels.convert("RGBA")),
                                         [self.work / row["path"] for row in self.refs],
                                         self.model, self.config)
        self.assertEqual(result.json, expected | {"status": "experimental"})
        self.assertEqual(result.headers["Cache-Control"], "no-store")
        self.assertEqual(set(self.work.rglob("*")), before)
        self.assertEqual(client.get("/api/references?owner_id=CEDAR:demo-1").status_code, 400)

    def test_model_errors_fail_closed(self):
        for change in ("checksum", "configuration", "missing", "shape"):
            with self.subTest(change=change):
                self.write_model()
                config_hash = self.config_hash
                if change == "checksum":
                    self.model_path.write_bytes(self.model_path.read_bytes() + b" ")
                elif change == "configuration":
                    config_hash = "9"*64
                elif change == "missing":
                    self.model_path.unlink()
                else:
                    self.model.pop("coef")
                    self.write_model()
                response = self.post(self.client(config_sha256=config_hash))
                self.assertEqual(response.status_code, 503)
                self.assertEqual(set(response.json), {"error_code", "message"})

    def test_missing_foreign_or_invalid_reference_and_bad_candidate(self):
        for refs in (self.refs[:4], self.refs[:4] + [self.refs[0]], self.refs[:4] + [
            self.refs[-1] | {"path": "../outside.png"}
        ], self.refs[:4] + [self.refs[-1] | {"sha256": "0"*64}]):
            self.write_catalog(refs)
            self.assertEqual(self.post(self.client()).status_code, 422)
        self.write_catalog(self.refs)
        self.assertEqual(self.post(self.client(), owner="CEDAR:private-fixture-id").status_code, 422)
        self.assertEqual(self.post(self.client(), b"bad image").status_code, 422)

    def test_operating_threshold_above_one_and_no_evidence(self):
        self.model["threshold"] = np.nextafter(1.0, 2.0).item()
        self.write_model()
        result = self.post(self.client())
        self.assertEqual(result.status_code, 200, result.json)
        self.assertEqual(result.json["threshold"], self.model["threshold"])
        self.assertEqual(result.json["decision"], 0)
        with patch.object(main, "_i1_matching_descriptors", return_value={
            key: None for key in self.config["descriptors"]
        }):
            no_evidence = self.post(self.client())
        self.assertEqual(no_evidence.status_code, 200)
        self.assertEqual((no_evidence.json["model_score"], no_evidence.json["baseline_score"],
                          no_evidence.json["decision"]), (0, 0, 0))
        self.assertTrue(no_evidence.json["quality_warning"])

    def test_consented_local_references_work_without_a_cedar_catalog(self):
        client = self.client(catalog=False)
        self.assertEqual(self.post(client, owner="consented-demo").status_code, 422)
        for index in range(5):
            response = client.post("/api/captures", data={
                "owner_id": "consented-demo", "actor_id": "consented-demo",
                "type": "Genuina", "consent": "true", "image": (io.BytesIO(self.image(index)), "capture.png"),
            }, content_type="multipart/form-data")
            self.assertEqual(response.status_code, 201, response.json)
        page = client.get("/verify").get_data(as_text=True)
        self.assertIn("consented-demo", page)
        self.assertNotIn("CEDAR:demo-1", page)
        result = self.post(client, owner="consented-demo")
        self.assertEqual(result.status_code, 200, result.json)
        self.assertEqual(result.json["status"], "experimental")

    def save_genuine(self, client, owner, payload):
        response = client.post("/api/captures", data={
            "owner_id": owner, "actor_id": owner, "type": "Genuina",
            "consent": "true", "image": (io.BytesIO(payload), "synthetic.png"),
        })
        self.assertEqual(response.status_code, 201, response.json)

    def test_local_owner_with_fixture_alias_is_selectable(self):
        import re

        client = self.client(catalog=False)
        for index in range(5):
            self.save_genuine(client, "fixture-demo", self.image(index))
        page = client.get("/verify").get_data(as_text=True)
        local = re.search(r'<option value="([^"]+)"[^>]*>Captura local 1', page)
        self.assertIsNotNone(local)
        selection = local.group(1)
        self.assertEqual(page.count(f'value="{selection}"'), 1)
        self.assertEqual(self.post(client, owner=selection).status_code, 200)

    def test_unusable_thin_strokes_are_not_model_outages(self):
        image = Image.new("RGB", (180, 100), "white")
        ImageDraw.Draw(image).line((16, 12, 138, 71), fill="black", width=1)
        stream = io.BytesIO()
        image.save(stream, "PNG")
        thin = stream.getvalue()

        client = self.client()
        self.assertEqual(self.post(client).status_code, 200)
        bad_candidate = self.post(client, thin)
        self.assertEqual(bad_candidate.status_code, 422)
        self.assertEqual(bad_candidate.json["error_code"], "invalid_image")

        client = self.client(catalog=False)
        for index in range(4):
            self.save_genuine(client, "thin-demo", self.image(index))
        self.save_genuine(client, "thin-demo", thin)
        result = self.post(client, owner="thin-demo")
        self.assertEqual(result.status_code, 422)
        self.assertEqual(result.json["error_code"], "insufficient_references")
