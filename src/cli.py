# I3 — CLI único. No activar servidor ni leer datos al importar.
import argparse
import json
from pathlib import Path

def cli_main(argv=None):
    parser = argparse.ArgumentParser(description="SignaVerify (semilla; implementación pendiente)")
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parent / "contracts" / "config.json")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="auditoría CEDAR (A01 pendiente)")
    audit.add_argument("--dataset-root", required=True, type=Path)
    audit.add_argument("--out", required=True, type=Path)
    serve = sub.add_parser("serve", help="web local (B01 pendiente)")
    serve.add_argument("--capture-root", required=True, type=Path)
    serve.add_argument("--model", required=True, type=Path)
    serve.add_argument("--results", required=True, type=Path)
    args = parser.parse_args(argv)
    with args.config.open(encoding="utf-8") as f:
        config = json.load(f)
    # No producir archivos ficticios. Reemplazar con implementación real en tarjeta B01 (serve) / R00 (audit y entrega).
    parser.exit(2, f"BOOTSTRAP: {args.command} todavía no implementado. Consulta Kanban.\n")

if __name__ == "__main__":
    raise SystemExit(cli_main())
