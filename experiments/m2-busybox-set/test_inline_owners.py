#!/usr/bin/env python3
"""Controls for observed owner attribution, omissions and static-name collision."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

LANE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('inline_owners', LANE/'inline-owners.py')
report = importlib.util.module_from_spec(spec); spec.loader.exec_module(report)


class InlineOwners(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.raw = Path(cls.temp.name)
        fixture = report.ROOT/'tools/componentizer/idioms/inline-owners-fixture.ll'
        with (cls.raw/'build.log').open('w') as log:
            subprocess.run(report.build(), stdout=log, stderr=subprocess.STDOUT, check=True)
        subprocess.run(['opt-18', '-S', str(fixture), '-o', str(cls.raw/'before.ll')], check=True)
        subprocess.run(['opt-18', '-load-pass-plugin='+str(report.PLUGIN),
            '-passes=ebpfos-inline-owner-census', '-S', str(fixture),
            '-o', str(cls.raw/'after.ll')], check=True,
            env={**os.environ,'EBPFOS_INLINE_OWNERS_OUT':str(cls.raw/'scopes.json')})
        cls.data = json.loads((cls.raw/'scopes.json').read_text())
        cls.functions = {r['function']:r for r in cls.data['functions']}

    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()

    def test_read_only(self):
        self.assertEqual((self.raw/'before.ll').read_bytes(), (self.raw/'after.ll').read_bytes())

    def test_nested_and_recursive_scope_counts_once_per_instruction(self):
        first = next(r for r in self.data['sources'] if r['scope_definition_functions'])
        self.assertEqual(first['scope_definition_functions'], ['same'])
        self.assertEqual(first['owners'], [{'function':'owner_a','instructions':3,
                                         'min_depth':1,'max_depth':2}])
        nested = next(r for r in self.data['sources'] if r['name']=='nested')
        self.assertEqual(nested['owners'], [{'function':'owner_a','instructions':1,
                                           'min_depth':2,'max_depth':2}])

    def test_static_name_collision_never_inherits_another_definition(self):
        same = [r for r in self.data['sources'] if r['name']=='same']
        self.assertEqual(len(same), 2)
        self.assertNotEqual(same[0]['id'], same[1]['id'])
        second = next(r for r in same if r['file']=='/kernel/b.c')
        self.assertEqual(second['scope_definition_functions'], [])
        self.assertEqual([r['function'] for r in second['owners']], ['owner_b'])

    def test_debug_only_records_not_surviving_code(self):
        self.assertNotIn('debug_only', {r['name'] for r in self.data['sources']})
        self.assertEqual(self.data['instructions'], 7)
        self.assertEqual(self.data['with_inline_chain'], 4)

    def test_missing_scopes_reported_without_guessing_owners(self):
        self.assertEqual(self.data['without_location'], 1)
        self.assertEqual(self.functions['owner_b']['without_location'], 1)
        self.assertEqual(self.data['outer_scope_mismatch'], 0)

    def test_stripped_metadata_never_infers_inline_absence_or_named_definition(self):
        subprocess.run(['opt-18','-passes=strip','-o',str(self.raw/'stripped.bc'),
                        str(self.raw/'before.ll')],check=True)
        subprocess.run(['opt-18','-load-pass-plugin='+str(report.PLUGIN),
            '-passes=ebpfos-inline-owner-census','-disable-output',str(self.raw/'stripped.bc')],
            check=True,env={**os.environ,'EBPFOS_INLINE_OWNERS_OUT':str(self.raw/'stripped.json')})
        stripped=json.loads((self.raw/'stripped.json').read_text())
        self.assertEqual(stripped['sources'],[])
        self.assertEqual(stripped['without_location'],7)
        self.assertIn('never a complete owner',stripped['scope'])

    def test_groups_join_by_containing_function_and_keep_source_identities(self):
        joined = report.join(self.data, {'functions':[
            {'function':'owner_a','unit_file':'a.c'},
            {'function':'owner_b','unit_file':'b.c'}]})
        self.assertEqual(joined['known_owner_functions'], 2)
        self.assertEqual(joined['source_owner_pairs'], 3)
        self.assertEqual(joined['sources_without_same_scope_definition'], 2)
        self.assertEqual(joined['repeated_display_names'], ['same'])
        self.assertEqual(joined['unmapped_owners'], [])
        self.assertIn('never a complete update set', report.markdown(joined, self.raw))


if __name__ == '__main__': unittest.main()
