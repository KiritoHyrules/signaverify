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
# I3 — implementar Flask, Canvas, persistencia y dashboard.
def create_app(config, capture_root, model_path, results_dir):
    raise NotImplementedError("B01 pendiente: aplicación web")

# ===== src/cli.py =====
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
