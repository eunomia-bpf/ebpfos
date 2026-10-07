"""Source BTF prevents folded LLVM types from conflating field declarations."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'tools/componentizer/idioms'
TOOL=ROOT/'.build/m2-idiom-census/field-census'


class Fields(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(); cls.work=Path(cls.temp.name)
        cls.ir=HERE/'field-census-fixture.ll'; cls.before=cls.ir.read_bytes()
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',HERE/'field-census-fixture.c',
                        '-o',cls.work/'source.o'],check=True)
        subprocess.run([TOOL,cls.ir,cls.work/'source.o',cls.work/'fields.json'],check=True)
        cls.data=json.loads((cls.work/'fields.json').read_text())
        cls.functions={r['function']:r for r in cls.data['functions']}

    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()

    def test_folded_ir_types_get_distinct_btf_members(self):
        a=self.functions['alpha_writer']['fields'][0]
        b=self.functions['beta_writer']['fields'][0]
        self.assertEqual(a['name'],'struct alpha.alpha')
        self.assertEqual(b['name'],'struct beta.beta')
        self.assertNotEqual(a['identity'],b['identity'])

    def test_nested_and_global_views_identify_same_declared_member(self):
        a=self.functions['alpha_writer']['fields'][0]
        for name in ['nested_writer','global_writer','atomic_writer']:
            self.assertEqual(self.functions[name]['fields'],[a])

    def test_ambiguous_source_forms_remain_unresolved(self):
        for name in ['dynamic_writer','spanning_writer','union_writer','bit_writer','mismatch_writer']:
            r=self.functions[name]
            self.assertEqual(r['fields'],[])
            self.assertEqual(sum(r['unresolved'].values()),1)

    def test_stack_and_site_accounting_are_explicit(self):
        self.assertEqual(self.functions['stack_only']['stack_sites'],1)
        self.assertEqual(self.data['write_sites'],self.data['mapped_sites']+
                         self.data['stack_sites']+self.data['unresolved_sites'])

    def test_original_ir_unchanged(self): self.assertEqual(self.before,self.ir.read_bytes())


if __name__=='__main__': unittest.main()
