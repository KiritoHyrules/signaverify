import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import main


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "tests/fixtures/metrics_example.json"


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.run = self.work / "run"
        self.run.mkdir()
        config_bytes = (ROOT / "contracts/config.json").read_bytes()
        self.config = json.loads(config_bytes)
        self.config_sha256 = hashlib.sha256(config_bytes).hexdigest()
        self.operational_model = self.work / "active.json"

    def page(self, **options):
        app = main.create_app(self.config, self.work / "captures", self.operational_model,
                              self.run, config_sha256=self.config_sha256, **options)
        response = app.test_client().get("/dashboard")
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def write_json(self, name, payload):
        (self.run / name).write_text(json.dumps(payload), encoding="utf-8")

    def sha(self, name):
        return hashlib.sha256((self.run / name).read_bytes()).hexdigest()

    def synthetic_contract_bundle(self):
        # Only wire-format test data. Never leave this temporary directory or present as evidence.
        metrics = json.loads(EXAMPLE.read_bytes())
        ids = dict(schema_version="1.0", run_id="synthetic-contract-test",
                   dataset="CEDAR", partition="test", split_sha256="1" * 64)
        metrics.update(ids)
        metrics["models"]["baseline"]["roc_auc"] = .5
        metrics["models"]["logistic"]["roc_auc"] = .75
        metrics["models"]["logistic"]["threshold"] = .6
        manifest = ids | dict(source_commit="2" * 40, config_sha256=self.config_sha256)
        self.write_json("metrics.json", metrics)
        self.write_json("model.json", {key: manifest[key] for key in
                        ("schema_version", "split_sha256", "source_commit", "config_sha256")}
                        | dict(baseline_threshold=.5, threshold=.6, feature_names=[
                            f"{descriptor}_{field}"
                            for descriptor in ("sift", "orb", "brisk")
                            for field in ("coverage", "distance", "similarity", "available")
                        ], scaler_mean=[0] * 12, scaler_scale=[1] * 12, coef=[0] * 12,
                             intercept=0, training_manifest_sha256="5" * 64, frozen=True))
        operational = (self.run / "model.json").read_bytes()
        self.operational_model.write_bytes(operational)
        self.operational_model.with_suffix(".json.sha256").write_text(
            hashlib.sha256(operational).hexdigest(), encoding="ascii")
        for name, point in (("roc_baseline.csv", ".5,.5"), ("roc_model.csv", ".25,.75")):
            (self.run / name).write_text(f"fpr,tpr,threshold\n0,0,\n{point},.5\n1,1,0\n", encoding="utf-8")
        manifest["artifact_sha256"] = {name: self.sha(name) for name in
                                       ("metrics.json", "model.json", "roc_baseline.csv", "roc_model.csv")}
        self.write_json("run_manifest.json", manifest)
        return manifest

    def test_no_run_is_pending_and_shows_no_metrics(self):
        page = self.page()
        self.assertIn("Resultados pendientes", page)
        self.assertNotIn('id="metric-comparison"', page)

    def test_existing_fixture_exact_values_denominators_matrix_and_no_fabricated_roc(self):
        (self.run / "metrics.json").write_bytes(EXAMPLE.read_bytes())
        page = self.page()
        self.assertIn("Datos de prueba, no resultados científicos", page)
        self.assertIn("FIXTURE_NOT_REAL", page)
        self.assertIn('value="0.6666666666666666"', page)
        self.assertIn('value="0.7272727272727273"', page)
        for token in ("70,00", "66,67", "80,00", "72,73", "40,00", "20,00"):
            self.assertIn(token, page)
        for ratio in ("4 / 6", "4 / 5", "2 / 5", "1 / 5", "8 / 11", "7 / 10"):
            self.assertIn(ratio, page)
        self.assertIn("Matriz de confusión", page)
        self.assertIn("No definida", page)
        self.assertNotIn('id="roc-chart"', page)
        self.assertNotIn("Resultados científicos aprobados", page)

    def test_null_never_turns_into_zero(self):
        fixture = json.loads(EXAMPLE.read_bytes())
        fixture["models"]["logistic"]["precision"] = None
        self.write_json("metrics.json", fixture)
        page = self.page()
        self.assertIn("No definida", page)
        self.assertEqual(page.count('value="0.6666666666666666"'), 1)

    def test_complete_bundle_requires_exact_external_manifest_binding(self):
        self.synthetic_contract_bundle()
        for options in ({}, {"approved_results_manifest_sha256": "4" * 64}):
            with self.subTest(options=options):
                page = self.page(**options)
                self.assertNotIn('id="metric-comparison"', page)
                self.assertNotIn("Resultados científicos aprobados", page)
        page = self.page(approved_results_manifest_sha256=self.sha("run_manifest.json"))
        self.assertIn("Resultados científicos aprobados", page)
        self.assertIn('id="roc-chart"', page)
        self.assertEqual(page.count("<polyline"), 2)
        self.assertIn('value="0.6"', page)
        self.assertIn("synthetic-contract-test", page)
        self.assertIn("0.25", page)

    def test_approved_manifest_does_not_mix_with_a_different_operational_model(self):
        self.synthetic_contract_bundle()
        self.operational_model.write_bytes(self.operational_model.read_bytes() + b"\n")
        self.operational_model.with_suffix(".json.sha256").write_text(
            hashlib.sha256(self.operational_model.read_bytes()).hexdigest(), encoding="ascii")
        page = self.page(approved_results_manifest_sha256=self.sha("run_manifest.json"))
        self.assertIn("El modelo operativo no coincide", page)
        self.assertNotIn('id="metric-comparison"', page)

    def test_confirmed_run_accepts_unchanged_c04_model(self):
        manifest = self.synthetic_contract_bundle()
        model = json.loads((self.run / "model.json").read_bytes())
        del model["frozen"]
        self.write_json("model.json", model)
        raw = (self.run / "model.json").read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        self.operational_model.write_bytes(raw)
        self.operational_model.with_suffix(".json.sha256").write_text(digest, encoding="ascii")
        manifest["artifact_sha256"]["model.json"] = digest
        self.write_json("run_manifest.json", manifest)
        page = self.page(approved_results_manifest_sha256=self.sha("run_manifest.json"))
        self.assertIn('id="metric-comparison"', page)
        self.assertEqual(self.operational_model.read_bytes(), raw)

    def test_matching_hashes_cannot_approve_inconsistent_metrics_or_auc(self):
        for model_key, field, value in (("baseline", "accuracy", .1), ("logistic", "roc_auc", .1)):
            with self.subTest(field=field):
                manifest = self.synthetic_contract_bundle()
                metrics = json.loads((self.run / "metrics.json").read_bytes())
                metrics["models"][model_key][field] = value
                self.write_json("metrics.json", metrics)
                manifest["artifact_sha256"]["metrics.json"] = self.sha("metrics.json")
                self.write_json("run_manifest.json", manifest)
                page = self.page(approved_results_manifest_sha256=self.sha("run_manifest.json"))
                self.assertIn("Resultados inválidos", page)
                self.assertNotIn('id="metric-comparison"', page)

    def test_mixed_run_or_hash_mismatch_hides_all_values(self):
        manifest = self.synthetic_contract_bundle()
        (self.run / "roc_model.csv").write_bytes(b"fpr,tpr,threshold\n0,0,\n1,1,0\n")
        page = self.page(approved_results_manifest_sha256=self.sha("run_manifest.json"))
        self.assertIn("Resultados inválidos", page)
        self.assertNotIn('id="metric-comparison"', page)

        manifest["artifact_sha256"]["roc_model.csv"] = self.sha("roc_model.csv")
        manifest["run_id"] = "another-run"
        self.write_json("run_manifest.json", manifest)
        page = self.page(approved_results_manifest_sha256=self.sha("run_manifest.json"))
        self.assertIn("Resultados inválidos", page)
        self.assertNotIn("synthetic-contract-test", page)

    def test_invalid_values_and_partial_artifacts_never_fall_back_to_fixture(self):
        self.synthetic_contract_bundle()
        (self.run / "roc_model.csv").unlink()
        self.assertIn("Resultados pendientes", self.page())
        (self.run / "metrics.json").write_text('{"models":{"baseline":{"n":NaN}}}', encoding="utf-8")
        page = self.page()
        self.assertIn("Resultados inválidos", page)
        self.assertNotIn(str(self.work), page)
        self.assertNotIn("Datos de prueba, no resultados científicos", page)

    def test_bound_manifest_does_not_approve_invalid_model_or_roc(self):
        manifest = self.synthetic_contract_bundle()
        model = json.loads((self.run / "model.json").read_bytes())
        roc = (self.run / "roc_model.csv").read_bytes()
        for case in ("valid", "missing coefficients", "out-of-range ROC threshold"):
            with self.subTest(case=case):
                payload = model.copy()
                if case == "missing coefficients":
                    del payload["coef"]
                self.write_json("model.json", payload)
                (self.run / "roc_model.csv").write_bytes(
                    roc.replace(b",.5", b",1.5") if case == "out-of-range ROC threshold" else roc
                )
                for name in ("model.json", "roc_model.csv"):
                    manifest["artifact_sha256"][name] = self.sha(name)
                self.write_json("run_manifest.json", manifest)
                before = {p.name: self.sha(p.name) for p in self.run.iterdir()}
                page = self.page(approved_results_manifest_sha256=before["run_manifest.json"])
                self.assertEqual(before, {p.name: self.sha(p.name) for p in self.run.iterdir()})
                if case == "valid":
                    self.assertIn("Resultados científicos aprobados", page)
                    self.assertIn('id="roc-chart"', page)
                else:
                    self.assertIn("Resultados inválidos", page)
                    self.assertNotIn('id="metric-comparison"', page)
                    self.assertNotIn('id="roc-chart"', page)
