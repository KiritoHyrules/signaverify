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
    serve = sub.add_parser("serve", help="capturas experimentales locales y verificación sin inferencia")
    serve.add_argument("--capture-root", required=True, type=Path, help="directorio privado para Proyecto_Firmas")
    serve.add_argument("--model", required=True, type=Path, help="ruta reservada; el fixture no lee el modelo")
    serve.add_argument("--results", required=True, type=Path, help="directorio de artefactos agregados de un solo run")
    serve.add_argument("--approved-results-manifest-sha256",
                       help="SHA-256 del manifiesto confirmado por I2; no necesario para el fixture")
    args = parser.parse_args(argv)
    with args.config.open(encoding="utf-8") as f:
        config = json.load(f)
    if args.command == "serve":
        import logging

        # Do not print aliases or reference IDs from local API request URLs.
        logging.getLogger("werkzeug").setLevel(logging.WARNING)
        app = create_app(config, args.capture_root, args.model, args.results,
                         approved_results_manifest_sha256=args.approved_results_manifest_sha256)
        app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
        return 0
    parser.exit(2, f"BOOTSTRAP: {args.command} todavía no implementado. Consulta Kanban.\n")

if __name__ == "__main__":
    raise SystemExit(cli_main())
