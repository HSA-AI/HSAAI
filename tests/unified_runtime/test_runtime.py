import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from unified_runtime.runtime import Runtime, RuntimeUnavailable
from unified_runtime.registry import COMPONENTS

class TestRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=Runtime(os.environ['HSAAI_UNIFIED_BUNDLE'])
    def test_all_eleven(self):
        qs=['إجازة','دعم فني','تحليل الميزانية','تقييم الموردين','مراجعة عقد','متابعة المخزون','البحث عن وثيقة','تحليل مؤشرات الأداء','مرحبا','تحليل الميزانية ومراجعة عقد','سياسة الإجازات']
        for c,q in zip(COMPONENTS,qs):
            with self.subTest(component=c):
                out=self.r.infer(c,q,demo=c=='KNOW-Pulse')
                if c=='KNOW-Pulse': self.assertFalse(out['generated']); self.assertTrue(out['results']); self.assertTrue(all(x['source_type']=='synthetic_reference' for x in out['results']))
                elif c=='Intent': self.assertFalse(out['dispatch_allowed']); self.assertEqual(set(out['agents']),{'fin','legal'})
                elif c=='Dialogue': self.assertFalse(out['execute']); self.assertTrue(out['answer'])
                else: self.assertFalse(out['execute']); self.assertIn('confidence',out)
    def test_multi(self):
        out=self.r.plan('تحليل الميزانية ومراجعة عقد',allowed_agents={'finance','legal'},demo=True)
        self.assertEqual({s['agent'] for s in out['suggestions']},{'finance','legal'}); self.assertFalse(out['executed']); self.assertFalse(out['dispatch_allowed']); self.assertIsNotNone(out['synthetic_evidence'])
    def test_denied_not_invoked(self):
        with patch.object(self.r,'infer',wraps=self.r.infer) as call:
            out=self.r.plan('تحليل الميزانية ومراجعة عقد',allowed_agents={'finance'})
        self.assertEqual(out['denied_count'],1); self.assertEqual([x['agent'] for x in out['suggestions']],['finance']); self.assertNotIn('LEGAL',[c.args[0] for c in call.call_args_list]); self.assertIsNone(out['synthetic_evidence'])
    def test_demo_guard(self):
        with self.assertRaises(ValueError): self.r.infer('KNOW-Pulse','سياسة الإجازات')
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bundle.zip'; p.write_bytes(b'bad')
            with self.assertRaises(RuntimeUnavailable): Runtime(p)
    def test_invalid_component(self):
        with self.assertRaises(ValueError): self.r.infer('../x','q')
    def test_empty_input(self):
        with self.assertRaises(ValueError): self.r.infer('Intent',' ')
    def test_unknown(self):
        out=self.r.plan('zzzxxyyqqq',allowed_agents={'hr'})
        self.assertFalse(out['dispatch_allowed']); self.assertEqual(out['suggestions'],[])
