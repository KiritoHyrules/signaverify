# I2 — implementar según EXPERIMENTO.md; sin ejecución de holdout en seed.
import hashlib
import json
import math
import random
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import auc, roc_curve


def _i2_norm_str(series, col_name):
    if series.isna().any():
        raise ValueError(f"Columna '{col_name}' contiene valores nulos")
    values = series.astype(str).str.strip()
    if (values == "").any() or (values.str.lower() == "nan").any():
        raise ValueError(f"Columna '{col_name}' contiene cadenas vacías")
    return values


def _i2_reference_rank(seed, writer_id, id_firma):
    payload = f"{seed}|{writer_id}|{id_firma}".encode("utf-8")
    return (hashlib.sha256(payload).hexdigest(), id_firma)


def make_split(images_df, config):
    """Divide titulares en train/validation/test y selecciona referencias genuinas deterministas."""
    required = {
        "source",
        "id_firma",
        "id_estudiante",
        "tipo_firma",
        "etiqueta",
        "sha256",
        "estado_calidad",
    }
    missing = required - set(images_df.columns)
    if missing:
        raise ValueError(f"Faltan columnas requeridas en images_df: {sorted(missing)}")

    df = images_df.copy()
    quality = _i2_norm_str(df["estado_calidad"], "estado_calidad")
    invalid_states = set(quality.unique()) - {"ok", "invalid"}
    if invalid_states:
        raise ValueError(f"estado_calidad no reconocido: {sorted(invalid_states)}")

    valid_df = df.loc[quality == "ok"].copy()
    if valid_df.empty:
        raise ValueError("No hay imágenes válidas (estado_calidad == 'ok') para dividir")

    for col in ("source", "id_firma", "id_estudiante", "sha256", "tipo_firma"):
        valid_df[col] = _i2_norm_str(valid_df[col], col)

    if valid_df.duplicated(["source", "id_firma"]).any():
        raise ValueError("Existen claves duplicadas (source, id_firma) en imágenes válidas")

    try:
        valid_df["etiqueta"] = valid_df["etiqueta"].astype(int)
    except (TypeError, ValueError) as exc:
        raise ValueError("La columna 'etiqueta' debe ser entera (0/1)") from exc

    if not set(valid_df["etiqueta"].unique()).issubset({0, 1}):
        raise ValueError("La columna 'etiqueta' solo admite valores 0 y 1")

    expected_type = valid_df["etiqueta"].map({1: "Genuina", 0: "Falsa"})
    if (valid_df["tipo_firma"] != expected_type).any():
        raise ValueError("Inconsistencia entre tipo_firma y etiqueta")

    if valid_df.groupby("sha256")["id_estudiante"].nunique().max() > 1:
        raise ValueError("Un mismo sha256 aparece asociado a múltiples titulares")
    if valid_df.groupby("sha256")["etiqueta"].nunique().max() > 1:
        raise ValueError("Un mismo sha256 aparece con etiquetas contradictorias")

    has_pixel_hash = "pixel_sha256" in valid_df.columns
    if has_pixel_hash:
        valid_df["pixel_sha256"] = _i2_norm_str(valid_df["pixel_sha256"], "pixel_sha256")
        if valid_df.groupby("pixel_sha256")["id_estudiante"].nunique().max() > 1:
            raise ValueError("Un mismo pixel_sha256 aparece asociado a múltiples titulares")

    split_cfg = config.get("split_writers")
    if not isinstance(split_cfg, dict):
        raise ValueError("config['split_writers'] es obligatorio")
    n_train = int(split_cfg["train"])
    n_val = int(split_cfg["validation"])
    n_test = int(split_cfg["test"])
    if min(n_train, n_val, n_test) <= 0:
        raise ValueError("Los conteos de titulares por split deben ser positivos")

    writers = sorted(valid_df["id_estudiante"].unique().tolist())
    expected_total = n_train + n_val + n_test
    if len(writers) != expected_total:
        raise ValueError(
            f"Cantidad de titulares válidos ({len(writers)}) != suma split_writers ({expected_total})"
        )

    seed = int(config["seed"])
    refs_per_writer = int(config["references_per_writer"])
    if refs_per_writer <= 0:
        raise ValueError("references_per_writer debe ser positivo")

    shuffled = list(writers)
    random.Random(seed).shuffle(shuffled)

    writer_to_split = {}
    for w in shuffled[:n_train]:
        writer_to_split[w] = "train"
    for w in shuffled[n_train : n_train + n_val]:
        writer_to_split[w] = "validation"
    for w in shuffled[n_train + n_val :]:
        writer_to_split[w] = "test"

    records = []
    for writer_id, group in valid_df.groupby("id_estudiante", sort=True):
        split_name = writer_to_split[writer_id]
        gen_rows = group.loc[group["etiqueta"] == 1].copy()
        forg_rows = group.loc[group["etiqueta"] == 0].copy()
        if len(gen_rows) < refs_per_writer + 1:
            raise ValueError(
                f"Titular {writer_id} tiene {len(gen_rows)} genuinas; se requieren >= {refs_per_writer + 1}"
            )
        if len(forg_rows) < 1:
            raise ValueError(f"Titular {writer_id} no tiene consultas falsas válidas")

        gen_rows["_rank"] = gen_rows["id_firma"].map(
            lambda fid: _i2_reference_rank(seed, writer_id, fid)
        )
        gen_sorted = gen_rows.sort_values("_rank", kind="mergesort")
        ref_ids = set(gen_sorted.iloc[:refs_per_writer]["id_firma"].tolist())

        for row in group.itertuples(index=False):
            is_ref = (row.etiqueta == 1) and (row.id_firma in ref_ids)
            records.append(
                {
                    "source": row.source,
                    "id_firma": row.id_firma,
                    "id_estudiante": row.id_estudiante,
                    "split": split_name,
                    "role": "reference" if is_ref else "query",
                    "sha256": row.sha256,
                }
            )

    split_df = pd.DataFrame(
        records, columns=["source", "id_firma", "id_estudiante", "split", "role", "sha256"]
    )
    split_df = split_df.sort_values(["split", "id_estudiante", "role", "source", "id_firma"]).reset_index(
        drop=True
    )

    # Assertions obligatorias de disjunción y custodia
    writer_sets = {
        p: set(split_df.loc[split_df["split"] == p, "id_estudiante"])
        for p in ("train", "validation", "test")
    }
    assert not (writer_sets["train"] & writer_sets["validation"]), "Fuga de titulares train/validation"
    assert not (writer_sets["train"] & writer_sets["test"]), "Fuga de titulares train/test"
    assert not (writer_sets["validation"] & writer_sets["test"]), "Fuga de titulares validation/test"
    assert split_df.groupby("sha256")["split"].nunique().max() == 1, "Fuga de sha256 entre splits"
    assert not split_df.duplicated(["source", "id_firma"]).any(), "Duplicado en split_df"
    assert len(split_df) == len(valid_df), "Conteo de imágenes en split no coincide con válidas"

    merged_check = split_df.merge(
        valid_df[["source", "id_firma", "etiqueta"] + (["pixel_sha256"] if has_pixel_hash else [])],
        on=["source", "id_firma"],
        how="left",
        validate="one_to_one",
    )
    assert (merged_check.loc[merged_check["role"] == "reference", "etiqueta"] == 1).all(), (
        "Se asignó una firma falsa como referencia"
    )
    if has_pixel_hash:
        assert merged_check.groupby("pixel_sha256")["split"].nunique().max() == 1, (
            "Fuga de pixel_sha256 entre splits"
        )

    return split_df


def choose_threshold(scored_df, score_col, config):
    """Calibra el umbral > 0 minimizando BER=(FAR+FRR)/2, luego FAR, luego mayor threshold."""
    if scored_df.empty:
        raise ValueError("scored_df está vacío; no se puede calibrar umbral")
    if (
        score_col not in scored_df.columns
        or "etiqueta" not in scored_df.columns
        or "split" not in scored_df.columns
    ):
        raise ValueError(
            f"Se requieren columnas '{score_col}', 'etiqueta' y 'split' en scored_df"
        )
    splits = set(_i2_norm_str(scored_df["split"], "split").unique())
    if splits != {"validation"}:
        raise ValueError(
            f"choose_threshold solo admite partición 'validation'; recibido: {sorted(splits)}"
        )

    policy = config.get(
        "threshold_policy", "min_validation_balanced_error_then_min_far_then_max_threshold"
    )
    if policy != "min_validation_balanced_error_then_min_far_then_max_threshold":
        raise ValueError(f"Política de umbral no soportada: {policy}")

    pos_label = int(config.get("positive_label", 1))
    scores = scored_df[score_col].to_numpy(dtype=np.float64)
    if not np.isfinite(scores).all():
        raise ValueError(f"Columna '{score_col}' contiene valores NaN o infinitos")

    labels = scored_df["etiqueta"].to_numpy(dtype=int)
    if not set(np.unique(labels)).issubset({0, 1}):
        raise ValueError("La columna 'etiqueta' debe contener solo 0 y 1")

    is_pos = labels == pos_label
    is_neg = ~is_pos
    n_pos = int(np.sum(is_pos))
    n_neg = int(np.sum(is_neg))
    if n_pos == 0 or n_neg == 0:
        raise ValueError("Se requieren consultas positivas y negativas para calibrar umbral")

    max_score = float(np.max(scores))
    above_max = float(np.nextafter(max_score, np.inf)) if max_score > 0.0 else 1.0
    pos_unique = [float(s) for s in np.unique(scores) if s > 0.0]
    candidates = sorted(set(pos_unique + [above_max]))

    best_key = None
    best_threshold = None
    for cand in candidates:
        if cand <= 0.0 or not math.isfinite(cand):
            continue
        pred = scores >= cand
        fp = int(np.sum(pred & is_neg))
        fn = int(np.sum((~pred) & is_pos))
        # Comparación exacta sobre numeradores: min (FAR+FRR)/2 -> min FAR -> max threshold
        key = (fp * n_pos + fn * n_neg, fp, -cand)
        if best_key is None or key < best_key:
            best_key = key
            best_threshold = cand

    if best_threshold is None or best_threshold <= 0.0 or not math.isfinite(best_threshold):
        raise ValueError("No se encontró un umbral finito > 0")
    return float(best_threshold)


def evaluate_scores(scored_df, score_col, threshold):
    """Calcula métricas EF, predicciones discretas y curva ROC continua."""
    if scored_df.empty:
        raise ValueError("scored_df está vacío; no se puede evaluar")
    if score_col not in scored_df.columns or "etiqueta" not in scored_df.columns:
        raise ValueError(f"Se requieren columnas '{score_col}' y 'etiqueta' en scored_df")

    thr = float(threshold)
    if not math.isfinite(thr):
        raise ValueError("El umbral debe ser finito")

    scores = scored_df[score_col].to_numpy(dtype=float)
    if not np.isfinite(scores).all():
        raise ValueError(f"Columna '{score_col}' contiene valores NaN o infinitos")

    y_true = scored_df["etiqueta"].to_numpy(dtype=int)
    if not set(np.unique(y_true)).issubset({0, 1}):
        raise ValueError("La columna 'etiqueta' debe contener solo 0 y 1")

    pred = (scores >= thr).astype(int)
    predictions_df = scored_df.copy()
    predictions_df["score"] = scores
    predictions_df["threshold"] = thr
    predictions_df["predicted_label"] = pred

    is_pos = y_true == 1
    is_neg = y_true == 0
    is_pred_pos = pred == 1
    is_pred_neg = pred == 0

    tp = int(np.sum(is_pred_pos & is_pos))
    tn = int(np.sum(is_pred_neg & is_neg))
    fp = int(np.sum(is_pred_pos & is_neg))
    fn = int(np.sum(is_pred_neg & is_pos))
    n = int(len(y_true))

    accuracy = float((tp + tn) / n) if n > 0 else None
    precision = float(tp / (tp + fp)) if (tp + fp) > 0 else None
    recall = float(tp / (tp + fn)) if (tp + fn) > 0 else None
    f1 = float((2 * tp) / (2 * tp + fp + fn)) if (2 * tp + fp + fn) > 0 else None
    far = float(fp / (fp + tn)) if (fp + tn) > 0 else None
    frr = float(fn / (fn + tp)) if (fn + tp) > 0 else None

    if int(np.sum(is_pos)) > 0 and int(np.sum(is_neg)) > 0:
        fpr_arr, tpr_arr, thr_arr = roc_curve(y_true, scores, pos_label=1)
        roc_auc = float(auc(fpr_arr, tpr_arr))
        clean_thr = np.where(np.isfinite(thr_arr), thr_arr, np.nan)
        roc_df = pd.DataFrame(
            {
                "fpr": fpr_arr.astype(float),
                "tpr": tpr_arr.astype(float),
                "threshold": clean_thr.astype(float),
            }
        )
    else:
        roc_auc = None
        roc_df = pd.DataFrame(columns=["fpr", "tpr", "threshold"])

    metrics_dict = {
        "n": n,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "far": far,
        "frr": frr,
        "roc_auc": roc_auc,
        "threshold": thr,
    }
    return metrics_dict, predictions_df, roc_df


def _i2_sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_freeze_bundle(
    freeze_path,
    config_path,
    split_path,
    model_path,
    main_path,
    engine_path=None,
    evaluation_path=None,
    training_manifest_path=None,
):
    """Valida freeze.json (esquema, approved=True y SHA-256 exactos) antes de ejecutar test."""
    freeze_file = Path(freeze_path)
    if not freeze_file.is_file():
        raise FileNotFoundError(f"Falta freeze.json: {freeze_file}")
    freeze = json.loads(freeze_file.read_text(encoding="utf-8"))
    if not isinstance(freeze, dict):
        raise ValueError("freeze.json debe ser un objeto JSON")

    sha_keys = (
        "config_sha256",
        "split_sha256",
        "model_sha256",
        "main_sha256",
        "engine_sha256",
        "evaluation_sha256",
        "training_manifest_sha256",
    )
    str_keys = ("schema_version", "source_commit", "reviewer", "approved_at_utc")
    required_keys = set(sha_keys) | set(str_keys) | {"approved"}
    missing = sorted(required_keys - set(freeze.keys()))
    if missing:
        raise ValueError(f"Faltan claves obligatorias en freeze.json: {missing}")

    if not isinstance(freeze.get("approved"), bool) or freeze["approved"] is not True:
        raise ValueError("Freeze no aprobado (approved != True)")

    for key in str_keys:
        val = freeze.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"Campo obligatorio inválido o vacío en freeze.json: {key}")

    hex_chars = set("0123456789abcdef")
    for key in sha_keys:
        val = freeze.get(key)
        if not isinstance(val, str) or len(val) != 64 or not set(val).issubset(hex_chars):
            raise ValueError(f"SHA-256 inválido en freeze.json para {key}")

    checks = [
        ("config_sha256", config_path),
        ("split_sha256", split_path),
        ("model_sha256", model_path),
        ("main_sha256", main_path),
    ]
    if engine_path is not None:
        checks.append(("engine_sha256", engine_path))
    if evaluation_path is not None:
        checks.append(("evaluation_sha256", evaluation_path))
    if training_manifest_path is not None:
        checks.append(("training_manifest_sha256", training_manifest_path))

    for key, file_path in checks:
        target = Path(file_path)
        if not target.is_file():
            raise FileNotFoundError(f"Falta archivo requerido para {key}: {target}")
        observed = _i2_sha256_file(target)
        if observed != freeze[key]:
            raise ValueError(f"Hash alterado para {key}: esperado={freeze[key]}, observado={observed}")

    model_obj = json.loads(Path(model_path).read_text(encoding="utf-8"))
    for model_key in ("config_sha256", "split_sha256", "training_manifest_sha256", "source_commit"):
        if model_obj.get(model_key) != freeze[model_key]:
            raise ValueError(f"Inconsistencia entre model.json y freeze.json en {model_key}")

    return freeze
