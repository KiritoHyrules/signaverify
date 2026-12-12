"""Ensamblador determinista; no importa ni ejecuta fragmentos."""
import argparse
import ast
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
FRAGMENTS = ["engine.py", "evaluation.py", "web_app.py", "cli.py"]

def render():
    seen = set()
    blocks = ['"""SignaVerify: archivo generado; editar src/, no main.py."""\n']
    for file in FRAGMENTS:
        text = (ROOT / "src" / file).read_text(encoding="utf-8")
        tree = ast.parse(text, filename=file)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.level or (node.module or "").split(".")[0] in {"src","main","engine","evaluation","web_app","cli","__future__"}):
                raise ValueError(f"Import prohibido en {file}: {ast.unparse(node)}")
            if isinstance(node, ast.Import) and any(x.name.split(".")[0] in {"src","main","engine","evaluation","web_app","cli"} for x in node.names):
                raise ValueError(f"Import propio prohibido en {file}")
        for node in tree.body:
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                if node.name in seen: raise ValueError(f"Nombre duplicado: {node.name}")
                seen.add(node.name)
            if isinstance(node,ast.If) and "__name__" in ast.unparse(node.test) and file != "cli.py":
                raise ValueError(f"Guard CLI fuera de cli.py: {file}")
        blocks.append(f"\n# ===== src/{file} =====\n"+text.rstrip()+"\n")
    result="".join(blocks)
    compile(result,"main.py","exec")
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");a=p.parse_args()
    result=render();dest=ROOT/"main.py"
    if a.check:
        if not dest.exists() or dest.read_text(encoding="utf-8") != result:
            raise SystemExit("main.py desactualizado: ejecutar ops/build_main.py")
        print("OK main.py reproducible")
    else:
        dest.write_text(result,encoding="utf-8",newline="\n")
        print("Generado main.py")
if __name__=="__main__": main()
