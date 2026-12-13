"""Verificacion ciega de images.csv y generacion determinista de split.csv en .local/c01/."""
import argparse
import hashlib
import json
import subprocess
import types
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
C01_EVAL_REV = "fefb5e57fa99ae84144361fe12baf62542b2c2d8"


def sha256_bytes(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_c01_evaluation_module():
    src = subprocess.check_output(
        ["git", "show", f"{C01_EVAL_REV}:src/evaluation.py"],
        cwd=str(ROOT),
        text=True,
        encoding="utf-8",
    )
    mod = types.ModuleType("c01_evaluation")
    exec(compile(src, f"{C01_EVAL_REV}:src/evaluation.py", "exec"), mod.__dict__)
    return mod


def cross_check_cedar(cedar_path: Path, images_df: pd.DataFrame) -> dict:
    expected = {
        str(row.imagen).replace("\\", "/"): str(row.sha256).lower()
        for row in images_df.itertuples(index=False)
    }
    matched = 0
    mismatched = 0
    missing = 0

    if cedar_path.is_file() and cedar_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(cedar_path, "r") as zf:
            by_name = {info.filename.replace("\\", "/"): info for info in zf.infolist() if not info.is_dir()}
            # Support optional top-level prefix inside zip
            for rel, exp_sha in expected.items():
                info = by_name.get(rel)
                if info is None:
                    matches = [k for k in by_name if k.endswith("/" + rel)]
                    info = by_name[matches[0]] if len(matches) == 1 else None
                if info is None:
                    missing += 1
                    continue
                got = hashlib.sha256(zf.read(info)).hexdigest().lower()
                if got == exp_sha:
                    matched += 1
                else:
                    mismatched += 1
    elif cedar_path.is_dir():
        for rel, exp_sha in expected.items():
            target = cedar_path / rel
            if not target.is_file():
                missing += 1
                continue
            got = sha256_bytes(target).lower()
            if got == exp_sha:
                matched += 1
            else:
                mismatched += 1
    else:
        raise FileNotFoundError(f"Ruta CEDAR no valida: {cedar_path}")

    return {
        "cedar_checked": True,
        "expected_files": len(expected),
        "matched": matched,
        "mismatched": mismatched,
        "missing": missing,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--sha-file", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--cedar-root", type=Path, default=None)
    args = p.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    expected_sha = args.sha_file.read_text(encoding="utf-8").strip().split()[0].lower()
    actual_sha = sha256_bytes(args.manifest).lower()
    if actual_sha != expected_sha:
        raise SystemExit(f"SHA mismatch: expected {expected_sha}, got {actual_sha}")

    dtype_map = {
        "id_firma": str,
        "id_estudiante": str,
        "tipo_firma": str,
        "fecha_registro": str,
        "imagen": str,
        "descriptor_SIFT": str,
        "source": str,
        "id_imitador": str,
        "id_referencia": str,
        "sha256": str,
        "estado_calidad": str,
        "motivo_calidad": str,
    }
    images_df = pd.read_csv(args.manifest, dtype=dtype_map, keep_default_na=False)
    config = json.loads((ROOT / "contracts" / "config.json").read_text(encoding="utf-8"))

    eval_mod = load_c01_evaluation_module()
    split_df = eval_mod.make_split(images_df, config)

    split_path = args.out_dir / "split.csv"
    split_df.to_csv(split_path, index=False, lineterminator="\n")
    split_sha = sha256_bytes(split_path)
    (args.out_dir / "split.csv.sha256").write_text(f"{split_sha}  split.csv\n", encoding="utf-8", newline="\n")

    # Round-trip check with dtype=str
    reloaded = pd.read_csv(
        split_path,
        dtype={"source": str, "id_firma": str, "id_estudiante": str, "sha256": str},
        keep_default_na=False,
    )
    pd.testing.assert_frame_equal(split_df, reloaded)

    # Export train + validation only (excluding test) for I1 A03/A04
    tv_df = split_df.loc[split_df["split"].isin(["train", "validation"])].reset_index(drop=True)
    assert "test" not in set(tv_df["split"].unique())
    tv_path = args.out_dir / "split_train_validation.csv"
    tv_df.to_csv(tv_path, index=False, lineterminator="\n")
    tv_sha = sha256_bytes(tv_path)
    (args.out_dir / "split_train_validation.csv.sha256").write_text(
        f"{tv_sha}  split_train_validation.csv\n", encoding="utf-8", newline="\n"
    )

    counts_table = (
        split_df.groupby(["split", "role"]).size().unstack(fill_value=0).to_dict(orient="index")
    )
    writers_by_split = split_df.groupby("split")["id_estudiante"].nunique().to_dict()

    cedar_status = {"cedar_checked": False}
    if args.cedar_root is not None:
        cedar_status = cross_check_cedar(args.cedar_root, images_df)

    summary = {
        "training_manifest_sha256": actual_sha,
        "manifest_rows": int(len(images_df)),
        "manifest_valid_rows": int((images_df["estado_calidad"] == "ok").sum()),
        "manifest_writers": int(images_df["id_estudiante"].nunique()),
        "split_sha256": split_sha,
        "split_rows": int(len(split_df)),
        "split_train_validation_sha256": tv_sha,
        "split_train_validation_rows": int(len(tv_df)),
        "writers_by_split": {k: int(v) for k, v in writers_by_split.items()},
        "counts_by_split_role": {
            k: {rk: int(rv) for rk, rv in v.items()} for k, v in counts_table.items()
        },
        "cedar_cross_check": cedar_status,
    }
    (args.out_dir / "split_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8", newline="\n"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
