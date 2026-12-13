import hashlib
import json
import math
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    c01_dir = Path(__file__).resolve().parent
    model_dev_path = c01_dir / "handoff-I2-CEDAR" / "model_development.json"
    calib_path = c01_dir / "validation_calibration.json"
    out_path = c01_dir / "model_calibrated_dev.json"
    out_sha_path = c01_dir / "model_calibrated_dev.json.sha256"

    model_dev = json.loads(model_dev_path.read_text(encoding="utf-8"))
    calib = json.loads(calib_path.read_text(encoding="utf-8"))

    baseline_threshold = float(calib["baseline_threshold"])
    threshold = float(calib["threshold"])
    if not (math.isfinite(baseline_threshold) and baseline_threshold > 0.0):
        raise ValueError(f"baseline_threshold inválido: {baseline_threshold}")
    if not (math.isfinite(threshold) and threshold > 0.0):
        raise ValueError(f"threshold inválido: {threshold}")

    model_dev_sha = sha256_file(model_dev_path)
    calib_sha = sha256_file(calib_path)

    # Construir paquete conforme a C04 (model.json) + rótulo pre-freeze para I3 (B04)
    calibrated = {
        "schema_version": model_dev["schema_version"],
        "stage": "development_calibrated_validation_pre_freeze",
        "label": "Modelo de desarrollo calibrado en validation (pre-freeze) para entrega privada a I3 (B04)",
        "frozen": False,
        "target_recipient": "I3 (B04)",
        "config_sha256": model_dev["config_sha256"],
        "feature_names": model_dev["feature_names"],
        "scaler_mean": model_dev["scaler_mean"],
        "scaler_scale": model_dev["scaler_scale"],
        "coef": model_dev["coef"],
        "intercept": model_dev["intercept"],
        "threshold": threshold,
        "baseline_threshold": baseline_threshold,
        "threshold_policy": calib["threshold_policy"],
        "training_manifest_sha256": model_dev["training_manifest_sha256"],
        "split_sha256": model_dev["split_sha256"],
        "source_commit": model_dev["source_commit"],
        "model_development_sha256": model_dev_sha,
        "validation_calibration_sha256": calib_sha,
    }

    # Validaciones de contrato básicas (C04)
    assert len(calibrated["feature_names"]) == 12
    assert len(calibrated["scaler_mean"]) == 12
    assert len(calibrated["scaler_scale"]) == 12
    assert len(calibrated["coef"]) == 12
    assert all(math.isfinite(x) for x in calibrated["scaler_mean"])
    assert all(math.isfinite(x) and x > 0.0 for x in calibrated["scaler_scale"])
    assert all(math.isfinite(x) for x in calibrated["coef"])
    assert math.isfinite(calibrated["intercept"])

    out_path.write_text(json.dumps(calibrated, indent=2) + "\n", encoding="utf-8")
    out_sha = sha256_file(out_path)
    out_sha_path.write_text(f"{out_sha}  {out_path.name}\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "model_development.json": model_dev_sha,
                "validation_calibration.json": calib_sha,
                "model_calibrated_dev.json": out_sha,
                "model_calibrated_dev.json.sha256": sha256_file(out_sha_path),
                "baseline_threshold": baseline_threshold,
                "threshold": threshold,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
