import json, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class SeedTests(unittest.TestCase):
    def test_cli_help(self):
        p=subprocess.run([sys.executable,str(ROOT/'main.py'),'--help'],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertIn('audit',p.stdout);self.assertIn('serve',p.stdout)
    def test_build(self):
        subprocess.run([sys.executable,str(ROOT/'ops/build_main.py'),'--check'],check=True)
    def test_seed(self):
        subprocess.run([sys.executable,str(ROOT/'ops/check_seed.py')],check=True)
    def test_contract_fixture(self):
        f=json.loads((ROOT/'tests/fixtures/metrics_example.json').read_text(encoding='utf-8'))
        m=f['models']['baseline'];tp,tn,fp,fn=(m[k] for k in ['tp','tn','fp','fn'])
        self.assertEqual(tp+tn+fp+fn,m['n']);self.assertAlmostEqual(m['far'],fp/(fp+tn));self.assertAlmostEqual(m['frr'],fn/(fn+tp));self.assertAlmostEqual(m['f1'],2*tp/(2*tp+fp+fn));self.assertAlmostEqual(m['accuracy'],(tp+tn)/m['n']);self.assertAlmostEqual(m['precision'],tp/(tp+fp));self.assertAlmostEqual(m['recall'],tp/(tp+fn))
    def test_seed_stubs_fail(self):
        sys.path.insert(0,str(ROOT))
        import main
        # Remove/replace this test when A01 is implemented; do not require stubs at release.
        with self.assertRaises(NotImplementedError):main.audit_dataset('not_a_dataset',{})
if __name__=='__main__': unittest.main()
