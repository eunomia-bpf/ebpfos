#!/usr/bin/env python3
"""Saved frontier reports need no deleted generator or source classifier."""
import base64
import csv
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
KEYS = ['kind', 'asm_or_intrinsic_b64', 'constraints_b64', 'signature_b64',
        'side_effect', 'call_kind']


def write_tsv(path, fields, rows):
    with path.open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        if fields:
            writer.writerow(fields)
        writer.writerows(rows)


class FrontierTest(unittest.TestCase):
    def test_launcher_passes_the_saved_table_to_the_driver(self):
        # Diagnostic orchestration only: no compiler/verifier execution claim.
        # The removed generator step previously prevented this handoff.
        with tempfile.TemporaryDirectory(prefix='m2-table-handoff-') as temp:
            root = Path(temp)
            lane = root/'experiments/m2-busybox-set'
            whole = root/'tools/componentizer/whole_kernel'
            lane.mkdir(parents=True)
            whole.mkdir(parents=True)
            (lane/'canonical.json').write_text(json.dumps({
                'native_addresses': '', 'koperation_ids': '', 'libbpf_static': ''}))
            (lane/'canonical.py').write_text('''
from pathlib import Path
import sys
Path(sys.argv[sys.argv.index('--functions-out')+1]).write_text('fixture\\n')
''')
            (lane/'run-committed-driver.py').write_text('''
from pathlib import Path
import json, sys
out = Path(sys.argv[sys.argv.index('--out')+1])
(out/'driver-args.json').write_text(json.dumps(sys.argv[1:]))
''')
            (whole/'select_btf_retry.py').write_text('''
from pathlib import Path
import sys
Path(sys.argv[-1]).write_text('')
''')
            (lane/'audit-source-bodies.py').write_text('''
from pathlib import Path
import sys
Path(sys.argv[sys.argv.index('--output')+1]).write_text('')
''')
            table = root/'table.tsv'
            table.write_text('saved input table\n')
            pairs = root/'pairs.tsv'
            pairs.write_text('saved pairs\n')
            out = root/'out'
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('M2_')}
            env.update(M2_RUN_CURRENT_ROOT=str(root), M2_CUT_NATIVE_CALLEES='0',
                       M2_SECTION_CONVENTIONS='0', M2_PASS_REVISION='cpp-snapshot',
                       M2_DRIVER_REVISION='cpp-driver', M2_ROOT_REVISION='cpp-root')
            result = subprocess.run(['sh', str(HERE/'run-current.sh'), 'source.bc',
                                     'image.bzImage', str(pairs), str(table), str(out)],
                                    env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            args = json.loads((out/'driver-args.json').read_text())
            self.assertEqual(args[0], 'cpp-driver')
            selected = Path(args[args.index('--p-table')+1])
            self.assertEqual(selected, out/'source-p-table.tsv')
            self.assertEqual(selected.read_bytes(), table.read_bytes())
            self.assertEqual(args[args.index('--pass-revision')+1], 'cpp-snapshot')
            self.assertFalse((out/'ready-koperations').exists())

    def test_saved_metadata_and_per_site_readiness(self):
        with tempfile.TemporaryDirectory(prefix='frontier-records-') as temp:
            root = Path(temp)
            (root/'inventory').mkdir()
            functions = [(0, 'root', '1,2'), (1, 'hub', ''), (2, 'lowered', ''),
                         (3, 'other_root', '1'), (4, 'clear', '')]
            write_tsv(root/'inventory/functions.tsv',
                      ['id', 'function', 'internal_callees'], functions)
            def form(assembly):
                return ['asm', base64.b64encode(assembly.encode()).decode(), '',
                        base64.b64encode(b'void ()').decode(), '1', 'call']
            empty, blocked, lowered = form(''), form('cli'), form('pause')
            sites = [empty[:4]+['hub']+empty[4:],
                     blocked[:4]+['hub']+blocked[4:],
                     blocked[:4]+['hub']+blocked[4:],
                     lowered[:4]+['lowered']+lowered[4:]]
            write_tsv(root/'whole-forms.tsv', None, sites)
            write_tsv(root/'strict.tsv', ['id', *KEYS, 'family', 'lowering'],
                      [[0, *empty, 'saved_empty', 'unmapped'],
                       [1, *blocked, 'saved_irq', 'unmapped'],
                       [2, *lowered, 'saved_hint', 'compiler_barrier']])
            write_tsv(root/'recorded.tsv', ['form_id', 'semantic_class', 'status'],
                      [(1, 'recorded_operation', 'recorded_requirement')])
            write_tsv(root/'executed.tsv',
                      ['function', 'events', 'subsystem', 'join', 'first_failure'],
                      [(name, 1, 'fixture', 'exact',
                        'unmapped_x86_operation' if name in ['root','hub'] else '')
                       for _, name, _ in functions])
            original_table = (root/'strict.tsv').read_bytes()
            for metadata, ready_count in [(False, 0), (True, 1), (True, 2)]:
                with self.subTest(metadata=metadata, ready_count=ready_count):
                    out = root/f'out-{metadata}-{ready_count}'
                    args = ['python3', str(HERE/'frontier.py'),
                            '--census', str(root), '--executed', str(root/'executed.tsv'),
                            '--strict-table', str(root/'strict.tsv'), '--out', str(out),
                            '--report', str(root/'report.md')]
                    if metadata:
                        args += ['--recorded-koperations', str(root/'recorded.tsv')]
                    if ready_count:
                        write_tsv(root/'ready.tsv', None,
                                  [[index, *sites[index]] for index in range(1, ready_count+1)])
                        args += ['--ready-record', str(root/'ready.tsv')]
                    result = subprocess.run(args, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    expected = 0 if ready_count == 2 else 3
                    self.assertIn(f'exact=5 current_blocked={expected}', result.stdout)
                    with (out/'forms.tsv').open() as stream:
                        ranked = list(csv.DictReader(stream, delimiter='\t'))
                    if expected:
                        self.assertEqual(len(ranked), 1)
                        row = ranked[0]
                        self.assertEqual(row['family'], 'saved_irq')
                        self.assertEqual(row['semantic_class'],
                                         'recorded_operation' if metadata else 'not_recorded')
                        self.assertEqual(row['status'],
                                         'recorded_requirement' if metadata else 'not_recorded')
                        self.assertEqual(row['affected_executed'], '3')
                        self.assertEqual(row['direct_executed'], '1')
                        self.assertEqual(row['asm_excerpt'], 'cli')
                    else:
                        self.assertEqual(ranked, [])
                    self.assertEqual((root/'strict.tsv').read_bytes(), original_table)
                    self.assertFalse((out/'generator').exists())


if __name__ == '__main__':
    unittest.main()
