#!/usr/bin/env python3
"""Emit the typed export and tracing load entry together; host only."""
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_unified as fixtures
import unified_cohort as pipeline

PLUGINS = Path(os.environ.get('UNIFIED_PUBLISH_PLUGINS', fixtures.ROOT / '.build/r-f696-route/unified-current'))


class PublishRecipeTest(unittest.TestCase):
    setUp = fixtures.PipelineTest.setUp
    tearDown = fixtures.PipelineTest.tearDown

    def test_one_object_keeps_typed_export_and_load_entry(self):
        self.cfg.update(entry_mode='typed-export', program_type='TRACING',
            entry_steps=[{'plugins': [str(PLUGINS / 'route_publish.so')],
                          'passes': 'ebpfos-route-publish-entry,verify', 'report': True}],
            steps=[{'stage': 'lower', 'plugins': [str(PLUGINS / 'abi.so')],
                    'passes': 'ebpfos-pack-defined-return,ebpfos-pack-defined-abi,internalize,globaldce,verify',
                    'args': ['-internalize-public-api-list=ebpfos_function_entry,ebpfos_program,ebpfos_entry_license']}])
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertEqual(row['entry'], 'ebpfos_program')
        report = json.loads((self.out / '0-program-entry.json').read_text())['increment']
        self.assertEqual(report['typed_entry'], 'ebpfos_function_entry')
        self.assertEqual(report['entry_mode'], 'typed-export')
        self.assertEqual(report['program_type'], 26)
        symbols = subprocess.check_output(['llvm-nm', row['object']], text=True)
        for symbol in ('ebpfos_function_entry', 'ebpfos_program', 'ebpfos_entry_license'):
            self.assertIn(symbol, symbols)
        sections = subprocess.check_output(['llvm-readelf', '-S', row['object']], text=True)
        self.assertIn('fentry/increment', sections)
        self.assertEqual(len(list((self.work / 'objects').glob('*.o'))), 1)
        self.assertIsNone(json.loads((self.out / 'summary.json').read_text())['running'])


if __name__ == '__main__':
    unittest.main()
