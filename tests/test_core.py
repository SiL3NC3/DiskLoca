import tempfile,unittest
from pathlib import Path
from diskloca.core import scan,Catalog
class CoreTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'root'; root.mkdir(); (root/'Ä.txt').write_text('hello'); (root/'dir').mkdir(); target=Path(t)/'a.dlc'
            self.assertEqual(scan([root],target)[0],2)
            with Catalog(target) as c:
                self.assertEqual(c.count,2); self.assertEqual(list(c.search('ä.TXT'))[0][1],5)
            old=target.read_bytes()
            with self.assertRaises(InterruptedError): scan([root],target,cancelled=lambda:True)
            self.assertEqual(target.read_bytes(),old)
