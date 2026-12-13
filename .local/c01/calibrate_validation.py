import hashlib
import json
import subprocess
import types
from pathlib import Path

import pandas as pd


def load_evaluation_module(repo_root: Path):
    source = subprocess.check_output(
        ["git", "show", "feat/C01-evaluation:src/evaluation.py"],
        cwd=repo_root,
        text=True,
        encoding="utf-8",
    )
    mod = types.ModuleType("feat_c01_evaluation")
    exec(compile(source, "feat/C01-evaluation:src/evaluation.py", "exec"), mod.__dict__)
    return mod


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    repo_root = Path(__file__).resolve().parents[2]
    c01_dir = repo_root / ".local" / "c01"
    handoff_dir = c01_dir / "handoff-I2-CEDAR"

    config_path = repo_root / "contracts" / "config.json"
    scores_path = handoff_dir / "scores_validation.csv"
    split_path = c01_dir / "split.csv"
    out_path = c01_dir / "validation_calibration.json"

    config = json.loads(config_path.read_text(encoding="utf-8"))
    eval_mod = load_evaluation_module(repo_root)

    scores_df = pd.read_csv(
        scores_path,
        dtype={
            "source": str,
            "id_firma": str,
            "id_estudiante": str,
            "split": str,
        },
    )
    scores_df["id_estudiante"] = scores_df["id_estudiante"].astype(str).str.strip()
    scores_df["id_firma"] = scores_df["id_firma"].astype(str).str.strip()
    scores_df["split"] = scores_df["split"].astype(str).str.strip()
    scores_df["etiqueta"] = scores_df["etiqueta"].astype(int)

    # Verify query counts and split column in scores_validation.csv
    n_queries = int(len(scores_df))
    n_genuine = int((scores_df["etiqueta"] == 1).sum())
    n_forged = int((scores_df["etiqueta"] == 0).sum())
    if n_queries != 430 or n_genuine != 190 or n_forged != 240:
        raise ValueError(
            f"Unexpected counts in scores_validation.csv: n={n_queries}, genuine={n_genuine}, forged={n_forged}"
        )
    if set(scores_df["split"].unique()) != {"validation"}:
        raise ValueError(f"Unexpected split values in scores_validation.csv: {sorted(scores_df['split'].unique())}")

    # Verify writer disjointness against split.csv without exposing test partition details
    split_df = pd.read_csv(split_path, usecols=["id_estudiante", "split"], dtype=str)
    split_df["id_estudiante"] = split_df["id_estudiante"].astype(str).str.strip()
    split_df["split"] = split_df["split"].astype(str).str.strip()

    train_writers = set(split_df.loc[split_df["split"] == "train", "id_estudiante"])
    val_writers = set(split_df.loc[split_df["split"] == "validation", "id_estudiante"])
    test_writers = set(split_df.loc[split_df["split"] == "test", "id_estudiante"])

    assert len(train_writers & val_writers) == 0, "Overlap between train and validation writers"
    assert len(train_writers & test_writers) == 0, "Overlap between train and test writers"
    assert len(val_writers & test_writers) == 0, "Overlap between validation and test writers"

    scores_writers = set(scores_df["id_estudiante"])
    assert scores_writers.issubset(val_writers), "scores_validation.csv contains writers outside validation"
    assert len(scores_writers & train_writers) == 0, "scores_validation.csv overlaps train writers"
    assert len(scores_writers & test_writers) == 0, "scores_validation.csv overlaps test writers"

    # Calibrate B0 and M1 using exact choose_threshold and evaluate_scores from feat/C01-evaluation
    baseline_threshold = eval_mod.choose_threshold(scores_df, "baseline_score", config)
    b0_metrics, _, _ = eval_mod.evaluate_scores(scores_df, "baseline_score", baseline_threshold)
    b0_metrics["ber"] = (b0_metrics["far"] + b0_metrics["frr"]) / 2.0

    threshold = eval_mod.choose_threshold(scores_df, "model_score", config)
    m1_metrics, _, _ = eval_mod.evaluate_scores(scores_df, "model_score", threshold)
    m1_metrics["ber"] = (m1_metrics["far"] + m1_metrics["frr"]) / 2.0

    result = {
        "source_evaluation": "feat/C01-evaluation:src/evaluation.py",
        "threshold_policy": config["threshold_policy"],
        "scores_validation_sha256": sha256_file(scores_path),
        "verification": {
            "n_queries": n_queries,
            "n_genuine": n_genuine,
            "n_forged": n_forged,
            "n_validation_writers_in_scores": len(scores_writers),
            "n_validation_writers_in_split": len(val_writers),
            "exact_validation_writer_match": scores_writers == val_writers,
            "disjoint_from_train": len(scores_writers & train_writers) == 0,
            "disjoint_from_test": len(scores_writers & test_writers) == 0,
        },
        "baseline_threshold": baseline_threshold,
        "threshold": threshold,
        "B0": b0_metrics,
        "M1": m1_metrics,
    }

    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
