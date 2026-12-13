"""Smoke test en memoria de las celdas Fases 0-3 del notebook en modo SYNTHETIC_FIXTURE."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[2]
NB = json.loads((ROOT / "notebooks" / "G4_CRISP_MLQ.ipynb").read_text(encoding="utf-8"))
C01_REV = "fefb5e57fa99ae84144361fe12baf62542b2c2d8"


def main():
    code_cells = ["".join(c["source"]) for c in NB["cells"] if c["cell_type"] == "code"]
    # Cells 0, 1, 2, 3 correspond to Phases 0, 1, 2, 3; cell 4 is Phase 4 guard.
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo_tmp = tmp_path / "repo"
        repo_tmp.mkdir()
        (repo_tmp / "contracts").mkdir()
        shutil.copy2(ROOT / "contracts" / "config.json", repo_tmp / "contracts" / "config.json")

        # Assemble temp main.py using C01 evaluation.py from commit fefb5e57
        eval_src = subprocess.check_output(
            ["git", "show", f"{C01_REV}:src/evaluation.py"],
            cwd=str(ROOT),
            text=True,
            encoding="utf-8",
        )
        main_src = (ROOT / "main.py").read_text(encoding="utf-8")
        stub_eval = (ROOT / "src" / "evaluation.py").read_text(encoding="utf-8").strip()
        assert stub_eval in main_src
        (repo_tmp / "main.py").write_text(
            main_src.replace(stub_eval, eval_src.strip()), encoding="utf-8", newline="\n"
        )

        # Patch only the path/mode constants in cell 0 for this temp smoke run
        c0 = (
            code_cells[0]
            .replace("REPO = Path('/content/signaverify')", f"REPO = Path(r'{repo_tmp}')")
            .replace("OUT = Path('/content/g4_run')", f"OUT = Path(r'{tmp_path / 'out'}')")
            .replace("FROZEN = Path('/content/g4_frozen')", f"FROZEN = Path(r'{tmp_path / 'frozen'}')")
            .replace("DATA_MODE = 'REAL_CEDAR'", "DATA_MODE = 'SYNTHETIC_FIXTURE'")
        )

        ns = {"display": lambda *a, **k: None}
        for idx, src in enumerate([c0, code_cells[1], code_cells[2], code_cells[3]]):
            exec(compile(src, f"cell_{idx}", "exec"), ns)

        # Verify Phase 4 hard guard blocks test when RUN_FINAL=False
        blocked = False
        try:
            exec(compile(code_cells[4], "cell_4", "exec"), ns)
        except RuntimeError as exc:
            blocked = "TEST BLOQUEADO" in str(exc)
        assert blocked, "El guard de Fase 4 no bloqueo la ejecucion de test"
        print(
            "SMOKE C02 PASS:",
            f"val_metrics_keys={list(ns['val_metrics'].keys())}",
            f"parity_err={ns['parity_err']:.2e}",
            f"guard_test_blocked={blocked}",
        )


if __name__ == "__main__":
    main()
