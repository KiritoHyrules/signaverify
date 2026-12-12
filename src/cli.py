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
