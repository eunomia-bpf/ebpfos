#!/usr/bin/env python3
"""Real C++ KOperation data emission through the unified build path."""
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import test_unified as fixtures
import unified_cohort as pipeline

ROOT = fixtures.ROOT
LIFTER = Path(os.environ.get('UNIFIED_KOP_PLUGIN', fixtures.LOWERING / 'lifter.so'))
LOWERING = Path(os.environ.get('UNIFIED_KOP_LOWERING', fixtures.LOWERING))


class KoperationTest(unittest.TestCase):
    setUp = fixtures.PipelineTest.setUp
    tearDown = fixtures.PipelineTest.tearDown

    def test_data_emission_and_authoritative_ids_reach_build(self):
        table = self.work / 'table.tsv'
        table.write_text('')
        ids = self.work / 'ids.tsv'
        ids.write_text('rdtsc\t29739\n')
        cfg = {**self.cfg, 'kop_ids': str(ids),
               'env': {'P_X86_TABLE': str(table), 'P_X86_KOP_CLWB_BTF_ID': '999999'},
               'lowering': {'lifter': str(LIFTER),
                            **{name: str(LOWERING / (name + '.so'))
                               for name in ('sections', 'machine')}}}
        with patch.dict(os.environ, {'P_X86_KOP_RDSEED64_BTF_ID': '999999',
                                     'P_X86_KOP_CANDIDATES': str(self.work / 'absent.json')}):
            self.assertEqual(pipeline.compiler_environment({})['P_X86_KOP_RDSEED64_BTF_ID'],
                             '999999')
            env = pipeline.compiler_environment(cfg)
            self.assertEqual(env['P_X86_KOP_RDTSC_BTF_ID'], '29739')
            self.assertNotIn('P_X86_KOP_RDSEED64_BTF_ID', env)
            self.assertNotIn('P_X86_KOP_CLWB_BTF_ID', env)
            pipeline.build(cfg, self.work, self.out)
        rows = pipeline.table(self.out / 'build.tsv')
        self.assertEqual([row['stage'] for row in rows], ['built', 'extract'])
        self.assertTrue(Path(rows[0]['object']).is_file())
        compiler = json.loads((self.out / 'compiler-config.json').read_text())
        data = Path(compiler['koperation_data'])
        self.assertEqual(data, self.out / 'koperation-data')
        headers = list(data.glob('*.h'))
        self.assertEqual(len(headers), 11)
        for header in headers:
            with self.subTest(header=header.name):
                current = header.read_text().splitlines()
                pinned = (ROOT / 'kernel/kernel/ebpfos' / header.name).read_text().splitlines()
                self.assertEqual(current[:1] + current[2:], pinned[:1] + pinned[2:])
        self.assertEqual(len(pipeline.table(data / 'btf-bindings.tsv')), 19)
        self.assertFalse((data / 'candidate-opcodes.tsv').exists())
        summary = json.loads((self.out / 'summary.json').read_text())
        self.assertEqual(summary['built'], 1)
        self.assertIsNone(summary['accepted'])
        self.assertIsNone(summary['running'])


if __name__ == '__main__':
    unittest.main()
