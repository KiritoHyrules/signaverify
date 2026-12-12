import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import main


ROOT = Path(__file__).resolve().parents[1]
WEB_DEPS = all(importlib.util.find_spec(name) for name in ("flask", "PIL"))


@unittest.skipUnless(WEB_DEPS, "Install project requirements to run web fixture tests")
class WebFixtureTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config = json.loads((ROOT / "contracts/config.json").read_text(encoding="utf-8"))
        self.client = self.make_client()

    def make_client(self, **limits):
        return main.create_app(
            self.config | limits, self.work / "captures",
            self.work / "model.json", self.work / "results",
        ).test_client()

    @staticmethod
    def image(fmt="PNG", size=(32, 16)):
        from PIL import Image, ImageDraw

        image = Image.new("RGB", size, "white")
        ImageDraw.Draw(image).line((1, 2, 12, 8), fill="black", width=2)
        stream = io.BytesIO()
        image.save(stream, format=fmt)
        return stream.getvalue()

    def post(self, endpoint, data, image=None, *, client=None, **kwargs):
        if image is not None:
            data = data | {"image": (io.BytesIO(image), "test.png", "image/png")}
        return (client or self.client).post(
            f"/api/{endpoint}", data=data, content_type="multipart/form-data", **kwargs
        )

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.get_data(as_text=True))
        self.assertEqual(set(response.json), {"error_code", "message"})
        self.assertEqual(response.json["error_code"], code)

    def test_navigation_and_pending_states(self):
        routes = ("/", "/verify", "/capture", "/imitate", "/dashboard")
        for route in routes:
            with self.subTest(route=route):
                result = self.client.get(route)
                self.assertEqual(result.status_code, 200)
                html = result.get_data(as_text=True)
                self.assertIn('lang="es"', html)
                self.assertIn("Modo fixture", html)
                self.assertIn('aria-current="page"', html)
                for link in routes:
                    self.assertIn(f'href="{link}"', html)
                self.assertIn("default-src 'none'", result.headers["Content-Security-Policy"])
        self.assertIn("Comenzar verificación", self.client.get("/").get_data(as_text=True))
        self.assertIn("Datos de prueba, no resultados científicos", self.client.get("/dashboard").get_data(as_text=True))

    def test_verify_accepts_png_jpeg_without_emitting_a_decision_or_persisting(self):
        for fmt in ("PNG", "JPEG"):
            with self.subTest(fmt=fmt):
                self.assert_error(self.post("verify", {"owner_id": "fixture-demo"}, self.image(fmt)),
                                  503, "model_unavailable")
        self.assertEqual(list(self.work.iterdir()), [])

    def test_verify_validation_and_retry(self):
        owner = {"owner_id": "fixture-demo"}
        self.assert_error(self.post("verify", owner), 400, "missing_image")
        self.assert_error(self.post("verify", owner, b"not a png"), 422, "invalid_image")
        self.assert_error(self.post("verify", {"owner_id": "fixture-empty"}, self.image()),
                          422, "insufficient_references")
        self.assert_error(self.post("verify", owner, self.image()), 503, "model_unavailable")

    def test_capture_validates_contract_without_fake_local_or_cloud_success(self):
        fields = {"owner_id": "demo-01", "actor_id": "demo-01", "type": "Genuina", "consent": "true"}
        for change in ({"consent": "false"}, {"actor_id": "other"}, {"owner_id": "../demo"},
                       {"type": "Falsa"}, {"owner_name": "<script>"}, {"owner_id": "CEDAR:001"}):
            with self.subTest(change=change):
                self.assert_error(self.post("captures", fields | change, self.image()), 400, "invalid_fields")
        self.assert_error(self.post("captures", fields, self.image("JPEG")), 422, "invalid_image")
        self.assert_error(self.post("captures", fields, self.image()), 503, "capture_pending")
        self.assertEqual(list(self.work.iterdir()), [])

    def test_limits_apply_to_multipart_bytes_file_bytes_and_pixels(self):
        fields = {"owner_id": "fixture-demo"}
        client = self.make_client(max_upload_bytes=256, max_image_pixels=512)
        self.assert_error(self.post("verify", fields, b"x" * 257, client=client), 413, "upload_too_large")
        self.assert_error(self.post("verify", fields, b"x" * 70_000, client=client), 413, "upload_too_large")
        self.assert_error(self.post("verify", fields, self.image(size=(33, 16)), client=client),
                          422, "invalid_image")

    def test_rejects_incomplete_png_and_uniform_gray(self):
        from PIL import Image

        complete = self.image()
        self.assertEqual(complete[-8:-4], b"IEND")
        gray = io.BytesIO()
        Image.new("RGB", (24, 12), "gray").save(gray, format="PNG")
        inputs = {"missing_iend": complete[:-12], "uniform_gray": gray.getvalue()}
        routes = (
            ("verify", {"owner_id": "fixture-demo"}, "PNG/JPG"),
            ("captures", {
                "owner_id": "demo-01", "actor_id": "demo-01",
                "type": "Genuina", "consent": "true",
            }, "PNG"),
        )
        for endpoint, fields, formats in routes:
            for case, payload in inputs.items():
                with self.subTest(endpoint=endpoint, case=case):
                    response = self.post(endpoint, fields, payload)
                    self.assert_error(response, 422, "invalid_image")
                    self.assertEqual(
                        response.json["message"],
                        f"Usa una imagen {formats} válida, con trazo visible y dentro del límite de píxeles.",
                    )
                    self.assertEqual(list(self.work.iterdir()), [])

    def test_local_host_and_origin_guards(self):
        self.assert_error(self.post("verify", {}, headers={"Origin": "https://example.invalid"}),
                          400, "invalid_origin")
        self.assertEqual(self.client.get("/", base_url="http://example.invalid").status_code, 400)

    def test_serve_help_and_audit_stub_stay_distinct(self):
        def cli(*args):
            return subprocess.run([sys.executable, str(ROOT / "main.py"), *args], capture_output=True)

        help_result = cli("serve", "--help")
        self.assertEqual(help_result.returncode, 0)
        for option in (b"--capture-root", b"--model", b"--results"):
            self.assertIn(option, help_result.stdout)
        audit = cli("audit", "--dataset-root", str(self.work), "--out", str(self.work / "out"))
        self.assertEqual(audit.returncode, 2)
        self.assertIn(b"BOOTSTRAP: audit", audit.stderr)
        self.assertEqual(list(self.work.iterdir()), [])
