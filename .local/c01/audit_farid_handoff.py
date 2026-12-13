import hashlib
import json
import zipfile
from pathlib import Path

import pandas as pd


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_sha256_file(path: Path) -> str:
    content = path.read_text(encoding="utf-8").strip()
    return content.split()[0].lower()


def main():
    c01_dir = Path(__file__).resolve().parent
    scores_path = c01_dir / "scores_train.csv"
    scores_sha_path = c01_dir / "scores_train.csv.sha256"
    zip_path = c01_dir / "handoff-I3-paridad-train.zip"
    zip_sha_path = c01_dir / "handoff-I3-paridad-train.zip.sha256"
    split_path = c01_dir / "split.csv"
    extract_dir = c01_dir / "handoff-I3-paridad-train"

    # 1. Verify SHA-256 of scores_train.csv and handoff-I3-paridad-train.zip
    scores_sha_actual = sha256_file(scores_path)
    scores_sha_expected = parse_sha256_file(scores_sha_path)
    assert scores_sha_actual == scores_sha_expected, (
        f"scores_train.csv SHA-256 mismatch: {scores_sha_actual} != {scores_sha_expected}"
    )

    zip_sha_actual = sha256_file(zip_path)
    zip_sha_expected = parse_sha256_file(zip_sha_path)
    assert zip_sha_actual == zip_sha_expected, (
        f"handoff-I3-paridad-train.zip SHA-256 mismatch: {zip_sha_actual} != {zip_sha_expected}"
    )

    # 2. Verify scores_train.csv writers against split.csv (IDs as str)
    split_df = pd.read_csv(split_path, dtype=str)
    for col in ("source", "id_firma", "id_estudiante", "split", "role", "sha256"):
        split_df[col] = split_df[col].astype(str).str.strip()

    train_writers = set(split_df.loc[split_df["split"] == "train", "id_estudiante"])
    val_writers = set(split_df.loc[split_df["split"] == "validation", "id_estudiante"])
    test_writers = set(split_df.loc[split_df["split"] == "test", "id_estudiante"])

    assert len(train_writers) == 35
    assert len(train_writers & val_writers) == 0
    assert len(train_writers & test_writers) == 0
    assert len(val_writers & test_writers) == 0

    scores_train_df = pd.read_csv(
        scores_path,
        dtype={"source": str, "id_firma": str, "id_estudiante": str, "split": str},
    )
    scores_train_df["id_estudiante"] = scores_train_df["id_estudiante"].astype(str).str.strip()
    scores_train_df["split"] = scores_train_df["split"].astype(str).str.strip()

    assert set(scores_train_df["split"].unique()) == {"train"}, (
        f"Unexpected splits in scores_train.csv: {sorted(scores_train_df['split'].unique())}"
    )
    scores_train_writers = set(scores_train_df["id_estudiante"])
    assert scores_train_writers == train_writers, (
        f"Writers mismatch: len(scores)={len(scores_train_writers)}, len(train)={len(train_writers)}"
    )
    assert len(scores_train_writers & val_writers) == 0
    assert len(scores_train_writers & test_writers) == 0

    # 3. Extract handoff-I3-paridad-train.zip
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)

    # 4. Audit extracted 6 images (by byte SHA-256 against split.csv, without opening images)
    train_split_rows = split_df.loc[split_df["split"] == "train"].copy()
    val_sha_set = set(split_df.loc[split_df["split"] == "validation", "sha256"])
    test_sha_set = set(split_df.loc[split_df["split"] == "test", "sha256"])
    train_by_sha = train_split_rows.set_index("sha256").to_dict(orient="index")

    ref_files = [extract_dir / "images" / f"reference_{i}.png" for i in range(1, 6)]
    cand_file = extract_dir / "images" / "candidate.png"

    ref_shas = [sha256_file(p) for p in ref_files]
    cand_sha = sha256_file(cand_file)

    all_6_shas = ref_shas + [cand_sha]
    # (c) Strictly in train split, zero leakage from validation or test
    for idx, s in enumerate(all_6_shas):
        assert s not in val_sha_set, f"Image {idx} leaked from validation!"
        assert s not in test_sha_set, f"Image {idx} leaked from test!"
        assert s in train_by_sha, f"Image {idx} sha256={s} not found in train split!"

    # (a) All 5 genuine references belong to the same writer and have role == 'reference'
    ref_writers = {train_by_sha[s]["id_estudiante"] for s in ref_shas}
    ref_roles = {train_by_sha[s]["role"] for s in ref_shas}
    assert len(ref_writers) == 1, f"References span multiple writers: {ref_writers}"
    assert ref_roles == {"reference"}, f"Unexpected reference roles in split.csv: {ref_roles}"
    assert len(set(ref_shas)) == 5, "Duplicate SHA-256 among the 5 reference images"

    # (b) Candidate image is distinct from the 5 references
    assert cand_sha not in set(ref_shas), "Candidate image matches one of the 5 references!"
    cand_info = train_by_sha[cand_sha]
    ref_ids = [train_by_sha[s]["id_firma"] for s in ref_shas]
    assert cand_info["id_firma"] not in set(ref_ids), "Candidate id_firma matches a reference!"

    report = {
        "scores_train.csv": {
            "sha256": scores_sha_actual,
            "sha256_match": True,
            "n_rows": int(len(scores_train_df)),
            "n_writers": len(scores_train_writers),
            "exact_train_writers_match": True,
            "disjoint_from_validation": True,
            "disjoint_from_test": True,
        },
        "handoff-I3-paridad-train.zip": {
            "sha256": zip_sha_actual,
            "sha256_match": True,
            "extracted_to": str(extract_dir),
            "reference_writer": next(iter(ref_writers)),
            "reference_ids": ref_ids,
            "reference_roles": sorted(ref_roles),
            "candidate_writer": cand_info["id_estudiante"],
            "candidate_id_firma": cand_info["id_firma"],
            "candidate_role": cand_info["role"],
            "candidate_distinct_from_references": True,
            "all_6_strictly_in_train": True,
            "zero_validation_or_test_leakage": True,
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
