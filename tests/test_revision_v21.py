"""Controles estáticos de la revisión; no acreditan ejecución de Colab."""
import ast
import json
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class RevisionTests(unittest.TestCase):
    def test_final_notebook_does_not_refit(self):
        nb=json.loads((ROOT/'notebooks/G4_CRISP_MLQ.ipynb').read_text(encoding='utf-8'))
        source='\n'.join(''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code')
        # Seed structure: all direct fit/calibration calls must occur in else of RUN_FINAL.
        tree=ast.parse(source)
        def calls(nodes):
            return [n for root in nodes for n in ast.walk(root) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in {'fit_model','choose_threshold'}]
        all_calls=calls(tree.body)
        dev_calls=[]
        for node in tree.body:
            if isinstance(node,ast.If) and isinstance(node.test,ast.Name) and node.test.id=='RUN_FINAL':
                self.assertFalse(calls(node.body))
                dev_calls.extend(calls(node.orelse))
        self.assertEqual({id(x) for x in all_calls},{id(x) for x in dev_calls})
    def test_guide_and_card_parity(self):
        for f in ['docs/GUIA_ANTIGRAVITY.md','prompts/I1_CODEX.md','prompts/I2_ANTIGRAVITY.md','docs/AUDITORIA_V2_1.md']:
            self.assertTrue((ROOT/f).is_file(),f)
        cards=json.loads((ROOT/'ops/issues.json').read_text(encoding='utf-8'))
        md=(ROOT/'KANBAN.md').read_text(encoding='utf-8')
        for c in cards:
            self.assertIn(c['scope'],md,c['id'])
            self.assertIn(c['acceptance'],md,c['id'])
        self.assertIn('delivery/',(ROOT/'.gitignore').read_text())
if __name__=='__main__':unittest.main()
