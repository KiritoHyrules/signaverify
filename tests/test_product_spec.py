"""Checks of documented seed consistency only, not UX behavior."""
import json
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ProductSpecTests(unittest.TestCase):
    def test_product_reading(self):
        for path in ('AGENTS.md','PROJECT_SPEC.md','PROMPT_BOOTSTRAP.md','prompts/I1_CODEX.md','prompts/I2_ANTIGRAVITY.md','web/README.md'):
            self.assertIn('PRODUCT_BLUEPRINT.md',(ROOT/path).read_text(encoding='utf-8'),path)
        contract=(ROOT/'contracts/COMMON.md').read_text(encoding='utf-8')
        self.assertIn('## C09',contract)
        blueprint=(ROOT/'docs/PRODUCT_BLUEPRINT.md').read_text(encoding='utf-8')
        for route in ('/','/verify','/capture','/imitate','/dashboard'):
            self.assertIn('| '+route+' |',blueprint)
    def test_ux_acceptance(self):
        cards=json.loads((ROOT/'ops/issues.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cards),19)
        acceptance=' '.join(c['acceptance'] for c in cards)
        for n in range(1,10):
            self.assertIn(f'UX{n:02}',acceptance)
if __name__=='__main__': unittest.main()
