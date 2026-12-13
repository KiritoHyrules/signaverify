import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import cv2
import numpy as np
import pandas as pd

import main


ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "contracts/config.json").read_text(encoding="utf-8"))


def geometric_sample(offset=0):
    image = np.full((126, 216), 255, dtype=np.uint8)
    cv2.circle(image, (60 + offset, 58), 22, 0, 4)
    cv2.polylines(image, [np.array([(63, 86), (107, 22), (147 + offset, 86), (178, 42)])],
                  False, 0, 5)
    cv2.rectangle(image, (114, 59 + offset), (138, 95), 0, 3)
    return image


class VisionTests(unittest.TestCase):
    def test_preprocess_rgb_rgba_gray_and_file_agree(self):
        gray = geometric_sample()
        rgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
        rgba = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGBA)
        rgba[gray == 255] = (0, 0, 0, 0)
        config = {**CONFIG, "image_width": 100, "image_height": 55}
        mask, stages = main.preprocess_image(gray, config)
        with TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.png"
            self.assertTrue(cv2.imwrite(str(path), gray))
            for representation in (rgb, rgba, path):
                np.testing.assert_array_equal(mask, main.preprocess_image(representation, config)[0])
        self.assertEqual(mask.shape, (55, 100))
        self.assertEqual(mask.dtype, np.uint8)
        self.assertEqual(set(np.unique(mask)), {0, 255})
        x, y, w, h = cv2.boundingRect(mask)
        ch, cw = stages["cropped"].shape
        self.assertAlmostEqual(w / h, cw / ch, delta=0.1)
        self.assertEqual(x, (100 - w) // 2)
        self.assertEqual(y, (55 - h) // 2)

    def test_blank_and_descriptor_cap(self):
        white = np.full((160, 320), 255, dtype=np.uint8)
        with self.assertRaisesRegex(ValueError, "tinta"):
            main.preprocess_image(white, CONFIG)
        descriptors = main.extract_descriptors(np.zeros_like(white), CONFIG)
        self.assertEqual(descriptors, {"sift": None, "orb": None, "brisk": None})
        binary, _ = main.preprocess_image(geometric_sample(), CONFIG)
        limited = main.extract_descriptors(binary, {**CONFIG, "descriptor_cap": 3})
        for name, width, dtype in [("sift", 128, np.float32), ("orb", 32, np.uint8),
                                   ("brisk", 64, np.uint8)]:
            self.assertEqual(limited[name].shape, (3, width))
            self.assertEqual(limited[name].dtype, dtype)

    def test_match_uses_normalized_l2_hamming_and_mutual_coverage(self):
        first = {"sift": np.array([[3, 0], [0, 0]]),
                 "orb": np.array([[0], [255]], dtype=np.uint8)}
        other = {"sift": np.array([[0, 8]]), "orb": np.array([[1]], dtype=np.uint8)}
        scores = main.compare_pair(first, other, CONFIG)
        self.assertEqual(scores, main.compare_pair(other, first, CONFIG))
        self.assertAlmostEqual(scores["sift_distance"], 1.0, places=6)
        self.assertEqual(scores["orb_coverage"], 2 / 3)
        self.assertEqual(scores["orb_distance"], 1 / 8)
        self.assertAlmostEqual(scores["orb_similarity"], (2 / 3) * (7 / 8))
        self.assertEqual(scores["brisk_available"], 0.0)
        self.assertEqual(scores["brisk_distance"], 1.0)
        same = main.compare_pair(first, first, CONFIG)
        self.assertEqual(same["sift_similarity"], 1.0)
        self.assertEqual(same["orb_similarity"], 1.0)


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.names = [f"{d}_{c}" for d in CONFIG["descriptors"]
                      for c in CONFIG["feature_components"]]
        rows = []
        for index in range(12):
            row = dict.fromkeys(self.names, 1.0)
            for descriptor in CONFIG["descriptors"]:
                row[f"{descriptor}_similarity"] = index / 12
                row[f"{descriptor}_distance"] = 1 - index / 12
                if index == 0:
                    row[f"{descriptor}_available"] = 0.0
            row.update(etiqueta=int(index >= 6), split="train")
            rows.append(row)
        self.train = pd.DataFrame(rows)
        self.model = main.fit_model(self.train, CONFIG)

    def test_fit_scores_and_rejects_validation_rows(self):
        scores = main.score_queries(self.train, json.loads(json.dumps(self.model)), CONFIG)
        self.assertEqual(self.model["feature_names"], self.names)
        self.assertNotIn("threshold", self.model)
        self.assertEqual(scores.loc[0, ["baseline_score", "model_score"]].tolist(), [0.0, 0.0])
        self.assertAlmostEqual(scores.loc[8, "baseline_score"], 8 / 12)
        self.assertGreater(scores.loc[11, "model_score"], scores.loc[1, "model_score"])
        invalid = self.train.copy()
        invalid.loc[0, "split"] = "validation"
        with self.assertRaisesRegex(ValueError, "train"):
            main.fit_model(invalid, CONFIG)

    def test_verify_matches_batch_and_rejects_without_evidence(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "dataset"
            inputs = {}
            for label, directory, prefix, offsets in [
                (1, "full_org", "original", range(6)),
                (0, "full_forg", "forgeries", [8]),
            ]:
                for index, offset in enumerate(offsets, start=1):
                    relative = f"{directory}/{prefix}_1_{index}.png"
                    path = root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    image = geometric_sample(offset)
                    cv2.imwrite(str(path), image)
                    inputs[relative] = image
            config = {**CONFIG, "expected_writers": 1,
                      "expected_genuine_per_writer": 6, "expected_forged_per_writer": 1}
            inventory, audit = main.audit_dataset(root, config)
            self.assertTrue(audit["ok"])
            split = inventory[["source", "id_firma", "id_estudiante", "sha256"]].copy()
            split["id_firma"] = split["id_firma"].astype(str)
            split["split"] = "train"
            reference_rows = inventory["etiqueta"].eq(1) & ~inventory["imagen"].str.endswith("_6.png")
            split["role"] = np.where(reference_rows, "reference", "query")
            reference_paths = inventory.loc[reference_rows, "imagen"]
            forged = inventory.loc[inventory["etiqueta"].eq(0)].iloc[0]
            archive = Path(temp) / "fixture.zip"
            with ZipFile(archive, "w") as stream:
                for relative in inputs:
                    stream.write(root / relative, relative)

            batch, enriched, diagnostics = main.build_query_features(archive, inventory, split, config, "train")
            self.assertEqual(diagnostics["n_comparisons"], 10)
            self.assertEqual(diagnostics["n_references"], 5)
            self.assertEqual(len(enriched), 7)
            self.assertEqual(len(json.loads(enriched.iloc[0]["descriptor_SIFT"])), 128)
            self.assertEqual(batch["n_references"].tolist(), [5, 5])
            self.assertEqual(list(batch.columns[-12:]), self.names)
            self.assertTrue(np.isfinite(batch[self.names].to_numpy()).all())
            model = {**self.model, "threshold": 1.00001}
            live = main.verify_claim(inputs[forged["imagen"]], [inputs[p] for p in reference_paths], model, config)
            scored = main.score_queries(batch, model, config)
            row = scored.loc[scored["etiqueta"].eq(0)].iloc[0]
            self.assertEqual(set(live), {"baseline_score", "model_score", "threshold", "decision",
                                         "features", "quality_warning"})
            self.assertEqual(type(live["decision"]), int)
            self.assertEqual(live["decision"], 0)
            self.assertAlmostEqual(live["model_score"], row["model_score"])
            self.assertAlmostEqual(live["baseline_score"], row["baseline_score"])
            np.testing.assert_allclose(list(live["features"].values()), row[self.names].astype(float))

            with self.assertRaisesRegex(ValueError, "referencias"):
                main.verify_claim(inputs[forged["imagen"]], [], model, config)
            with self.assertRaisesRegex(ValueError, "umbral"):
                main.verify_claim(inputs[forged["imagen"]], [inputs[p] for p in reference_paths], self.model, config)
            with patch.object(main, "_i1_extract", return_value=dict.fromkeys(CONFIG["descriptors"])):
                missing = main.verify_claim(inputs[forged["imagen"]], [inputs[p] for p in reference_paths], model, config)
            self.assertEqual((missing["baseline_score"], missing["model_score"], missing["decision"]), (0.0, 0.0, 0))
            self.assertTrue(missing["quality_warning"])

            altered = split.copy()
            altered.loc[0, "split"] = "test"
            with self.assertRaisesRegex(ValueError, "cruzados"):
                main.build_query_features(archive, inventory, altered, config, "train")
            (root / forged["imagen"]).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "hash"):
                main.build_query_features(root, inventory, split, config, "train")
