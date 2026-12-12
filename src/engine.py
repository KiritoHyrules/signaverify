import hashlib
import io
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


def preprocess_image(path_or_array, config):
    raise NotImplementedError("A02 pendiente: preprocesamiento")
def extract_descriptors(binary_array, config):
    raise NotImplementedError("A02 pendiente: descriptores")
def compare_pair(query_desc, ref_desc, config):
    raise NotImplementedError("A03 pendiente: similitud")
def build_query_features(root, images_df, split_df, config, partition):
    raise NotImplementedError("A03 pendiente: features")
def fit_model(train_df, config):
    raise NotImplementedError("A04 pendiente: modelo")
def score_queries(query_df, model_dict, config):
    raise NotImplementedError("A04 pendiente: scoring")
def verify_claim(query_array, reference_arrays, model_dict, config):
    raise NotImplementedError("A04 pendiente: inferencia")
