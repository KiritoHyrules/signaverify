"""SignaVerify: archivo generado; editar src/, no main.py."""

# ===== src/engine.py =====
import hashlib
import io
import json
import re
import zipfile
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path, PurePosixPath


_CEDAR_COLUMNS = (
    "id_firma id_estudiante tipo_firma fecha_registro imagen ancho_imagen alto_imagen "
    "cantidad_pixeles descriptor_SIFT etiqueta source id_imitador id_referencia sha256 "
    "estado_calidad motivo_calidad"
).split()
_CEDAR_CLASSES = {"full_org": ("original", "Genuina", 1),
                  "full_forg": ("forgeries", "Falsa", 0)}


def _cedar_members(root, stack):
    if root.is_dir():
        paths = {}
        for entry in root.rglob("*"):
            if entry.is_symlink():
                raise ValueError("Enlace inesperado en la carpeta CEDAR")
            if entry.is_file():
                paths[entry.relative_to(root).as_posix()] = entry
        return sorted(paths), lambda name: paths[name].read_bytes()
    if not root.is_file():
        raise FileNotFoundError("Ruta CEDAR inexistente")
    archive = stack.enter_context(zipfile.ZipFile(root))
    names = [item.filename for item in archive.infolist() if not item.is_dir()]
    if len(set(names)) != len(names) or archive.testzip() is not None:
        raise ValueError("ZIP con entradas duplicadas o CRC incorrecto")
    return sorted(names), archive.read


def _cedar_pixels(raw, extension, limit):
    from PIL import Image

    formats = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}
    with Image.open(io.BytesIO(raw)) as image:
        width, height = image.size
        if formats.get(extension) != image.format:
            raise ValueError("formato_incorrecto")
        if width * height > limit:
            raise ValueError("dimensiones_excesivas")
        image.verify()
    with Image.open(io.BytesIO(raw)) as image:
        rgba = image.convert("RGBA")
        rgb = Image.new("RGB", image.size, "white")
        rgb.paste(rgba, mask=rgba.getchannel("A"))
        digest = hashlib.sha256(f"{width}x{height}:RGB:".encode("ascii"))
        digest.update(rgb.tobytes())
        uniform = all(low == high for low, high in rgb.getextrema())
    return width, height, digest.hexdigest(), uniform


def audit_dataset(root, config):
    """Inventaría un ZIP o carpeta y devuelve el manifest C01 y un informe privado."""
    import pandas as pd
    from PIL import Image

    records, errors, pixel_hashes = [], [], {}
    groups = {key: defaultdict(list) for key in ("archivo", "pixeles", "muestra")}
    layouts = set()
    with ExitStack() as stack:
        names, read = _cedar_members(Path(root), stack)
        for name in names:
            path = PurePosixPath(name)
            if (path.is_absolute() or ".." in path.parts or path.as_posix() != name
                    or "\\" in name or ":" in name):
                raise ValueError("Ruta de inventario inválida")
            if path.name.lower() in {"readme.txt", "thumbs.db", ".ds_store"}:
                continue
            index = len(records)
            row = dict.fromkeys(_CEDAR_COLUMNS)
            row.update(id_firma=index + 1, imagen=name, source="CEDAR")
            records.append(row)
            issues = set()
            errors.append(issues)
            label = _CEDAR_CLASSES.get(path.parent.name)
            if label:
                layouts.add(path.parent.parent)
                prefix, row["tipo_firma"], row["etiqueta"] = label
                match = re.fullmatch(prefix + r"_([1-9][0-9]*)_([1-9][0-9]*)", path.stem)
                if match:
                    owner, sample = map(int, match.groups())
                    row["id_estudiante"] = f"CEDAR:{owner:03d}"
                    key = "expected_genuine_per_writer" if row["etiqueta"] else "expected_forged_per_writer"
                    if sample > config[key]:
                        issues.add("muestra_fuera_de_rango")
                    groups["muestra"][(owner, row["etiqueta"], sample)].append(index)
                else:
                    issues.add("nombre_invalido")
            else:
                issues.add("carpeta_desconocida")

            raw = read(name)
            row["sha256"] = hashlib.sha256(raw).hexdigest()
            groups["archivo"][row["sha256"]].append(index)
            try:
                width, height, pixels, uniform = _cedar_pixels(raw, path.suffix.lower(), config["max_image_pixels"])
            except (OSError, SyntaxError, Image.DecompressionBombError):
                issues.add("imagen_ilegible")
            except ValueError as exc:
                issues.add(str(exc))
            else:
                row.update(ancho_imagen=width, alto_imagen=height, cantidad_pixeles=width * height)
                pixel_hashes[str(index + 1)] = pixels
                groups["pixeles"][pixels].append(index)
                if uniform:
                    issues.add("imagen_uniforme")

    if not records:
        raise ValueError("La ruta no contiene muestras")
    duplicate_groups = {}
    for kind, buckets in groups.items():
        duplicates = [indices for indices in buckets.values() if len(indices) > 1]
        duplicate_groups[kind] = len(duplicates)
        for indices in duplicates:
            identities = {(records[i]["id_estudiante"], records[i]["etiqueta"]) for i in indices}
            for i in indices:
                errors[i].add(f"duplicado_{kind}")
                if len(identities) > 1:
                    errors[i].add("conflicto_titular_o_clase")

    counts = defaultdict(lambda: {"Genuina": 0, "Falsa": 0})
    for row, issues in zip(records, errors):
        row["estado_calidad"] = "invalid" if issues else "ok"
        row["motivo_calidad"] = "|".join(sorted(issues)) or None
        if row["id_estudiante"]:
            counts[row["id_estudiante"]][row["tipo_firma"]] += 1
    expected = {"Genuina": config["expected_genuine_per_writer"],
                "Falsa": config["expected_forged_per_writer"]}
    invalid = sum(bool(issues) for issues in errors)
    counts_ok = (len(counts) == config["expected_writers"]
                 and all(values == expected for values in counts.values()))
    frame = pd.DataFrame(records, columns=_CEDAR_COLUMNS)
    for field in ("ancho_imagen", "alto_imagen", "cantidad_pixeles", "etiqueta"):
        frame[field] = frame[field].astype("Int64")
    csv_bytes = frame.to_csv(index=False, lineterminator="\n", na_rep="").encode("utf-8")
    audit = {
        "ok": counts_ok and not invalid and len(layouts) == 1,
        "images": len(records), "writers": len(counts), "invalid": invalid,
        "expected_writers": config["expected_writers"], "expected_per_writer": expected,
        "counts_per_writer": dict(counts), "counts_match": counts_ok,
        "class_directory_roots": len(layouts), "duplicate_groups": duplicate_groups,
        "pixel_sha256_by_id": pixel_hashes,
        "manifest_sha256": hashlib.sha256(csv_bytes).hexdigest(),
    }
    return frame, audit


def _i1_decode_image(source, max_pixels):
    import numpy as np
    from PIL import Image

    with Image.open(source, formats=("PNG", "JPEG")) as image:
        if image.width * image.height > max_pixels:
            raise ValueError("La imagen excede el límite de píxeles")
        return np.asarray(image.convert("RGBA"))


def preprocess_image(path_or_array, config):
    """Normaliza una imagen PNG/JPEG o una matriz uint8 gris, RGB o RGBA."""
    import cv2
    import numpy as np

    pixel_limit = config["max_image_pixels"]
    pixels = (path_or_array if isinstance(path_or_array, np.ndarray)
              else _i1_decode_image(path_or_array, pixel_limit))
    if (pixels.dtype != np.uint8 or pixels.ndim not in (2, 3) or not pixels.size
            or pixels.shape[0] * pixels.shape[1] > pixel_limit):
        raise ValueError("Se requiere una imagen uint8 válida dentro del límite de píxeles")

    if pixels.ndim == 2:
        gray = pixels
    elif pixels.shape[2] == 1:
        gray = pixels[:, :, 0]
    elif pixels.shape[2] in (3, 4):
        rgb = pixels[:, :, :3]
        if pixels.shape[2] == 4:
            alpha = pixels[:, :, 3:4].astype(np.uint16)
            rgb = ((rgb * alpha + 255 * (255 - alpha) + 127) // 255).astype(np.uint8)
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    else:
        raise ValueError("Se requiere una imagen gris, RGB o RGBA")

    denoised = cv2.medianBlur(gray, config["median_blur_ksize"])
    if denoised.min() == denoised.max():
        raise ValueError("No se detectó tinta")
    _, binary = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    x, y, width, height = cv2.boundingRect(binary)
    crop = binary[y:y + height, x:x + width]
    canvas_width, canvas_height = config["image_width"], config["image_height"]
    padding = config["padding_px"]
    inner_width, inner_height = canvas_width - 2 * padding, canvas_height - 2 * padding
    if min(inner_width, inner_height) < 1 or padding < 0:
        raise ValueError("El padding debe dejar espacio para la firma")
    scale = min(inner_width / width, inner_height / height)
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    if scale < 1:
        # Conservar tinta fina en los píxeles cubiertos durante la reducción.
        resized = cv2.resize(crop, size, interpolation=cv2.INTER_AREA)
        resized = (resized > 0).astype(np.uint8) * 255
    else:
        resized = cv2.resize(crop, size, interpolation=cv2.INTER_NEAREST)
    canvas = np.zeros((canvas_height, canvas_width), dtype=np.uint8)
    left = (canvas_width - size[0]) // 2
    top = (canvas_height - size[1]) // 2
    canvas[top:top + size[1], left:left + size[0]] = resized
    return canvas, {
        "grayscale": gray, "denoised": denoised, "binary": binary,
        "cropped": crop, "normalized": canvas,
    }


def extract_descriptors(binary_array, config):
    """Devuelve matrices SIFT/ORB/BRISK originales, limitadas por respuesta."""
    import numpy as np

    if (not isinstance(binary_array, np.ndarray) or binary_array.ndim != 2
            or binary_array.dtype != np.uint8 or not binary_array.size):
        raise ValueError("El extractor requiere una matriz gris uint8 no vacía")
    return _i1_extract(binary_array, _i1_detectors(config), config["descriptor_cap"])


def _i1_detectors(config):
    import cv2

    cap = config["descriptor_cap"]
    if cap < 1 or config["orb_wta_k"] != 2:
        raise ValueError("Se requiere un límite positivo y ORB WTA_K=2 para Hamming")
    return {
        "sift": cv2.SIFT_create(),
        "orb": cv2.ORB_create(WTA_K=config["orb_wta_k"]),
        "brisk": cv2.BRISK_create(),
    }


def _i1_extract(binary_array, detectors, cap):
    descriptors = {}
    for name, detector in detectors.items():
        keypoints, matrix = detector.detectAndCompute(binary_array, None)
        if matrix is None or not len(matrix):
            descriptors[name] = None
            continue
        best = sorted(range(len(keypoints)), key=lambda i: (-keypoints[i].response, i))[:cap]
        descriptors[name] = matrix[best]
    return descriptors


def compare_pair(query_desc, ref_desc, config):
    """Compara los descriptores de dos imágenes por correspondencias mutuas."""
    return _i1_compare(
        _i1_matching_descriptors(query_desc), _i1_matching_descriptors(ref_desc), config
    )


def _i1_matching_descriptors(descriptors):
    import numpy as np

    normalized = dict(descriptors)
    sift = normalized.get("sift")
    if sift is not None:
        sift = np.asarray(sift, dtype=np.float32)
        norms = np.linalg.norm(sift, axis=1)
        valid = norms > 0
        normalized["sift"] = sift[valid] / norms[valid, None]
    return normalized


def _i1_compare(query_desc, ref_desc, config):
    import cv2
    import numpy as np

    features = {}
    for name in config["descriptors"]:
        query, reference = query_desc.get(name), ref_desc.get(name)
        available = float(query is not None and reference is not None
                          and len(query) > 0 and len(reference) > 0)
        coverage, distance = 0.0, 1.0
        if available:
            norm = cv2.NORM_L2 if name == "sift" else cv2.NORM_HAMMING
            scale = np.sqrt(2) if name == "sift" else 8 * query.shape[1]
            matches = cv2.BFMatcher(norm, crossCheck=True).match(query, reference)
            if matches:
                coverage = 2 * len(matches) / (len(query) + len(reference))
                median = np.median([match.distance for match in matches])
                distance = float(np.clip(median / scale, 0, 1))
        features.update({
            f"{name}_coverage": coverage,
            f"{name}_distance": distance,
            f"{name}_similarity": coverage * (1 - distance),
            f"{name}_available": available,
        })
    return features


def _i1_feature_names(config):
    return [f"{name}_{component}" for name in config["descriptors"]
            for component in config["feature_components"]]


def _i1_aggregate(query, references, config):
    import numpy as np

    pairs = [_i1_compare(query, reference, config) for reference in references]
    return {
        key: float((np.mean if key.endswith("_available") else np.median)
                   ([pair[key] for pair in pairs]))
        for key in _i1_feature_names(config)
    }


def _i1_quality_warning(features, config):
    if not any(features[f"{name}_available"] for name in config["descriptors"]):
        return "Sin evidencia: no hay descriptores en común con las referencias."
    return None


def _i1_partition(images_df, split_df, partition):
    if partition not in {"train", "validation", "test"}:
        raise ValueError("Se requiere una partición explícita: train, validation o test")
    identity = ["source", "id_firma", "id_estudiante", "sha256"]
    columns = identity + ["split", "role"]
    if not set(columns).issubset(split_df.columns) or not set(identity).issubset(images_df.columns):
        raise ValueError("Faltan columnas de identidad o partición")
    split = split_df.loc[:, columns].copy()
    if split.isna().any().any() or not split["split"].isin(["train", "validation", "test"]).all():
        raise ValueError("El split contiene campos incompletos o particiones inválidas")
    if not split["role"].isin(["reference", "query"]).all() or split["sha256"].duplicated().any():
        raise ValueError("El split contiene roles inválidos o hashes de imagen repetidos")
    if (split.duplicated(identity[:2]).any()
            or split.groupby("id_estudiante")["split"].nunique().gt(1).any()):
        raise ValueError("Hay muestras repetidas o titulares cruzados entre particiones")

    selected = split.loc[split["split"].eq(partition)].copy()
    if selected.empty:
        raise ValueError("La partición solicitada está vacía")
    eligible = images_df.loc[images_df["id_estudiante"].isin(selected["id_estudiante"])
                             & images_df["estado_calidad"].eq("ok")].copy()
    selected["id_firma"] = selected["id_firma"].astype(str)
    eligible["id_firma"] = eligible["id_firma"].astype(str)
    joined = eligible.merge(selected, on=identity, validate="one_to_one")
    if len(joined) != len(eligible) or len(joined) != len(selected):
        raise ValueError("La partición no coincide con las filas válidas del inventario")
    if not joined["etiqueta"].isin([0, 1]).all():
        raise ValueError("El inventario contiene etiquetas inválidas")
    return joined.sort_values("imagen")


def _i1_read_member(root, archive, name):
    relative = PurePosixPath(name)
    if (not relative.parts or relative.is_absolute() or ".." in relative.parts
            or relative.as_posix() != name or "\\" in name or ":" in name):
        raise ValueError("El inventario contiene una ruta inválida")
    try:
        if archive is not None:
            return archive.read(name)
        path = root.joinpath(*relative.parts).resolve()
        if not path.is_relative_to(root):
            raise ValueError("La imagen está fuera de la raíz del dataset")
        return path.read_bytes()
    except (OSError, KeyError, zipfile.BadZipFile):
        raise ValueError("No se pudo leer una imagen de la partición") from None


def build_query_features(root, images_df, split_df, config, partition):
    """Lee solo la partición solicitada y produce una fila por consulta."""
    import cv2
    import numpy as np
    import pandas as pd
    from PIL import Image, __version__ as pillow_version

    selected = _i1_partition(images_df, split_df, partition)
    groups = list(selected.groupby(["source", "id_estudiante"], sort=False))
    ref_count = config["references_per_writer"]
    for _, group in groups:
        references = group.loc[group["role"].eq("reference")]
        queries = group.loc[group["role"].eq("query")]
        if (len(references) != ref_count or ref_count < 1
                or not references["etiqueta"].eq(1).all() or set(queries["etiqueta"]) != {0, 1}):
            raise ValueError("Cada titular requiere sus referencias genuinas y consultas de ambas clases")

    root = Path(root).resolve()
    detectors = _i1_detectors(config)
    context = (json.dumps(config, sort_keys=True), cv2.__version__, np.__version__, pillow_version)
    image_records, query_records = [], []
    with ExitStack() as stack:
        archive = None if root.is_dir() else stack.enter_context(zipfile.ZipFile(root))
        for _, group in groups:
            cache, refs, queries = {}, [], []
            for row in group.to_dict("records"):
                raw = _i1_read_member(root, archive, row["imagen"])
                if hashlib.sha256(raw).hexdigest() != row["sha256"]:
                    raise ValueError("El hash de una imagen no coincide con el inventario")
                key = (row["sha256"], context)
                try:
                    pixels = _i1_decode_image(io.BytesIO(raw), config["max_image_pixels"])
                except (OSError, Image.DecompressionBombError):
                    raise ValueError("No se pudo decodificar una imagen de la partición") from None
                binary, stages = preprocess_image(pixels, config)
                matrices = _i1_extract(binary, detectors, config["descriptor_cap"])
                crop = stages["cropped"]
                ink_fraction = float(np.count_nonzero(binary) / binary.size)
                ink_aspect = crop.shape[1] / crop.shape[0]
                cache[key] = _i1_matching_descriptors(matrices)
                sift = matrices["sift"]
                image_record = {col: row[col] for col in images_df.columns}
                image_record["descriptor_SIFT"] = (json.dumps(sift.mean(axis=0, dtype=np.float64).tolist())
                                                   if sift is not None else None)
                image_record.update(
                    {f"n_{name}": len(matrix) if matrix is not None else 0
                     for name, matrix in matrices.items()}
                )
                image_record.update(ink_fraction=ink_fraction, ink_aspect_ratio=ink_aspect)
                image_records.append(image_record)
                if row["role"] == "reference":
                    refs.append(key)
                else:
                    queries.append((row, key))
            references = [cache[key] for key in refs]
            for row, key in queries:
                features = _i1_aggregate(cache[key], references, config)
                record = {key: row[key] for key in ("source", "id_firma", "id_estudiante", "split", "etiqueta")}
                record.update(n_references=ref_count, quality_warning=_i1_quality_warning(features, config))
                query_records.append({**record, **features})

    image_features = pd.DataFrame.from_records(image_records)
    query_features = pd.DataFrame.from_records(query_records)
    diagnostics = {
        "partition": partition,
        "n_images": len(image_features),
        "n_queries": len(query_features),
        "n_references": len(image_features) - len(query_features),
        "n_comparisons": len(query_features) * ref_count,
        "n_no_evidence": int(query_features["quality_warning"].notna().sum()),
        "images_without_descriptor": {
            name: int(image_features[f"n_{name}"].eq(0).sum()) for name in config["descriptors"]
        },
    }
    return query_features, image_features, diagnostics


def _i1_feature_matrix(frame, names):
    import numpy as np

    if frame.empty or not set(names).issubset(frame.columns):
        raise ValueError("Falta la tabla de características de consulta")
    values = frame[names].to_numpy(dtype=np.float64)
    if not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
        raise ValueError("Las características deben ser finitas y estar en [0, 1]")
    return values


def _i1_scores(values, model, config):
    import numpy as np

    names = _i1_feature_names(config)
    if model["feature_names"] != names:
        raise ValueError("El modelo declara un orden de características incompatible")
    mean, scale, coef = (np.asarray(model[key], dtype=np.float64)
                         for key in ("scaler_mean", "scaler_scale", "coef"))
    intercept = float(model["intercept"])
    if (any(v.shape != (len(names),) or not np.isfinite(v).all() for v in (mean, scale, coef))
            or (scale <= 0).any() or not np.isfinite(intercept)):
        raise ValueError("Parámetros de modelo inválidos")

    similarities = [names.index(f"{d}_similarity") for d in config["descriptors"]]
    availability = [names.index(f"{d}_available") for d in config["descriptors"]]
    no_evidence = ~(values[:, availability] > 0).any(axis=1)
    baseline = values[:, similarities].mean(axis=1)
    logits = ((values - mean) / scale) @ coef + intercept
    if not np.isfinite(logits).all():
        raise ValueError("El modelo produjo logits no finitos")
    logistic = np.exp(-np.logaddexp(0, -logits))
    baseline[no_evidence] = 0.0
    logistic[no_evidence] = 0.0
    return baseline, logistic, no_evidence


def fit_model(train_df, config):
    """Ajusta M1 solo en train y comprueba la paridad de sus parámetros JSON."""
    import warnings

    import numpy as np
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    if "split" not in train_df or not train_df["split"].fillna("").eq("train").all():
        raise ValueError("El ajuste requiere exclusivamente consultas de train")
    names = _i1_feature_names(config)
    values = _i1_feature_matrix(train_df, names)
    labels = train_df["etiqueta"]
    if labels.isna().any() or set(labels) != {0, 1}:
        raise ValueError("Train requiere etiquetas binarias de ambas clases")
    scaler = StandardScaler()
    transformed = scaler.fit_transform(values)
    estimator = LogisticRegression(
        C=config["logistic_C"], max_iter=config["logistic_max_iter"],
        solver="lbfgs", random_state=config["seed"],
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        estimator.fit(transformed, labels.to_numpy(dtype=int))
    model = {
        "schema_version": config["schema_version"],
        "feature_names": names,
        "scaler_mean": scaler.mean_.tolist(),
        "scaler_scale": scaler.scale_.tolist(),
        "coef": estimator.coef_[0].tolist(),
        "intercept": float(estimator.intercept_[0]),
    }
    exported = json.loads(json.dumps(model, allow_nan=False))
    _, scores, no_evidence = _i1_scores(values, exported, config)
    expected = estimator.predict_proba(transformed)[:, 1]
    expected[no_evidence] = 0.0
    if not np.allclose(expected, scores, atol=1e-8, rtol=0):
        raise RuntimeError("La puntuación JSON no coincide con scikit-learn")
    return model


def score_queries(query_df, model_dict, config):
    """Añade B0 y M1 a una copia de la tabla sin calibrar umbrales."""
    names = _i1_feature_names(config)
    values = _i1_feature_matrix(query_df, names)
    baseline, logistic, _ = _i1_scores(values, model_dict, config)
    return query_df.assign(baseline_score=baseline, model_score=logistic)


def verify_claim(query_array, reference_arrays, model_dict, config):
    """Devuelve el resultado experimental C09 con un umbral ya calibrado."""
    import math
    import numpy as np

    ref_count = config["references_per_writer"]
    if len(reference_arrays) != ref_count or ref_count < 1:
        raise ValueError(f"La verificación requiere {ref_count} referencias genuinas")
    threshold = model_dict.get("threshold")
    if (type(threshold) not in (int, float) or not math.isfinite(threshold) or threshold <= 0):
        raise ValueError("La verificación requiere un umbral calibrado positivo")

    detectors = _i1_detectors(config)
    descriptors = []
    for image in (query_array, *reference_arrays):
        binary, _ = preprocess_image(image, config)
        descriptors.append(_i1_matching_descriptors(
            _i1_extract(binary, detectors, config["descriptor_cap"])
        ))
    features = _i1_aggregate(descriptors[0], descriptors[1:], config)
    values = np.asarray([list(features.values())], dtype=np.float64)
    baseline, logistic, _ = _i1_scores(values, model_dict, config)
    return {
        "baseline_score": float(baseline[0]),
        "model_score": float(logistic[0]),
        "threshold": float(threshold),
        "decision": int(logistic[0] >= threshold),
        "features": features,
        "quality_warning": _i1_quality_warning(features, config),
    }

# ===== src/evaluation.py =====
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


def _i2_sha256_canonical(path):
    raw = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def verify_freeze_bundle(
    freeze_path,
    config_path,
    split_path,
    model_path,
    main_path,
    engine_path,
    evaluation_path,
    training_manifest_path,
):
    """Valida freeze.json (esquema, approved=True y 7 SHA-256 LF canónicos) antes de ejecutar test."""
    if freeze_path is None:
        raise ValueError("Falta ruta obligatoria para freeze.json")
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
        ("engine_sha256", engine_path),
        ("evaluation_sha256", evaluation_path),
        ("training_manifest_sha256", training_manifest_path),
    ]

    for key, file_path in checks:
        if file_path is None:
            raise ValueError(f"Falta ruta obligatoria para {key}")
        target = Path(file_path)
        if not target.is_file():
            raise FileNotFoundError(f"Falta archivo requerido para {key}: {target}")
        observed = _i2_sha256_canonical(target)
        if observed != freeze[key]:
            raise ValueError(f"Hash alterado para {key}: esperado={freeze[key]}, observado={observed}")

    model_obj = json.loads(Path(model_path).read_text(encoding="utf-8"))
    for model_key in ("config_sha256", "split_sha256", "training_manifest_sha256", "source_commit"):
        if model_obj.get(model_key) != freeze[model_key]:
            raise ValueError(f"Inconsistencia entre model.json y freeze.json en {model_key}")

    return freeze

# ===== src/web_app.py =====
# I3: local capture, experimental inference and read-only aggregate results.
import csv
import hashlib
import io
import json
import os
import re
import stat
import struct
import tempfile
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from threading import Lock
from uuid import uuid4


def _web_alias(value):
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", value):
        return value.lower()
    return None


def _web_capture_id(value):
    return isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,38}", value) is not None


def _web_private_name(value):
    return isinstance(value, str) and (value == "" or (
        len(value) <= 80 and value[0].isalpha()
        and all(char.isalpha() or char in " '-’" for char in value)
    ))


def _web_decode_image(payload, formats, max_pixels, *, preserve_alpha=False):
    from PIL import Image

    try:
        with Image.open(io.BytesIO(payload), formats=formats) as image:
            if not 0 < image.width * image.height <= max_pixels or getattr(image, "is_animated", False):
                raise ValueError()
            if image.format == "PNG":
                # Pixel decoding alone can succeed without the required empty IEND chunk.
                if not payload.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
                    raise ValueError()
                image.verify()
        with Image.open(io.BytesIO(payload), formats=formats) as image:
            rgba = image.convert("RGBA")
            pixels = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba)
            low, high = pixels.convert("L").getextrema()
            if low == high or low >= 250:
                raise ValueError()
            return rgba if preserve_alpha else pixels
    except (OSError, ValueError, EOFError, SyntaxError, struct.error, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid capture image") from exc


def _web_same_record(row, expected):
    return row == expected and all(type(row[key]) is type(value) for key, value in expected.items())


class _WebCaptureStore:
    """One local Flask process per root; the sidecar is the capture commit."""

    FIELDS = (
        "id_firma", "id_estudiante", "tipo_firma", "fecha_registro", "imagen",
        "ancho_imagen", "alto_imagen", "cantidad_pixeles", "descriptor_SIFT",
        "etiqueta", "source", "id_imitador", "id_referencia", "sha256",
        "estado_calidad", "motivo_calidad", "owner_name",
    )

    def __init__(self, root, max_bytes, max_pixels):
        base = Path(root).resolve()
        self.root = base / "Proyecto_Firmas"
        self.max_bytes = max_bytes
        self.max_pixels = max_pixels
        self.lock = Lock()
        self.records = {}
        self.ready = not any(part.lower() in {"cedar", "full_org", "full_forg"} for part in base.parts)
        try:
            if self.ready and (self.root.exists() or self.root.is_symlink()):
                self._recover()
        except OSError:
            self.ready = False

    @staticmethod
    def _directory(path, *, create=False):
        if path.is_symlink() or path.is_junction():
            raise OSError("Capture directory cannot be a link")
        if create:
            path.mkdir(parents=True, exist_ok=True)
        if not path.is_dir():
            raise OSError("Capture directory is unavailable")

    @staticmethod
    def _read(path, limit):
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError("Invalid capture artifact")
        with path.open("rb") as stream:
            payload = stream.read(limit + 1)
        if len(payload) > limit:
            raise ValueError("Invalid capture artifact size")
        return payload

    @staticmethod
    def _replace(path, data):
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".b02-", suffix=".tmp", delete=False) as temp:
            pending = Path(temp.name)
            try:
                temp.write(data)
                temp.flush()
                os.fsync(temp.fileno())
                temp.close()
                pending.replace(path)
            finally:
                temp.close()
                pending.unlink(missing_ok=True)

    @staticmethod
    def _relative_path(owner, kind, capture_id):
        return Path("owner-" + owner, "Genuine" if kind == "Genuina" else "Forged", capture_id + ".png")

    def _record(self, capture_id, owner, actor, kind, ref, name, date, png, width, height):
        return dict(
            id_firma=capture_id, id_estudiante=owner, tipo_firma=kind,
            fecha_registro=date, imagen=self._relative_path(owner, kind, capture_id).as_posix(),
            ancho_imagen=width, alto_imagen=height, cantidad_pixeles=width * height,
            descriptor_SIFT="", etiqueta=int(kind == "Genuina"), source="capture",
            id_imitador=actor, id_referencia=ref, sha256=hashlib.sha256(png).hexdigest(),
            estado_calidad="ok", motivo_calidad="", owner_name=name, consent=True,
        )

    def _write_metadata(self, records):
        index = self.root / "metadata.csv"
        if index.is_symlink() or index.is_junction():
            raise OSError("Capture index cannot be a link")
        text = io.StringIO(newline="")
        writer = csv.DictWriter(text, fieldnames=self.FIELDS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(records[key] for key in sorted(records, key=int))
        self._replace(index, text.getvalue().encode("utf-8"))

    def _quarantine(self, path):
        if path.is_symlink() or path.is_junction() or not path.is_file():
            return
        recovery = self.root / ".recovery"
        self._directory(recovery, create=True)
        path.replace(recovery / f"{uuid4().hex}-{path.name}")

    def _load_pair(self, owner, kind, capture_id, image_path, sidecar):
        try:
            row = json.loads(self._read(sidecar, 8192))
            if not isinstance(row, dict) or row.get("consent") is not True:
                return None
            actor, ref, name = (row.get(field) for field in ("id_imitador", "id_referencia", "owner_name"))
            if not _web_alias(actor) or _web_alias(actor) != actor or not _web_private_name(name):
                return None
            if kind == "Genuina" and (actor != owner or ref != ""):
                return None
            if kind == "Falsa" and (actor == owner or not _web_capture_id(ref)):
                return None
            date = row["fecha_registro"]
            if not isinstance(date, str) or not date.endswith("Z"):
                return None
            datetime.fromisoformat(date)
            png = self._read(image_path, self.max_bytes)
            w, h = _web_decode_image(png, ("PNG",), self.max_pixels).size
            expected = self._record(capture_id, owner, actor, kind, ref, name, date, png, w, h)
            return expected if _web_same_record(row, expected) else None
        except (FileNotFoundError, ValueError, TypeError, KeyError):
            return None

    def _recover(self):
        self._directory(self.root)
        for pending in self.root.glob(".b02-*.tmp"):
            self._quarantine(pending)
        records = {}
        for owner_dir in sorted(self.root.glob("owner-*")):
            owner = owner_dir.name.removeprefix("owner-")
            if _web_alias(owner) != owner or owner_dir.is_symlink() or owner_dir.is_junction() or not owner_dir.is_dir():
                continue
            for kind, category in (("Genuina", "Genuine"), ("Falsa", "Forged")):
                images = owner_dir / category
                if images.is_symlink() or images.is_junction() or not images.is_dir():
                    continue
                for pending in images.glob(".b02-*.tmp"):
                    self._quarantine(pending)
                ids = {p.stem for p in images.iterdir()
                       if p.suffix in {".png", ".json"} and _web_capture_id(p.stem)}
                for capture_id in sorted(ids, key=int):
                    png, sidecar = images / f"{capture_id}.png", images / f"{capture_id}.json"
                    row = self._load_pair(owner, kind, capture_id, png, sidecar)
                    if row is not None and capture_id not in records:
                        records[capture_id] = row
                    else:
                        self._quarantine(sidecar)
                        self._quarantine(png)
        for capture_id, row in tuple(records.items()):
            if row["tipo_firma"] != "Falsa":
                continue
            reference = records.get(row["id_referencia"])
            if not reference or reference["tipo_firma"] != "Genuina" or (
                reference["id_estudiante"] != row["id_estudiante"]
            ):
                png = self.root / self._relative_path(row["id_estudiante"], "Falsa", capture_id)
                self._quarantine(png.with_suffix(".json"))
                self._quarantine(png)
                del records[capture_id]
        self._write_metadata(records)
        self.records = records

    def _reference(self, capture_id, owner=None):
        record = self.records.get(capture_id)
        if not record or record["tipo_firma"] != "Genuina" or (
            owner is not None and record["id_estudiante"] != owner
        ):
            return None
        path = self.root / self._relative_path(record["id_estudiante"], "Genuina", capture_id)
        try:
            for directory in (self.root, path.parent.parent, path.parent):
                self._directory(directory)
            data = self._read(path, self.max_bytes)
            sidecar = json.loads(self._read(path.with_suffix(".json"), 8192))
        except (OSError, ValueError):
            return None
        return data if _web_same_record(sidecar, record) and hashlib.sha256(data).hexdigest() == record["sha256"] else None

    def references(self, owner):
        with self.lock:
            if not self.ready:
                raise OSError("Capture store unavailable")
            ids = sorted(self.records, key=int)
            return [capture_id for capture_id in ids if self._reference(capture_id, owner) is not None]

    def reference(self, capture_id):
        with self.lock:
            if not self.ready:
                raise OSError("Capture store unavailable")
            return self._reference(capture_id)

    def verification_references(self, required, owner=None):
        """Return a stable snapshot of distinct, intact consented references."""
        with self.lock:
            if not self.ready:
                raise OSError("Capture store unavailable")
            groups, seen = {}, set()
            for capture_id in sorted(self.records, key=int):
                row = self.records[capture_id]
                alias = row["id_estudiante"]
                if owner is not None and alias != owner:
                    continue
                group = groups.setdefault(alias, [])
                key = alias, row["sha256"]
                if len(group) >= required or key in seen:
                    continue
                payload = self._reference(capture_id, alias)
                if payload is not None:
                    group.append(payload)
                    seen.add(key)
            return groups

    def save(self, owner, actor, kind, ref, name, encoded):
        with self.lock:
            if not self.ready:
                raise OSError("Capture store unavailable")
            if kind == "Falsa" and self._reference(ref, owner) is None:
                return None
            png, w, h = encoded
            capture_id = str(uuid4().int)
            while capture_id in self.records:
                capture_id = str(uuid4().int)
            path = self.root / self._relative_path(owner, kind, capture_id)
            date = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            row = self._record(capture_id, owner, actor, kind, ref, name, date, png, w, h)
            records = self.records | {capture_id: row}
            sidecar = path.with_suffix(".json")
            try:
                for directory in (self.root, path.parent.parent, path.parent):
                    self._directory(directory, create=True)
                if path.exists() or path.is_symlink() or sidecar.exists() or sidecar.is_symlink():
                    raise OSError("Capture identifier collision")
                self._replace(path, png)
                self._write_metadata(records)
                self._replace(sidecar, json.dumps(row, ensure_ascii=False, allow_nan=False).encode("utf-8"))
            except OSError:
                # No more writes after a partial transaction; restart reconciles from sidecars.
                self.ready = False
                raise
            self.records = records
            return capture_id


def _web_results_artifact(root, name):
    path = root / name
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 2_000_000:
        raise ValueError("Invalid artifact")
    with path.open("rb") as stream:
        payload = stream.read(2_000_001)
    if len(payload) > 2_000_000:
        raise ValueError("Invalid artifact size")
    return payload


def _web_results_json(payload):
    def invalid_constant(_):
        raise ValueError("Nonfinite JSON number")

    data = json.loads(payload, parse_float=Decimal, parse_constant=invalid_constant)
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object")
    return data


def _web_results_number(value, *, rate=False, nullable=False):
    if value is None and nullable:
        return None
    if type(value) not in {int, Decimal}:
        raise ValueError("Expected a finite exported number")
    decimal = Decimal(value)
    if not decimal.is_finite() or decimal.adjusted() > 308 or (rate and not 0 <= decimal <= 1):
        raise ValueError("Invalid exported number")
    return decimal


def _web_results_models(metrics, *, scientific=False):
    models = metrics["models"]
    if not isinstance(models, dict) or set(models) != {"baseline", "logistic"}:
        raise ValueError("Expected B0 and M1")
    labels = {"baseline": ("B0", "Línea base de similitud"), "logistic": ("M1", "Regresión logística")}
    counts = ("n", "tn", "fp", "fn", "tp")
    groups = (
        ("accuracy", "Accuracy"), ("precision", "Precision"), ("recall", "Recall"),
        ("f1", "F1"), ("far", "FAR"), ("frr", "FRR"),
    )
    series = {}
    class_sizes = None
    for key, (label, title) in labels.items():
        source = models[key]
        if not isinstance(source, dict) or any(type(source[k]) is not int or not 0 <= source[k] <= 10**9 for k in counts):
            raise ValueError("Invalid confusion counts")
        n, tn, fp, fn, tp = (source[k] for k in counts)
        if n != tn + fp + fn + tp or n == 0:
            raise ValueError("Invalid evaluation size")
        sizes = (tn + fp, fn + tp)
        if class_sizes is not None and class_sizes != sizes:
            raise ValueError("Models must share the evaluation population")
        class_sizes = sizes
        threshold = _web_results_number(source["threshold"])
        if threshold <= 0:
            raise ValueError("Invalid threshold")
        fractions = ((tn + tp, n), (tp, tp + fp), (tp, fn + tp),
                     (2 * tp, 2 * tp + fp + fn), (fp, tn + fp), (fn, fn + tp))
        values = {}
        for (name, _), (num, den) in zip(groups, fractions, strict=True):
            ratio = _web_results_number(source[name], rate=True, nullable=True)
            if den == 0 and ratio is not None:
                raise ValueError("Undefined metric must be null")
            if scientific and den and (ratio is None or abs(ratio - Decimal(num) / den) > Decimal("1e-8")):
                raise ValueError("Metric contradicts confusion counts")
            values[name] = dict(
                exact=ratio, display=None if ratio is None else f"{ratio * 100:.2f}".replace(".", ","),
                width=None if ratio is None else f"{ratio * 100:.2f}", numerator=num, denominator=den,
            )
        series[key] = dict(
            label=label, title=title, n=n, matrix=((tn, fp), (fn, tp)), threshold=threshold,
            auc=_web_results_number(source["roc_auc"], rate=True, nullable=True), values=values,
        )
    return series, groups, class_sizes


def _web_results_roc(payload):
    reader = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    if next(reader, None) != ["fpr", "tpr", "threshold"]:
        raise ValueError("Invalid ROC header")
    rows = []
    for index, row in enumerate(reader):
        if index >= 10_000 or len(row) != 3:
            raise ValueError("Invalid ROC row")
        x = _web_results_number(Decimal(row[0]), rate=True)
        y = _web_results_number(Decimal(row[1]), rate=True)
        threshold = _web_results_number(Decimal(row[2]), rate=True) if row[2] or index else None
        if rows and (x < rows[-1][0] or y < rows[-1][1]):
            raise ValueError("Nonmonotonic ROC ordering")
        rows.append((x, y, threshold))
    if rows and (rows[0][:2] != (0, 0) or rows[-1][:2] != (1, 1)):
        raise ValueError("Invalid ROC endpoints")
    # SVG coordinates only; consume the ROC points and AUC supplied by I2.
    points = " ".join(f"{48 + x * 400:.3f},{230 - y * 200:.3f}" for x, y, _ in rows)
    return rows, points


def _web_results_model_shape(model):
    expected = [f"{detector}_{component}" for detector in ("sift", "orb", "brisk")
                for component in ("coverage", "distance", "similarity", "available")]
    if model["feature_names"] != expected or not isinstance(model["training_manifest_sha256"], str) or not re.fullmatch(
        r"[a-f0-9]{64}", model["training_manifest_sha256"]
    ):
        raise ValueError("Invalid C04 model metadata")
    for field in ("scaler_mean", "scaler_scale", "coef"):
        values = model[field]
        if not isinstance(values, list) or len(values) != len(expected):
            raise ValueError("Invalid C04 model vector")
        numeric = [_web_results_number(value) for value in values]
        if field == "scaler_scale" and any(value <= 0 for value in numeric):
            raise ValueError("Invalid C04 model scale")
    _web_results_number(model["intercept"])


def _web_dashboard(results_dir, approval, *, operational_model_sha256=None):
    pending = dict(state="pending", message="Configura un directorio con los artefactos agregados de un solo run.")
    invalid = dict(state="invalid", message="No se muestran cifras: verifica el formato y la correspondencia del bundle.")
    names = ("metrics.json", "model.json", "roc_baseline.csv", "roc_model.csv")
    try:
        root = Path(results_dir)
        if root.is_symlink() or root.is_junction() or (root.exists() and not root.is_dir()):
            return invalid
        data = {"metrics.json": _web_results_artifact(root, "metrics.json")}
        metrics = _web_results_json(data["metrics.json"])
        if metrics["schema_version"] != "1.0":
            return invalid
        identity = (metrics["run_id"], metrics["dataset"], metrics["partition"])
        series, groups, sizes = _web_results_models(metrics, scientific=identity[1:] == ("CEDAR", "test"))
        result = dict(run_id=identity[0], dataset=identity[1], partition=identity[2],
                      series=series, groups=groups, sizes=sizes)
        if identity == ("FIXTURE_NOT_REAL", "SYNTHETIC_FIXTURE", "fixture"):
            # The versioned fixture has no scores, ROC or scientific approval.
            if approval is not None or any((root / name).exists() or (root / name).is_symlink()
                                           for name in (*names[1:], "run_manifest.json")):
                return invalid
            if any(model["auc"] is not None for model in series.values()):
                return invalid
            return result | dict(state="fixture")
        if identity[1:] != ("CEDAR", "test") or not isinstance(identity[0], str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", identity[0]
        ):
            return invalid
        manifest_bytes = _web_results_artifact(root, "run_manifest.json")
        manifest = _web_results_json(manifest_bytes)
        model_fields = {"config_sha256": 64, "split_sha256": 64, "source_commit": 40}
        for key, width in model_fields.items():
            if not isinstance(manifest[key], str) or not re.fullmatch(f"[a-f0-9]{{{width}}}", manifest[key]):
                return invalid
        if any(manifest[field] != metrics[field] for field in
               ("schema_version", "run_id", "dataset", "partition", "split_sha256")):
            return invalid
        digests = manifest["artifact_sha256"]
        if not isinstance(digests, dict) or set(digests) != set(names):
            return invalid
        for name in names:
            if name not in data:
                data[name] = _web_results_artifact(root, name)
            if hashlib.sha256(data[name]).hexdigest() != digests[name]:
                return invalid
        model = _web_results_json(data["model.json"])
        _web_results_model_shape(model)
        if any(model[key] != manifest[key] for key in (*model_fields, "schema_version")):
            return invalid
        for key, threshold, roc in (("baseline", "baseline_threshold", "roc_baseline.csv"),
                                     ("logistic", "threshold", "roc_model.csv")):
            entry = series[key]
            if _web_results_number(model[threshold]) != entry["threshold"]:
                return invalid
            entry["roc"], entry["points"] = _web_results_roc(data[roc])
            if bool(entry["roc"]) != (entry["auc"] is not None):
                return invalid
            if entry["roc"]:
                # Validate the export, never substitute a recalculated value in the UI.
                area = sum((x1 - x0) * (y0 + y1) / 2
                           for (x0, y0, _), (x1, y1, _) in zip(entry["roc"], entry["roc"][1:]))
                if abs(area - entry["auc"]) > Decimal("1e-8"):
                    return invalid
        digest = hashlib.sha256(manifest_bytes).hexdigest()
        if approval is None:
            return pending | dict(message="El bundle es consistente. Falta vincular el manifiesto confirmado por I2.")
        if approval != digest:
            return invalid | dict(message="El manifiesto no coincide con el run confirmado. No se muestran cifras.")
        if operational_model_sha256 != digests["model.json"]:
            return invalid | dict(message="El modelo operativo no coincide con el run confirmado.")
        return result | dict(state="approved", manifest=manifest, manifest_sha256=digest)
    except FileNotFoundError:
        return pending
    except (OSError, KeyError, ValueError, TypeError, InvalidOperation, csv.Error, RecursionError):
        return invalid


def _web_verification_model(path, config, config_sha256):
    if path is None or config_sha256 is None:
        return None, None
    path = Path(path)
    try:
        payload = _web_results_artifact(path.parent, path.name)
        digest = hashlib.sha256(payload).hexdigest()
        checksum = _web_results_artifact(path.parent, path.name + ".sha256").decode("ascii").split()
        if not checksum or checksum[0] != digest or checksum[1:] not in ([], [path.name], ["*" + path.name]):
            raise ValueError("Invalid model checksum")
        model = _web_results_json(payload)
        _web_results_model_shape(model)
        if (model["feature_names"] != _i1_feature_names(config)
                or model["schema_version"] != config["schema_version"]
                or model["config_sha256"] != config_sha256
                or not re.fullmatch(r"[a-f0-9]{64}", config_sha256)
                or not re.fullmatch(r"[a-f0-9]{64}", model["split_sha256"])
                or not re.fullmatch(r"[a-f0-9]{40}", model["source_commit"])
                or type(model.get("frozen", False)) is not bool
                or any(_web_results_number(model[key]) <= 0 for key in ("threshold", "baseline_threshold"))
                or any(float(value) <= 0 for value in model["scaler_scale"])):
            raise ValueError("Incompatible calibrated model")
        numeric = ("threshold", "baseline_threshold", "intercept")
        vectors = ("scaler_mean", "scaler_scale", "coef")
        for key in numeric:
            model[key] = float(model[key])
        for key in vectors:
            model[key] = [float(value) for value in model[key]]
        from math import isfinite
        if (not all(isfinite(model[key]) for key in numeric)
                or not all(isfinite(value) for key in vectors for value in model[key])
                or any(model[key] <= 0 for key in ("threshold", "baseline_threshold"))):
            raise ValueError("Model parameters outside runtime precision")
        return model, digest
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, RecursionError):
        return None, None


def _web_cedar_catalog(path, required):
    if path is None:
        return {}
    path = Path(path)
    try:
        _WebCaptureStore._directory(path.parent)
        data = _web_results_json(_web_results_artifact(path.parent, path.name))
        owners = data["owners"]
        if data["schema_version"] != "1.0" or data["source"] != "CEDAR" or not isinstance(owners, list):
            raise ValueError("Invalid catalog")
        result, seen = {}, set()
        for index, row in enumerate(owners, 1):
            alias, refs = row["owner_id"], row["references"]
            if not re.fullmatch(r"CEDAR:[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", alias) or alias in seen:
                raise ValueError("Invalid catalog owner")
            seen.add(alias)
            result[f"CEDAR:demo-{index}"] = refs if isinstance(refs, list) and len(refs) == required else []
        return result
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return {}


def _web_cedar_references(root, entries, max_bytes, max_pixels):
    refs, ids, digests = [], set(), set()
    try:
        _WebCaptureStore._directory(root)
        for row in entries:
            ref_id, name, digest = (row[key] for key in ("id_firma", "path", "sha256"))
            parts = name.split("/")
            if (not isinstance(ref_id, str) or not ref_id or ref_id in ids or digest in digests
                    or any(part in ("", ".", "..") or part.endswith((" ", ".")) or Path(part).is_reserved()
                           for part in parts)
                    or any(char in name for char in ("\\", ":", "\x00"))):
                return []
            path = root
            for part in parts[:-1]:
                path /= part
                _WebCaptureStore._directory(path)
            payload = _WebCaptureStore._read(path / parts[-1], max_bytes)
            if hashlib.sha256(payload).hexdigest() != digest:
                return []
            refs.append(_web_decode_image(payload, ("PNG", "JPEG"), max_pixels, preserve_alpha=True))
            ids.add(ref_id)
            digests.add(digest)
        return refs
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def create_app(config, capture_root, model_path, results_dir, *, reference_catalog=None,
               approved_results_manifest_sha256=None, config_sha256=None):
    from flask import Flask, Response, jsonify, render_template, request
    from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

    resources = Path(__file__).resolve().parent / "web"
    if not resources.is_dir():  # Direct imports of the source fragment.
        resources = resources.parent.parent / "web"
    app = Flask(__name__, template_folder=str(resources / "templates"),
                static_folder=str(resources / "static"))
    max_bytes = config["max_upload_bytes"]
    max_pixels = config["max_image_pixels"]
    required_refs = config["references_per_writer"]
    store = _WebCaptureStore(capture_root, max_bytes, max_pixels)
    app.config.update(MAX_CONTENT_LENGTH=max_bytes + 64 * 1024,
                      MAX_FORM_MEMORY_SIZE=64 * 1024, MAX_FORM_PARTS=8,
                      TRUSTED_HOSTS=["127.0.0.1", "localhost"])

    pages = (
        ("home", "/", "Inicio"), ("verify", "/verify", "Verificar"),
        ("capture", "/capture", "Registrar"), ("imitate", "/imitate", "Captura de imitación"),
        ("dashboard", "/dashboard", "Resultados"),
    )
    fixture_owners = {"fixture-demo": required_refs, "fixture-empty": 0}
    model, model_digest = _web_verification_model(model_path, config, config_sha256)
    cedar = _web_cedar_catalog(reference_catalog, required_refs)
    # An explicit pre-freeze model cannot back scientific results. Older C04
    # models are bound by the external approval and exact model bytes instead.
    operational_digest = model_digest if model and model.get("frozen") is not False else None
    model_state = "unavailable" if model is None else (
        "development" if model.get("frozen") is False else "calibrated"
    )

    def verification_owners():
        try:
            captures = store.verification_references(required_refs)
        except OSError:
            captures = {}
        local = [(f"local:{alias}", f"Captura local {index}", len(refs))
                 for index, (alias, refs) in enumerate(sorted(captures.items()), 1) if refs]
        authorized = [(alias, f"CEDAR demo {index}", len(_web_cedar_references(
            Path(reference_catalog).parent, entries, max_bytes, max_pixels)))
            for index, (alias, entries) in enumerate(cedar.items(), 1)]
        return authorized + local

    def page(active, title):
        dashboard = _web_dashboard(results_dir, approved_results_manifest_sha256,
                                   operational_model_sha256=operational_digest) if active == "dashboard" else None
        owners = verification_owners() if active in ("home", "verify") else []
        return render_template("fixture.html", active=active, title=title, pages=pages,
                               required_refs=required_refs, max_bytes=max_bytes, dashboard=dashboard,
                               owners=owners, cedar_available=bool(cedar), model_state=model_state)

    for active, path, title in pages:
        app.add_url_rule(path, active, lambda active=active, title=title: page(active, title))

    def error(status, code, message):
        return jsonify(error_code=code, message=message), status

    @app.after_request
    def headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; "
            "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.path.startswith("/api/") or request.endpoint in ("home", "verify"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(BadRequest)
    def bad_request(_):
        return error(400, "invalid_request", "Solicitud inválida.")

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_):
        return error(413, "upload_too_large", "La imagen o la solicitud supera el tamaño permitido.")

    def read_image(formats, *, recode=False):
        files = request.files.getlist("image")
        if len(files) != 1 or set(request.files) != {"image"}:
            return None, error(400, "missing_image", "Adjunta una sola imagen o dibuja un trazo.")
        payload = files[0].stream.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise RequestEntityTooLarge()
        try:
            pixels = _web_decode_image(payload, formats, max_pixels, preserve_alpha=not recode)
        except ValueError:
            allowed = "PNG" if len(formats) == 1 else "PNG/JPG"
            return None, error(422, "invalid_image", f"Usa una imagen {allowed} válida, con trazo visible y dentro del límite de píxeles.")
        if recode:
            data = io.BytesIO()
            pixels.convert("RGB").save(data, format="PNG")
            if data.tell() > max_bytes:
                raise RequestEntityTooLarge()
            return (data.getvalue(), *pixels.size), None
        return pixels, None

    @app.before_request
    def upload_origin():
        if request.endpoint not in {"verify_fixture", "capture_save", "reference_list", "reference_image"}:
            return None
        origin = request.headers.get("Origin")
        site = request.headers.get("Sec-Fetch-Site")
        if (origin is not None and origin != request.host_url.rstrip("/")) or site == "cross-site" or (
            request.endpoint != "verify_fixture" and site == "same-site"
        ):
            return error(400, "invalid_origin", "Abre la aplicación local para enviar una imagen.")
        if request.method == "POST" and request.mimetype != "multipart/form-data":
            return error(400, "invalid_request", "Envía los campos y una imagen como formulario.")
        return None

    def exact_fields(allowed, required):
        fields = request.form
        return (required <= fields.keys() <= allowed
                and all(len(values) == 1 for _, values in fields.lists()))

    @app.post("/api/verify")
    def verify_fixture():
        if not exact_fields({"owner_id"}, {"owner_id"}) or not request.form["owner_id"]:
            return error(400, "invalid_fields", "Selecciona un titular de prueba.")
        candidate, image_error = read_image(("PNG", "JPEG"))
        if image_error:
            return image_error
        owner = request.form["owner_id"]
        if owner == "fixture-demo":
            return error(503, "model_unavailable", "Imagen validada en modo fixture: no se emitió una decisión.")
        local_owner = owner.removeprefix("local:")
        if owner in cedar:
            references = _web_cedar_references(Path(reference_catalog).parent, cedar[owner], max_bytes, max_pixels)
        elif owner not in fixture_owners and _web_alias(local_owner) == local_owner:
            try:
                payloads = store.verification_references(required_refs, local_owner).get(local_owner, [])
                references = [_web_decode_image(payload, ("PNG",), max_pixels) for payload in payloads]
            except OSError:
                return storage_unavailable()
            except ValueError:
                references = []
        else:
            references = []
        if len(references) != required_refs:
            return error(422, "insufficient_references", f"Se requieren {required_refs} referencias del titular declarado.")
        try:
            import numpy as np

            query = np.asarray(candidate)
            refs = [np.asarray(ref) for ref in references]
            try:
                preprocess_image(query, config)
            except ValueError:
                return error(422, "invalid_image", "No se pudo usar el trazo de la imagen candidata.")
            try:
                for ref in refs:
                    preprocess_image(ref, config)
            except ValueError:
                return error(422, "insufficient_references", f"Se requieren {required_refs} referencias utilizables.")
            if model is None:
                return error(503, "model_unavailable", "Modelo calibrado ausente o incompatible: no se emitió una decisión.")
            result = verify_claim(query, refs, model, config)
        except (ImportError, ArithmeticError, KeyError, ValueError, RuntimeError):
            return error(503, "model_unavailable", "La inferencia experimental no está disponible.")
        return jsonify(result | {"status": "experimental"})

    def storage_unavailable():
        return error(503, "storage_unavailable", "No se pudo confirmar el guardado local. Revisa el almacenamiento y reinicia antes de reintentar.")

    @app.get("/api/references")
    def reference_list():
        owner = _web_alias(request.args.get("owner_id"))
        if not owner or set(request.args) != {"owner_id"} or len(request.args.getlist("owner_id")) != 1:
            return error(400, "invalid_fields", "Ingresa un alias válido de captura experimental.")
        try:
            return jsonify(references=store.references(owner))
        except OSError:
            return storage_unavailable()

    @app.get("/api/references/<capture_id>")
    def reference_image(capture_id):
        if not _web_capture_id(capture_id):
            return error(400, "invalid_fields", "Identificador de referencia inválido.")
        try:
            data = store.reference(capture_id)
        except OSError:
            return storage_unavailable()
        if data is None:
            return error(422, "invalid_reference", "Referencia genuina experimental no disponible.")
        return Response(data, mimetype="image/png", headers={"Cross-Origin-Resource-Policy": "same-origin"})

    @app.post("/api/captures", endpoint="capture_save")
    def save_capture():
        required = {"owner_id", "actor_id", "type", "consent"}
        values = request.form
        owner, actor = _web_alias(values.get("owner_id")), _web_alias(values.get("actor_id"))
        kind, ref, name = values.get("type"), values.get("reference_id", ""), values.get("owner_name", "")
        if (not exact_fields(required | {"owner_name", "reference_id"}, required)
                or not owner or not actor or not _web_private_name(name) or values.get("consent") != "true"
                or kind not in {"Genuina", "Falsa"}
                or (kind == "Genuina" and (actor != owner or ref))
                or (kind == "Falsa" and (owner == actor or not _web_capture_id(ref)))):
            return error(400, "invalid_fields", "Revisa los alias, el consentimiento y la relación entre titular, participante y referencia.")
        encoded, image_error = read_image(("PNG",), recode=True)
        if image_error:
            return image_error
        try:
            capture_id = store.save(owner, actor, kind, ref, name, encoded)
        except OSError:
            return storage_unavailable()
        if capture_id is None:
            return error(422, "invalid_reference", "Selecciona una referencia genuina consentida del titular indicado.")
        return jsonify(id_firma=capture_id, local_saved=True, cloud_status="local_only"), 201

    return app

# ===== src/cli.py =====
# I3 — CLI único. No activar servidor ni leer datos al importar.
import argparse
import hashlib
import json
from pathlib import Path

def cli_main(argv=None):
    parser = argparse.ArgumentParser(description="SignaVerify")
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parent / "contracts" / "config.json")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="auditoría de integridad con resultado privado")
    audit.add_argument("--dataset-root", required=True, type=Path)
    audit.add_argument("--out", required=True, type=Path)
    serve = sub.add_parser("serve", help="capturas locales y verificación experimental")
    serve.add_argument("--capture-root", required=True, type=Path, help="directorio privado para Proyecto_Firmas")
    serve.add_argument("--model", required=True, type=Path, help="modelo calibrado con archivo .sha256 contiguo")
    serve.add_argument("--reference-catalog", type=Path, help="catálogo privado opcional de referencias train autorizadas")
    serve.add_argument("--results", required=True, type=Path, help="directorio de artefactos agregados de un solo run")
    serve.add_argument("--approved-results-manifest-sha256",
                       help="SHA-256 del manifiesto confirmado por I2; no necesario para el fixture")
    args = parser.parse_args(argv)
    config_bytes = args.config.read_bytes()
    config = json.loads(config_bytes.decode("utf-8"))
    if args.command == "serve":
        import logging

        # Do not print aliases or reference IDs from local API request URLs.
        logging.getLogger("werkzeug").setLevel(logging.WARNING)
        app = create_app(config, args.capture_root, args.model, args.results,
                         reference_catalog=args.reference_catalog, config_sha256=hashlib.sha256(config_bytes).hexdigest(),
                         approved_results_manifest_sha256=args.approved_results_manifest_sha256)
        app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
        return 0
    if args.command == "audit":
        import os
        import shutil
        import tempfile

        destination = args.out
        parent = destination.parent
        if not parent.is_dir() or destination.exists() or destination.is_symlink():
            parser.exit(2, "Auditoría no realizada: el destino debe ser un directorio nuevo.\n")
        try:
            frame, report = audit_dataset(args.dataset_root, config)
        except (OSError, ValueError, KeyError, TypeError):
            parser.exit(2, "No se pudo auditar el conjunto indicado.\n")
        staging = Path(tempfile.mkdtemp(prefix=".signaverify-audit-", dir=parent))
        try:
            csv_bytes = frame.to_csv(index=False, lineterminator="\n", na_rep="").encode("utf-8")
            if hashlib.sha256(csv_bytes).hexdigest() != report["manifest_sha256"]:
                raise ValueError("Manifiesto de auditoría inconsistente")
            (staging / "images.csv").write_bytes(csv_bytes)
            (staging / "audit.json").write_text(
                json.dumps(report, indent=2, allow_nan=False), encoding="utf-8"
            )
            os.rename(staging, destination)
        except (OSError, ValueError):
            parser.exit(2, "No se pudo publicar el resultado de auditoría.\n")
        finally:
            if staging.exists():
                shutil.rmtree(staging)
        return 0 if report["ok"] else 1
    parser.exit(2, "Comando no disponible.\n")

if __name__ == "__main__":
    raise SystemExit(cli_main())
