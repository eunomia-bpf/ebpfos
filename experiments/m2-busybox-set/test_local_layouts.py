"""Nominal debug aggregates do not imply actual storage or pointer authority."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import importlib.util
ROOT=Path(__file__).resolve().parents[2]
TOOL=ROOT/'.build/m2-idiom-census/local-layouts'
SOURCE=ROOT/'tools/componentizer/idioms/local-layout-fixture.c'
spec=importlib.util.spec_from_file_location('local_report',Path(__file__).with_name('local-layouts.py'))
report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)


class Locals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.work=Path(cls.temp.name)
        subprocess.run(['clang-18','-target','bpf','-O0','-g','-emit-llvm','-c',SOURCE,'-o',cls.work/'source.bc'],check=True)
        subprocess.run(['clang-18','-target','bpf','-O0','-g','-c',SOURCE,'-o',cls.work/'source.o'],check=True)
        cls.before=(cls.work/'source.bc').read_bytes()
        subprocess.run([TOOL,cls.work/'source.bc',cls.work/'source.o',cls.work/'locals.json'],check=True)
        cls.data=json.loads((cls.work/'locals.json').read_text())
        cls.functions={row['function']:row['locals'] for row in cls.data['functions']}
        subprocess.run(['cc','-O2','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
            ROOT/'tools/componentizer/idioms/local-layout-btf-control.c',
            '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
            '-lelf','-lz','-lzstd','-o',cls.work/'btf-control'],check=True)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_equal_geometry_keeps_distinct_source_tags(self):
        alpha=self.functions['local_alpha'][0];beta=self.functions['local_beta'][0]
        self.assertTrue(alpha['mapped']);self.assertTrue(beta['mapped'])
        self.assertNotEqual(alpha['matching_btf_records'],beta['matching_btf_records'])

    def test_nested_qualified_array_and_recursive_pointer_members(self):
        for name in ['local_nested','local_qualified','local_linked','local_array','local_union']:
            self.assertTrue(self.functions[name][0]['mapped'],name)
        self.assertTrue(self.functions['local_array'][0]['array_element'])

    def test_unsupported_layouts_stay_unknown(self):
        for name in ['local_bits','local_enum','local_matrix']:
            self.assertFalse(self.functions[name][0]['mapped'],name)

    def test_pointer_variables_are_not_pointee_layout_users(self):
        self.assertNotIn('pointer_only',self.functions)
        self.assertGreater(self.data['excluded_pointer_variables'],0)

    def test_input_and_total_accounting(self):
        self.assertEqual(self.before,(self.work/'source.bc').read_bytes())
        self.assertEqual(self.data['aggregate_variables'],self.data['mapped_variables']+self.data['unresolved_variables'])

    def test_ambiguous_and_wrong_offset_records_are_not_selected(self):
        for mode,expected in [('duplicate',2),('wrong-offset',0)]:
            subprocess.run([self.work/'btf-control',self.work/'source.o',mode,self.work/'control.btf'],check=True)
            subprocess.run([TOOL,self.work/'source.bc',self.work/'control.btf',self.work/'control.json'],check=True)
            rows=json.loads((self.work/'control.json').read_text())['functions']
            item=next(r for r in rows if r['function']=='local_alpha')['locals'][0]
            self.assertFalse(item['mapped'])
            self.assertEqual(len(item['matching_btf_records']),expected)

    def test_scalarized_debug_value_is_only_a_potential_user(self):
        subprocess.run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',SOURCE,'-o',self.work/'optimized.bc'],check=True)
        subprocess.run([TOOL,self.work/'optimized.bc',self.work/'source.o',self.work/'optimized.json'],check=True)
        rows=json.loads((self.work/'optimized.json').read_text())['functions']
        item=next(r for r in rows if r['function']=='scalarized')['locals'][0]
        self.assertTrue(item['mapped'])
        self.assertIn('value',item['debug_forms'])


class JoinedUsers(unittest.TestCase):
    def inputs(self):
        census={'aggregate_variables':3,'mapped_variables':2,'unresolved_variables':1,
            'excluded_pointer_variables':1,'functions':[
                {'function':'new_local','locals':[{'mapped':True,'matching_btf_records':[2]}]},
                {'function':'old_user','locals':[{'mapped':True,'matching_btf_records':[2]}]},
                {'function':'unknown','locals':[{'mapped':False,'matching_btf_records':[2,3]}]}]}
        partition={'btf_layout_users':{'layouts':[{'btf_record':2,'readers':['old_user'],'writers':[],'addresses':[]}]},
            'btf_embedding_updates':{'records':[
                {'btf_record':1,'name':'struct child','containing_layouts':[2],'required_known_users':['old_user']},
                {'btf_record':2,'name':'struct parent','containing_layouts':[],'required_known_users':['old_user']},
                {'btf_record':3,'name':'struct unrelated','containing_layouts':[],'required_known_users':[]}]}}
        return census,partition

    def test_enclosing_locals_add_drain_users_but_not_unrelated_or_unknown(self):
        data=report.join(*self.inputs());rows={r['btf_record']:r for r in data['layouts']}
        self.assertEqual(rows[1]['additional_required_functions'],['new_local'])
        self.assertEqual(rows[1]['local_functions'],[])
        self.assertEqual(rows[2]['additional_direct_functions'],['new_local'])
        self.assertNotIn(3,rows)
        self.assertEqual(data['additional_direct_pairs'],1)
        self.assertEqual(data['additional_required_pairs'],2)
        self.assertEqual(data['additional_required_function_count'],1)

    def test_mapped_ambiguous_or_foreign_records_are_refused(self):
        for ids in ([2,3],[99]):
            census,partition=self.inputs();census['functions'][0]['locals'][0]['matching_btf_records']=ids
            with self.assertRaises(ValueError):report.join(census,partition)


if __name__=='__main__':unittest.main()
