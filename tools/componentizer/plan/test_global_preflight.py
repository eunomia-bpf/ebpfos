#!/usr/bin/env python3
"""Saved-result comparisons require no product generator or source classifier."""
import base64
import csv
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


class ReportTest(unittest.TestCase):
    def test_recorded_metadata_and_unclassified_forms(self):
        with tempfile.TemporaryDirectory(prefix='global-preflight-') as temp:
            root = Path(temp)
            unit = root/'vmlinux'
            (unit/'inventory').mkdir(parents=True)
            write_tsv(root/'modules.tsv', ['module'], [])
            write_tsv(unit/'inventory/functions.tsv',
                      ['id', 'function', 'internal_callees'],
                      [(0, 'root', '1,2'), (1, 'hub', ''), (2, 'released', ''),
                       (3, 'other_root', '1')])
            def key(assembly):
                return ['asm', base64.b64encode(assembly.encode()).decode(), '',
                        base64.b64encode(b'void ()').decode(), '1', 'call']
            empty, blocked, released = key(''), key('cli'), key('pause')
            write_tsv(unit/'whole-forms.tsv', None,
                      [empty[:4]+['hub']+empty[4:],
                       blocked[:4]+['hub']+blocked[4:],
                       released[:4]+['released']+released[4:]])
            fields = ['id', *KEYS, 'family', 'lowering']
            write_tsv(root/'legacy.tsv', fields,
                      [[0, *empty, 'saved_empty', 'unmapped'],
                       [1, *blocked, 'saved_irq', 'unmapped'],
                       [2, *released, 'saved_hint', 'unmapped']])
            write_tsv(root/'strict.tsv', fields,
                      [[0, *empty, 'saved_empty', 'unmapped'],
                       [1, *blocked, 'saved_irq', 'unmapped'],
                       [2, *released, 'saved_hint', 'compiler_barrier']])
            # Saved classification is deliberately distinct from the source
            # spelling: the report must copy metadata rather than infer it.
            write_tsv(root/'recorded.tsv', ['form_id', 'semantic_class', 'status'],
                      [(1, 'recorded_operation', 'recorded_requirement')])
            for recorded in [False, True]:
                with self.subTest(recorded=recorded):
                    out = root/('with-metadata' if recorded else 'without-metadata')
                    args = ['python3', str(HERE.parents[1] / 'compiler.py'), 'plan', 'global-preflight',
                            '--census', str(root), '--legacy-table', str(root/'legacy.tsv'),
                            '--strict-table', str(root/'strict.tsv'), '--out', str(out)]
                    if recorded:
                        args += ['--recorded-koperations', str(root/'recorded.tsv')]
                    result = subprocess.run(args, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    with (out/'units.tsv').open() as stream:
                        row = next(csv.DictReader(stream, delimiter='\t'))
                    self.assertEqual([row[name] for name in ['functions', 'legacy_direct',
                        'legacy_closure', 'strict_direct', 'strict_closure', 'legacy_only']],
                        ['4', '2', '4', '1', '3', '1'])
                    with (out/'released-functions.tsv').open() as stream:
                        rows = list(csv.DictReader(stream, delimiter='\t'))
                    self.assertEqual([(r['function'], r['reason_function']) for r in rows],
                                     [('released', 'released')])
                    with (out/'top-forms.tsv').open() as stream:
                        row = next(csv.DictReader(stream, delimiter='\t'))
                    self.assertEqual(row['family'], 'saved_irq')
                    self.assertEqual(row['asm_excerpt'], 'cli')
                    self.assertEqual(row['direct_functions'], '1')
                    self.assertEqual(row['affected_closures'], '3')
                    self.assertEqual(row['semantic_class'],
                                     'recorded_operation' if recorded else 'not_recorded')
                    self.assertEqual(row['status'],
                                     'recorded_requirement' if recorded else 'not_recorded')


if __name__ == '__main__':
    unittest.main()
