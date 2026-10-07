#!/usr/bin/env python3
"""Exercise original IR inventory and prove the read-only pass preserves it."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / '.build/m2-idiom-census/structure.so'
FIXTURE = ROOT / 'tools/componentizer/idioms/structure-fixture.ll'


class Structure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        out = Path(cls.temp.name)
        base = out / 'base.ll'; after = out / 'after.ll'
        subprocess.run(['opt-18', '-S', str(FIXTURE), '-o', str(base)], check=True)
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(PLUGIN),
                        '-passes=ebpfos-structure-census', '-S', str(FIXTURE),
                        '-o', str(after)], check=True,
                       env={**os.environ, 'EBPFOS_STRUCTURE_OUT': str(out/'structure.json')})
        cls.before, cls.after = base.read_bytes(), after.read_bytes()
        cls.data = json.loads((out/'structure.json').read_text())
        cls.functions = {f['function']: f for f in cls.data['functions']}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_read_only(self):
        self.assertEqual(self.before, self.after)

    def test_type_folding_keeps_declared_member_and_alias(self):
        table = self.data['interfaces'][0]
        self.assertEqual(table['ir_type'], 'struct.folded')
        self.assertEqual(table['source_type'], 'real_operations')
        self.assertEqual(table['file'], 'fs/fixture.c')
        self.assertEqual(table['entries'], ['leaf', 'writer'])
        self.assertEqual(table['members'], [
            {'index': 0, 'field': 'read', 'entries': ['leaf']},
            {'index': 1, 'field': 'write', 'entries': ['writer']}])

    def test_kernel_and_global_writes_exclude_stack(self):
        self.assertEqual(self.functions['writer']['written_fields'],
                         ['global:counter', 'struct.state[0,1,]'])
        self.assertEqual(self.functions['stack_only']['written_fields'], [])
        self.assertEqual(self.functions['stack_only']['unresolved_write_sites'], 0)
        self.assertEqual(self.functions['caller']['unresolved_write_sites'], 1)

    def test_compilation_unit_and_global_base_are_separate(self):
        writer = self.functions['writer']
        self.assertEqual(writer['unit_file'], 'fs/fixture.c')
        self.assertEqual(writer['written_globals'], ['counter'])
        self.assertEqual(writer['ir_instructions'], 4)

    def test_references_stop_at_object(self):
        self.assertEqual(self.functions['caller']['referenced_globals'], ['ops'])
        self.assertEqual(self.functions['writer']['referenced_globals'], ['counter'])
        self.assertTrue(self.functions['leaf']['address_taken'])


if __name__ == '__main__':
    unittest.main()
