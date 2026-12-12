"""SignaVerify: archivo generado; editar src/, no main.py."""

# ===== src/engine.py =====
# I1 — implementar según contracts/COMMON.md. Stubs deliberados: no son motor.
def audit_dataset(root, config):
    raise NotImplementedError("A01 pendiente: auditoría CEDAR")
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

# ===== src/evaluation.py =====
# I2 — implementar según EXPERIMENTO.md; sin ejecución de holdout en seed.
def make_split(images_df, config):
    raise NotImplementedError("C01 pendiente: split por titular")
def choose_threshold(scored_df, score_col, config):
    raise NotImplementedError("C01 pendiente: calibración")
def evaluate_scores(scored_df, score_col, threshold):
    raise NotImplementedError("C01 pendiente: evaluación")

# ===== src/web_app.py =====
# I3: local fixture. Do not open model, results, capture or catalogue paths.
def create_app(config, capture_root, model_path, results_dir, *, reference_catalog=None):
    import io
    import re
    from pathlib import Path

    from flask import Flask, jsonify, render_template, request
    from PIL import Image
    from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

    resources = Path(__file__).resolve().parent / "web"
    if not resources.is_dir():  # Direct imports of the source fragment.
        resources = resources.parent.parent / "web"
    app = Flask(__name__, template_folder=str(resources / "templates"),
                static_folder=str(resources / "static"))
    max_bytes = config["max_upload_bytes"]
    max_pixels = config["max_image_pixels"]
    required_refs = config["references_per_writer"]
    app.config.update(MAX_CONTENT_LENGTH=max_bytes + 64 * 1024,
                      MAX_FORM_MEMORY_SIZE=64 * 1024, MAX_FORM_PARTS=8,
                      TRUSTED_HOSTS=["127.0.0.1", "localhost"])

    pages = (
        ("home", "/", "Inicio"), ("verify", "/verify", "Verificar"),
        ("capture", "/capture", "Registrar"), ("imitate", "/imitate", "Captura de imitación"),
        ("dashboard", "/dashboard", "Resultados"),
    )
    fixture_owners = {"fixture-demo": required_refs, "fixture-empty": 0}

    def page(active, title):
        return render_template("fixture.html", active=active, title=title, pages=pages,
                               required_refs=required_refs, max_bytes=max_bytes)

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
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(BadRequest)
    def bad_request(_):
        return error(400, "invalid_request", "Solicitud inválida.")

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_):
        return error(413, "upload_too_large", "La imagen o la solicitud supera el tamaño permitido.")

    def read_image(formats):
        files = request.files.getlist("image")
        if len(files) != 1 or set(request.files) != {"image"}:
            return error(400, "missing_image", "Adjunta una sola imagen o dibuja un trazo.")
        payload = files[0].stream.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise RequestEntityTooLarge()
        try:
            with Image.open(io.BytesIO(payload), formats=formats) as image:
                if image.width * image.height > max_pixels or getattr(image, "is_animated", False):
                    raise ValueError()
                if image.format == "PNG":
                    # Decoding can succeed without the required, empty IEND chunk.
                    if not payload.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
                        raise ValueError()
                    image.verify()
            # Pillow requires a fresh open after structural verification.
            with Image.open(io.BytesIO(payload), formats=formats) as image:
                rgba = image.convert("RGBA")
                white = Image.new("RGBA", rgba.size, "white")
                low, high = Image.alpha_composite(white, rgba).convert("L").getextrema()
                if low == high or low >= 250:
                    raise ValueError()
        except (OSError, ValueError, EOFError, SyntaxError, Image.DecompressionBombError):
            allowed = "PNG" if len(formats) == 1 else "PNG/JPG"
            return error(422, "invalid_image", f"Usa una imagen {allowed} válida, con trazo visible y dentro del límite de píxeles.")
        return None

    @app.before_request
    def upload_origin():
        if request.endpoint not in {"verify_fixture", "capture_fixture"}:
            return None
        origin = request.headers.get("Origin")
        if (origin is not None and origin != request.host_url.rstrip("/")) or (
            request.headers.get("Sec-Fetch-Site") == "cross-site"
        ):
            return error(400, "invalid_origin", "Abre la aplicación local para enviar una imagen.")
        if request.mimetype != "multipart/form-data":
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
        image_error = read_image(("PNG", "JPEG"))
        if image_error:
            return image_error
        if fixture_owners.get(request.form["owner_id"], 0) < required_refs:
            return error(422, "insufficient_references", f"Se requieren {required_refs} referencias del titular declarado.")
        return error(503, "model_unavailable", "Imagen validada. Modelo pendiente: no se emitió una decisión.")

    @app.post("/api/captures")
    def capture_fixture():
        required = {"owner_id", "actor_id", "type", "consent"}
        values = request.form
        if (not exact_fields(required | {"owner_name"}, required)
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", values["owner_id"])
                or values["owner_id"] != values["actor_id"]
                or values["type"] != "Genuina" or values["consent"] != "true"
                or values.get("owner_name")):
            return error(400, "invalid_fields", "Usa un alias de prueba válido, sin nombre real, y confirma el consentimiento.")
        image_error = read_image(("PNG",))
        if image_error:
            return image_error
        return error(503, "capture_pending", "Captura validada. El guardado y la sincronización no están habilitados en este fixture.")

    return app

# ===== src/cli.py =====
# I3 — CLI único. No activar servidor ni leer datos al importar.
import argparse
import json
from pathlib import Path

def cli_main(argv=None):
    parser = argparse.ArgumentParser(description="SignaVerify")
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parent / "contracts" / "config.json")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="auditoría CEDAR (A01 pendiente)")
    audit.add_argument("--dataset-root", required=True, type=Path)
    audit.add_argument("--out", required=True, type=Path)
    serve = sub.add_parser("serve", help="web local en modo fixture, sin inferencia")
    serve.add_argument("--capture-root", required=True, type=Path, help="ruta reservada; el fixture no escribe")
    serve.add_argument("--model", required=True, type=Path, help="ruta reservada; el fixture no lee el modelo")
    serve.add_argument("--results", required=True, type=Path, help="ruta reservada; el fixture no lee métricas")
    args = parser.parse_args(argv)
    with args.config.open(encoding="utf-8") as f:
        config = json.load(f)
    if args.command == "serve":
        app = create_app(config, args.capture_root, args.model, args.results)
        app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
        return 0
    parser.exit(2, f"BOOTSTRAP: {args.command} todavía no implementado. Consulta Kanban.\n")

if __name__ == "__main__":
    raise SystemExit(cli_main())
