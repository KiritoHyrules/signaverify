import csv
import hashlib
import io
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, PngImagePlugin

import main


ROOT = Path(__file__).resolve().parents[1]


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.capture_root = self.work / "captures"
        self.store = self.capture_root / "Proyecto_Firmas"
        self.config = json.loads((ROOT / "contracts/config.json").read_text(encoding="utf-8"))
        self.client = self.make_app().test_client()

    def make_app(self):
        return main.create_app(self.config, self.capture_root, self.work / "model", self.work / "results")

    @staticmethod
    def shape():
        image = Image.new("RGB", (48, 32), "white")
        ImageDraw.Draw(image).rectangle((6, 8, 34, 21), outline="black", width=3)
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("untrusted_metadata", "synthetic")
        stream = io.BytesIO()
        image.save(stream, format="PNG", pnginfo=metadata)
        return stream.getvalue()

    def capture(self, owner="alpha", actor=None, kind="Genuina", ref=None, consent="true",
                payload=None, client=None, **extra):
        fields = {"owner_id": owner, "actor_id": owner if actor is None else actor,
                  "type": kind, "consent": consent, **extra}
        if ref is not None:
            fields["reference_id"] = ref
        image = self.shape() if payload is None else payload
        fields["image"] = (io.BytesIO(image), "ignored.png", "image/png")
        return (client or self.client).post("/api/captures", data=fields, content_type="multipart/form-data")

    def refs(self, owner="alpha", client=None):
        response = (client or self.client).get("/api/references", query_string={"owner_id": owner})
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        return response.json["references"]

    def rows(self):
        with (self.store / "metadata.csv").open(encoding="utf-8", newline="") as data:
            return list(csv.DictReader(data))

    def test_genuine_commit_reencodes_and_catalog_counts_persisted_refs(self):
        self.assertEqual(self.refs(), [])
        response = self.capture(owner_name="Alias Sintético")
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
        capture_id = response.json["id_firma"]
        self.assertRegex(capture_id, r"^[1-9][0-9]{0,38}$")
        self.assertEqual(response.json, {"id_firma": capture_id, "local_saved": True, "cloud_status": "local_only"})
        self.assertEqual(self.refs(), [capture_id])
        png = self.store / "owner-alpha" / "Genuine" / f"{capture_id}.png"
        row = json.loads(png.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual(row["sha256"], hashlib.sha256(png.read_bytes()).hexdigest())
        self.assertEqual(row["owner_name"], "Alias Sintético")
        self.assertTrue(row["consent"])
        with Image.open(png) as saved:
            self.assertNotIn("untrusted_metadata", saved.info)
            self.assertEqual(saved.size, (48, 32))
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["id_firma"], rows[0]["etiqueta"], rows[0]["source"]),
                         (capture_id, "1", "capture"))
        image_response = self.client.get(f"/api/references/{capture_id}")
        self.assertEqual(image_response.status_code, 200)
        self.assertEqual(image_response.data, png.read_bytes())
        self.assertEqual(image_response.headers["Cache-Control"], "no-store")
        self.assertNotIn("owner_name", self.client.get("/api/references?owner_id=alpha").json)

    def test_imitation_requires_distinct_actor_and_genuine_reference_of_owner(self):
        original = self.capture().json["id_firma"]
        other = self.capture(owner="beta").json["id_firma"]
        for actor, reference, code in (("ALPHA", original, 400), ("beta", other, 422),
                                       ("beta", None, 400)):
            with self.subTest(actor=actor, ref=reference):
                self.assertEqual(self.capture(actor=actor, kind="Falsa", ref=reference).status_code, code)
        imitation = self.capture(actor="beta", kind="Falsa", ref=original)
        self.assertEqual(imitation.status_code, 201)
        capture_id = imitation.json["id_firma"]
        self.assertTrue((self.store / "owner-alpha" / "Forged" / f"{capture_id}.png").is_file())
        self.assertEqual(self.refs(), [original])
        self.assertEqual(self.client.get(f"/api/references/{capture_id}").status_code, 422)
        self.assertEqual(self.capture(actor="beta", kind="Falsa", ref=capture_id).status_code, 422)
        row = next(item for item in self.rows() if item["id_firma"] == capture_id)
        self.assertEqual((row["id_imitador"], row["id_referencia"], row["etiqueta"]),
                         ("beta", original, "0"))

    def test_invalid_fields_and_image_do_not_create_storage(self):
        for args, expected in (({"owner": "../outside"}, 400), ({"actor": "../outside"}, 400),
                               ({"owner": "CEDAR:001"}, 400), ({"consent": "false"}, 400),
                               ({"owner_name": "<b>alias</b>"}, 400),
                               ({"owner_name": "=1+1"}, 400),
                               ({"kind": "Falsa", "actor": "beta", "ref": "../file"}, 400),
                               ({"payload": b"corrupt"}, 422)):
            with self.subTest(args=args):
                self.assertEqual(self.capture(**args).status_code, expected)
                self.assertFalse(self.capture_root.exists())

    def test_reference_reads_do_not_follow_symlinked_png(self):
        capture_id = self.capture().json["id_firma"]
        if os.name != "nt":
            png = self.store / "owner-alpha" / "Genuine" / f"{capture_id}.png"
            outside = self.work / "outside.png"
            png.rename(outside)
            png.symlink_to(outside)
            self.assertEqual(self.refs(), [])
            self.assertEqual(self.client.get(f"/api/references/{capture_id}").status_code, 422)
            self.assertEqual(self.capture(actor="beta", kind="Falsa", ref=capture_id).status_code, 422)
            self.assertEqual(outside.read_bytes(), png.read_bytes())
        self.assertEqual(self.client.get("/api/references?owner_id=../outside").status_code, 400)

    def test_restart_quarantines_incomplete_capture_and_rebuilds_csv(self):
        capture_id = self.capture().json["id_firma"]
        path = self.store / "owner-alpha" / "Genuine"
        orphan = path / "123.png"
        orphan.write_bytes(self.shape())
        pending = path / ".b02-crash.tmp"
        pending.write_bytes(b"unfinished")
        (self.store / "metadata.csv").write_text("stale\n", encoding="utf-8")
        restarted = self.make_app().test_client()
        self.assertEqual(self.refs(client=restarted), [capture_id])
        self.assertFalse(orphan.exists())
        self.assertFalse(pending.exists())
        quarantine = self.store / ".recovery"
        self.assertCountEqual([p.read_bytes() for p in quarantine.iterdir()], [self.shape(), b"unfinished"])
        self.assertEqual([row["id_firma"] for row in self.rows()], [capture_id])

    def test_live_reference_requires_boolean_consent(self):
        capture_id = self.capture().json["id_firma"]
        sidecar = self.store / "owner-alpha" / "Genuine" / f"{capture_id}.json"
        row = json.loads(sidecar.read_bytes())
        row["consent"] = 1
        sidecar.write_text(json.dumps(row), encoding="utf-8")

        def hashes():
            return {p: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in self.store.rglob("*") if p.is_file()}

        before = hashes()
        refs = self.refs()
        image = self.client.get(f"/api/references/{capture_id}")
        imitation = self.capture(actor="beta", kind="Falsa", ref=capture_id)
        self.assertEqual((refs, image.status_code, imitation.status_code, hashes()),
                         ([], 422, 422, before))

    def test_rebuild_rejects_truncated_png_with_matching_digest(self):
        capture_id = self.capture().json["id_firma"]
        png = self.store / "owner-alpha" / "Genuine" / f"{capture_id}.png"
        sidecar = png.with_suffix(".json")
        row = json.loads(sidecar.read_bytes())
        truncated = png.read_bytes()[:-12]
        png.write_bytes(truncated)
        row["sha256"] = hashlib.sha256(truncated).hexdigest()
        sidecar.write_text(json.dumps(row), encoding="utf-8")

        restarted = self.make_app().test_client()
        image = restarted.get(f"/api/references/{capture_id}")
        imitation = self.capture(actor="beta", kind="Falsa", ref=capture_id, client=restarted)
        self.assertEqual((self.refs(client=restarted), image.status_code,
                          imitation.status_code), ([], 422, 422))

    def test_rebuild_excludes_imitation_with_foreign_reference(self):
        original = self.capture().json["id_firma"]
        foreign = self.capture(owner="beta").json["id_firma"]
        forged = self.capture(actor="beta", kind="Falsa", ref=original).json["id_firma"]
        sidecar = self.store / "owner-alpha" / "Forged" / f"{forged}.json"
        row = json.loads(sidecar.read_bytes())
        row["id_referencia"] = foreign
        sidecar.write_text(json.dumps(row), encoding="utf-8")

        self.make_app()
        self.assertCountEqual([row["id_firma"] for row in self.rows()], [original, foreign])

    def test_single_process_writer_serializes_concurrent_captures(self):
        app = self.make_app()
        def save(_):
            return self.capture(client=app.test_client())

        with ThreadPoolExecutor(max_workers=3) as pool:
            responses = list(pool.map(save, range(3)))
        self.assertEqual([r.status_code for r in responses], [201, 201, 201])
        ids = [r.json["id_firma"] for r in responses]
        self.assertEqual(len(set(ids)), 3)
        self.assertCountEqual(self.refs(client=app.test_client()), ids)
        self.assertCountEqual([row["id_firma"] for row in self.rows()], ids)
