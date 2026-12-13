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
