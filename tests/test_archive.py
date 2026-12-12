import tempfile,unittest,zipfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ops.prepare_archive import extract
class ArchiveTests(unittest.TestCase):
    def test_safe_extract(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);z=p/'fixture.zip'
            with zipfile.ZipFile(z,'w') as f:f.writestr('folder/test.txt','fixture')
            extract(z,p/'out');self.assertEqual((p/'out/folder/test.txt').read_text(),'fixture')
            with self.assertRaises(ValueError):extract(z,p/'out')
    def test_unsafe_extract(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);z=p/'fixture.zip'
            with zipfile.ZipFile(z,'w') as f:f.writestr('../escape.txt','fixture')
            with self.assertRaises(ValueError):extract(z,p/'out')
            self.assertFalse((p/'out').exists());self.assertFalse((p/'escape.txt').exists())
