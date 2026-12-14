import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main  # noqa: E402


def _make_synthetic_images_df(n_writers=10, gen_per_writer=8, forg_per_writer=6):
    rows = []
    fid = 1
    for w_idx in range(1, n_writers + 1):
        writer_id = f"FIXTURE:{w_idx:03d}"
        for g in range(gen_per_writer):
            rows.append(
                {
                    "id_firma": f"{fid:04d}",
                    "id_estudiante": writer_id,
                    "tipo_firma": "Genuina",
                    "fecha_registro": "",
                    "imagen": f"w{w_idx:03d}/g_{g}.png",
                    "ancho_imagen": 200,
                    "alto_imagen": 100,
                    "cantidad_pixeles": 20000,
                    "descriptor_SIFT": "",
                    "etiqueta": 1,
                    "source": "FIXTURE",
                    "id_imitador": "",
                    "id_referencia": "",
                    "sha256": f"sha_w{w_idx:03d}_g{g}",
                    "pixel_sha256": f"pix_w{w_idx:03d}_g{g}",
                    "estado_calidad": "ok",
                    "motivo_calidad": "",
                }
            )
            fid += 1
        for f in range(forg_per_writer):
            rows.append(
                {
                    "id_firma": f"{fid:04d}",
                    "id_estudiante": writer_id,
                    "tipo_firma": "Falsa",
                    "fecha_registro": "",
                    "imagen": f"w{w_idx:03d}/f_{f}.png",
                    "ancho_imagen": 200,
                    "alto_imagen": 100,
                    "cantidad_pixeles": 20000,
                    "descriptor_SIFT": "",
                    "etiqueta": 0,
                    "source": "FIXTURE",
                    "id_imitador": "",
                    "id_referencia": "",
                    "sha256": f"sha_w{w_idx:03d}_f{f}",
                    "pixel_sha256": f"pix_w{w_idx:03d}_f{f}",
                    "estado_calidad": "ok",
                    "motivo_calidad": "",
                }
            )
            fid += 1
    return pd.DataFrame(rows)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.base_config = json.loads(
            (ROOT / "contracts" / "config.json").read_text(encoding="utf-8")
        )

    def test_evaluate_known_confusion_matrix_matches_fixture(self):
        fixture = json.loads(
            (ROOT / "tests" / "fixtures" / "metrics_example.json").read_text(encoding="utf-8")
        )
        expected = fixture["models"]["baseline"]
        # 4 TP (>=0.5), 1 FN (<0.5), 2 FP (>=0.5), 3 TN (<0.5)
        scored = pd.DataFrame(
            {
                "etiqueta": [1, 1, 1, 1, 1, 0, 0, 0, 0, 0],
                "baseline_score": [0.9, 0.8, 0.7, 0.5, 0.2, 0.6, 0.55, 0.4, 0.3, 0.1],
            }
        )
        metrics, preds, roc = main.evaluate_scores(scored, "baseline_score", 0.5)
        for key in ("n", "tp", "tn", "fp", "fn", "threshold"):
            self.assertEqual(metrics[key], expected[key], key)
        for key in ("accuracy", "precision", "recall", "f1", "far", "frr"):
            self.assertAlmostEqual(metrics[key], expected[key], places=12, msg=key)
        self.assertEqual(list(preds["predicted_label"]), [1, 1, 1, 1, 0, 1, 1, 0, 0, 0])
        self.assertIsNotNone(metrics["roc_auc"])
        self.assertFalse(roc.empty)
        self.assertTrue(math.isnan(roc.iloc[0]["threshold"]))

    def test_evaluate_zero_divisors_return_none_and_continuous_roc(self):
        # Threshold above all scores -> TP=0, FP=0 -> precision=None, f1=0/(0+0+2)=0.0
        scored = pd.DataFrame(
            {
                "etiqueta": [1, 1, 0, 0],
                "model_score": [0.8, 0.6, 0.4, 0.2],
            }
        )
        thr = float(np.nextafter(0.8, np.inf))
        metrics, _, roc = main.evaluate_scores(scored, "model_score", thr)
        self.assertEqual((metrics["tp"], metrics["fp"], metrics["tn"], metrics["fn"]), (0, 0, 2, 2))
        self.assertIsNone(metrics["precision"])
        self.assertEqual(metrics["recall"], 0.0)
        self.assertEqual(metrics["far"], 0.0)
        self.assertEqual(metrics["frr"], 1.0)
        # Continuous ROC remains 1.0 despite threshold rejecting all predictions
        self.assertAlmostEqual(metrics["roc_auc"], 1.0)
        self.assertGreater(len(roc), 2)

        with tempfile.TemporaryDirectory() as tmp:
            roc_path = Path(tmp) / "roc.csv"
            roc.to_csv(roc_path, index=False)
            lines = roc_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "fpr,tpr,threshold")
            self.assertTrue(lines[1].endswith(","))

        # Single-class sample -> far=None, roc_auc=None, roc empty
        only_pos = pd.DataFrame({"etiqueta": [1, 1], "model_score": [0.7, 0.3]})
        m_pos, _, roc_pos = main.evaluate_scores(only_pos, "model_score", 0.5)
        self.assertIsNone(m_pos["far"])
        self.assertIsNone(m_pos["roc_auc"])
        self.assertTrue(roc_pos.empty)

    def test_choose_threshold_ber_tie_breaks_and_rejects_zero(self):
        # Scores: pos=[0.9, 0.4], neg=[0.6, 0.2]
        # At 0.9: TP=1, FN=1, FP=0, TN=2 -> FAR=0.0, FRR=0.5, BER=0.25
        # At 0.4: TP=2, FN=0, FP=1, TN=1 -> FAR=0.5, FRR=0.0, BER=0.25
        # Tie on BER (0.25 == 0.25): min FAR picks 0.9
        df_tie_far = pd.DataFrame(
            {
                "split": ["validation", "validation", "validation", "validation"],
                "etiqueta": [1, 1, 0, 0],
                "model_score": [0.9, 0.4, 0.6, 0.2],
            }
        )
        t1 = main.choose_threshold(df_tie_far, "model_score", self.base_config)
        self.assertAlmostEqual(t1, 0.9)

        # Unique scores [0.7, 0.8] for positives and [0.2, 0.3] for negatives:
        # 0.7 achieves BER=0.0, FAR=0.0 (strictly better than 0.8 which has FRR=0.5)
        df_sep = pd.DataFrame(
            {
                "split": ["validation", "validation", "validation", "validation"],
                "etiqueta": [1, 1, 0, 0],
                "model_score": [0.8, 0.7, 0.3, 0.2],
            }
        )
        t2 = main.choose_threshold(df_sep, "model_score", self.base_config)
        self.assertAlmostEqual(t2, 0.7)

        # All scores 0.0 -> returns 1.0 (> 0) so score==0 is rejected
        df_zero = pd.DataFrame(
            {
                "split": ["validation", "validation"],
                "etiqueta": [1, 0],
                "model_score": [0.0, 0.0],
            }
        )
        t3 = main.choose_threshold(df_zero, "model_score", self.base_config)
        self.assertEqual(t3, 1.0)

        # When negatives outscore positives and max_score=1.0, above_max > 1.0 wins
        df_inverted = pd.DataFrame(
            {
                "split": ["validation", "validation"],
                "etiqueta": [1, 0],
                "model_score": [0.5, 1.0],
            }
        )
        t4 = main.choose_threshold(df_inverted, "model_score", self.base_config)
        self.assertGreater(t4, 1.0)
        self.assertTrue(math.isfinite(t4))

    def test_make_split_disjoint_deterministic_and_csv_roundtrip(self):
        cfg = dict(self.base_config)
        cfg["split_writers"] = {"train": 6, "validation": 2, "test": 2}
        cfg["references_per_writer"] = 5

        images_df = _make_synthetic_images_df(n_writers=10, gen_per_writer=8, forg_per_writer=6)
        split_a = main.make_split(images_df, cfg)
        split_b = main.make_split(images_df.sample(frac=1.0, random_state=7), cfg)
        pd.testing.assert_frame_equal(split_a, split_b)

        self.assertEqual(
            list(split_a.columns),
            ["source", "id_firma", "id_estudiante", "split", "role", "sha256"],
        )
        sets = {
            p: set(split_a.loc[split_a["split"] == p, "id_estudiante"])
            for p in ("train", "validation", "test")
        }
        self.assertEqual({k: len(v) for k, v in sets.items()}, {"train": 6, "validation": 2, "test": 2})
        self.assertFalse(sets["train"] & sets["validation"])
        self.assertFalse(sets["train"] & sets["test"])
        self.assertFalse(sets["validation"] & sets["test"])

        refs = split_a.loc[split_a["role"] == "reference"]
        self.assertEqual(len(refs), 10 * 5)
        self.assertTrue((refs.groupby("id_estudiante").size() == 5).all())

        # CSV round-trip preserves leading zeros when read with dtype=str
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "split.csv"
            split_a.to_csv(csv_path, index=False)
            loaded = pd.read_csv(
                csv_path,
                dtype={"source": str, "id_firma": str, "id_estudiante": str, "sha256": str},
            )
            pd.testing.assert_frame_equal(split_a, loaded)

    def test_make_split_rejects_leakage_and_invalid_inputs(self):
        cfg = dict(self.base_config)
        cfg["split_writers"] = {"train": 6, "validation": 2, "test": 2}
        cfg["references_per_writer"] = 5

        # Cross-writer sha256 leakage must fail
        df_leak = _make_synthetic_images_df(n_writers=10, gen_per_writer=8, forg_per_writer=6)
        df_leak.loc[df_leak["id_estudiante"] == "FIXTURE:002", "sha256"] = df_leak.loc[
            df_leak["id_estudiante"] == "FIXTURE:001", "sha256"
        ].iloc[0]
        with self.assertRaises(ValueError):
            main.make_split(df_leak, cfg)

        # Cross-writer pixel_sha256 leakage must fail
        df_pix_leak = _make_synthetic_images_df(n_writers=10, gen_per_writer=8, forg_per_writer=6)
        df_pix_leak.loc[df_pix_leak["id_estudiante"] == "FIXTURE:002", "pixel_sha256"] = (
            df_pix_leak.loc[df_pix_leak["id_estudiante"] == "FIXTURE:001", "pixel_sha256"].iloc[0]
        )
        with self.assertRaises(ValueError):
            main.make_split(df_pix_leak, cfg)

        # Insufficient genuine signatures after excluding invalid quality must fail
        df_short = _make_synthetic_images_df(n_writers=10, gen_per_writer=6, forg_per_writer=2)
        mask_w1_gen = (df_short["id_estudiante"] == "FIXTURE:001") & (df_short["etiqueta"] == 1)
        df_short.loc[df_short[mask_w1_gen].index[0], "estado_calidad"] = "invalid"
        with self.assertRaises(ValueError):
            main.make_split(df_short, cfg)

    def test_choose_threshold_rejects_non_validation_splits(self):
        df_missing_split = pd.DataFrame(
            {
                "etiqueta": [1, 0],
                "model_score": [0.8, 0.2],
            }
        )
        with self.assertRaises(ValueError):
            main.choose_threshold(df_missing_split, "model_score", self.base_config)

        for bad_split in ("train", "test", "holdout"):
            df_bad = pd.DataFrame(
                {
                    "split": [bad_split, bad_split],
                    "etiqueta": [1, 0],
                    "model_score": [0.8, 0.2],
                }
            )
            with self.assertRaises(ValueError):
                main.choose_threshold(df_bad, "model_score", self.base_config)

        df_mixed = pd.DataFrame(
            {
                "split": ["validation", "test", "validation", "validation"],
                "etiqueta": [1, 0, 1, 0],
                "model_score": [0.8, 0.2, 0.7, 0.3],
            }
        )
        with self.assertRaises(ValueError):
            main.choose_threshold(df_mixed, "model_score", self.base_config)

        df_val = pd.DataFrame(
            {
                "split": ["validation", "validation", "validation", "validation"],
                "etiqueta": [1, 1, 0, 0],
                "model_score": [0.8, 0.7, 0.3, 0.2],
            }
        )
        self.assertEqual(main.choose_threshold(df_val, "model_score", self.base_config), 0.7)

    def test_choose_threshold_round_trip_precision_parity(self):
        expected_b0 = 0.22786077876318822
        expected_m1 = 0.3339021862762233
        csv_text = (
            "split,etiqueta,baseline_score,model_score\n"
            f"validation,1,{repr(expected_b0)},{repr(expected_m1)}\n"
            "validation,1,0.45,0.65\n"
            "validation,0,0.15,0.20\n"
            "validation,0,0.10,0.10\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "scores_val_synth.csv"
            csv_path.write_text(csv_text, encoding="utf-8")
            loaded = pd.read_csv(csv_path, float_precision="round_trip")

        b0_thr = main.choose_threshold(loaded, "baseline_score", self.base_config)
        m1_thr = main.choose_threshold(loaded, "model_score", self.base_config)
        self.assertEqual(b0_thr, expected_b0)
        self.assertEqual(m1_thr, expected_m1)

    def test_verify_freeze_bundle_rejects_unapproved_and_altered_hashes(self):
        import hashlib
        import json

        def sha_file(path):
            return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_p = root / "config.json"
            split_p = root / "split.csv"
            main_p = root / "main.py"
            eng_p = root / "engine.py"
            eval_p = root / "evaluation.py"
            manifest_p = root / "images.csv"
            model_p = root / "model.json"
            freeze_p = root / "freeze.json"

            cfg_p.write_text('{"seed": 42}\n', encoding="utf-8")
            split_p.write_text("source,id_firma,id_estudiante,sha256,split,role\n", encoding="utf-8")
            main_p.write_text("# main snapshot\n", encoding="utf-8")
            eng_p.write_text("# engine snapshot\n", encoding="utf-8")
            eval_p.write_text("# evaluation snapshot\n", encoding="utf-8")
            manifest_p.write_text("id_firma,imagen\n", encoding="utf-8")

            model_obj = {
                "schema_version": "1.0",
                "config_sha256": sha_file(cfg_p),
                "split_sha256": sha_file(split_p),
                "training_manifest_sha256": sha_file(manifest_p),
                "source_commit": "abc1234",
            }
            model_p.write_text(json.dumps(model_obj), encoding="utf-8")

            base_freeze = {
                "schema_version": "1.0",
                "approved": True,
                "config_sha256": sha_file(cfg_p),
                "split_sha256": sha_file(split_p),
                "model_sha256": sha_file(model_p),
                "main_sha256": sha_file(main_p),
                "engine_sha256": sha_file(eng_p),
                "evaluation_sha256": sha_file(eval_p),
                "training_manifest_sha256": sha_file(manifest_p),
                "source_commit": "abc1234",
                "reviewer": "I1",
                "approved_at_utc": "2026-12-13T20:00:00Z",
            }
            freeze_p.write_text(json.dumps(base_freeze), encoding="utf-8")

            # Valid bundle must pass (including CRLF vs LF canonical equivalence)
            out = main.verify_freeze_bundle(
                freeze_p, cfg_p, split_p, model_p, main_p, eng_p, eval_p, manifest_p
            )
            self.assertTrue(out["approved"])

            cfg_orig = cfg_p.read_bytes()
            cfg_p.write_bytes(cfg_orig.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            out_crlf = main.verify_freeze_bundle(
                freeze_p, cfg_p, split_p, model_p, main_p, eng_p, eval_p, manifest_p
            )
            self.assertTrue(out_crlf["approved"])
            cfg_p.write_bytes(cfg_orig)

            # Missing/None path for any of the 7 required artifacts must fail
            base_args = [freeze_p, cfg_p, split_p, model_p, main_p, eng_p, eval_p, manifest_p]
            for idx in range(1, len(base_args)):
                args_none = list(base_args)
                args_none[idx] = None
                with self.assertRaises(ValueError):
                    main.verify_freeze_bundle(*args_none)
                args_missing = list(base_args)
                args_missing[idx] = root / f"missing_{idx}"
                with self.assertRaises(FileNotFoundError):
                    main.verify_freeze_bundle(*args_missing)

            # Unapproved freeze must fail
            unapproved = dict(base_freeze, approved=False)
            freeze_p.write_text(json.dumps(unapproved), encoding="utf-8")
            with self.assertRaises(ValueError):
                main.verify_freeze_bundle(
                    freeze_p, cfg_p, split_p, model_p, main_p, eng_p, eval_p, manifest_p
                )

            # Restoring valid freeze, then altering each target file must fail
            freeze_p.write_text(json.dumps(base_freeze), encoding="utf-8")
            for target_path in (cfg_p, split_p, model_p, main_p, eng_p, eval_p, manifest_p):
                orig = target_path.read_bytes()
                target_path.write_bytes(orig + b"\n# tampered\n")
                with self.assertRaises(ValueError):
                    main.verify_freeze_bundle(
                        freeze_p, cfg_p, split_p, model_p, main_p, eng_p, eval_p, manifest_p
                    )
                target_path.write_bytes(orig)


if __name__ == "__main__":
    unittest.main()
