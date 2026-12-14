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
