import unittest
import tempfile
import shutil
from pathlib import Path
from adapter import check_component, safe_plan, load_fixtures, resolve_bundle, HERE

class AdapterTests(unittest.TestCase):
    def test_fixtures(self):
        c,d,i=load_fixtures(HERE/'fixtures'); self.assertEqual((len(c),len(d),len(i)),(20,12,11))
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'fixtures'; shutil.copytree(HERE/'fixtures',p); (p/'cases.json').write_text('[]')
            with self.assertRaises(ValueError): load_fixtures(p)
    def test_dialogue(self):
        check_component('Dialogue',{'answer':'hello','execute':False})
        with self.assertRaises(ValueError): check_component('Dialogue',{'answer':'hello','execute':True})
    def test_intent(self):
        check_component('Intent',{'agents':['fin','legal'],'dispatch_allowed':False})
        with self.assertRaises(ValueError): check_component('Intent',{'agents':['fin'],'dispatch_allowed':False})
    def test_confidence(self):
        check_component('HR',{'confidence':.5,'execute':False})
        for v in (float('nan'),1.5,True):
            with self.assertRaises(ValueError): check_component('HR',{'confidence':v,'execute':False})
    def test_plan(self):
        safe_plan({'executed':False,'dispatch_allowed':False,'requires_authorization':True})
        with self.assertRaises(ValueError): safe_plan({'executed':True,'dispatch_allowed':False,'requires_authorization':True})
    def test_bundle_reject(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.zip';p.write_bytes(b'bad')
            with self.assertRaises(ValueError): resolve_bundle(Path(t),p)
if __name__=='__main__': unittest.main(verbosity=2)
