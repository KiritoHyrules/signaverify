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
