#!/usr/bin/env python3
"""Provider reporting uses real C++ inventories and saved metadata only."""
import argparse
import base64
import csv
from pathlib import Path
import subprocess
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
KEY = ['kind', 'asm_or_intrinsic_b64', 'constraints_b64', 'signature_b64',
       'side_effect', 'call_kind']


def write_tsv(path, columns, rows):
    with path.open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(columns)
        writer.writerows(rows)


def encoded(text):
    return base64.b64encode(text.encode()).decode()


class FrontierTest(unittest.TestCase):
    def test_provider_counts_and_exact_saved_metadata(self):
        with tempfile.TemporaryDirectory(prefix='kop-provider-frontier-') as temp:
            out = Path(temp)
            providers = out/'providers'
            providers.mkdir()
            first = providers/'first.ll'
            first.write_text('''
target triple = "x86_64-pc-linux-gnu"
declare i64 @llvm.read_register.i64(metadata)
define void @first() {
  call void asm sideeffect "pause", "~{memory}"()
  call void asm sideeffect "pause", "~{memory}"()
  call void asm sideeffect "cli", "~{memory}"()
  %sp = call i64 @llvm.read_register.i64(metadata !0)
  ret void
}
!0 = !{!"rsp"}
''')
            second = providers/'second.ll'
            second.write_text('''
target triple = "x86_64-pc-linux-gnu"
define void @second() {
  call void asm sideeffect "pause", "~{memory}"()
  call void asm sideeffect "cli", ""()
  ret void
}
''')
            write_tsv(out/'providers.tsv', ['source', 'ir', 'status'],
                      [('first.c', first, 'compiled'), ('second.c', second, 'compiled'),
                       ('excluded.c', providers/'missing.ll', 'failed')])
            def key(text):
                return ['asm', encoded(text), encoded('~{memory}'),
                        encoded('void ()'), '1', 'call']
            write_tsv(out/'baseline.tsv', ['id', *KEY, 'family', 'lowering'],
                      [(17, *key('pause'), 'saved_pause_family', 'saved_pause_rule'),
                       (23, *key('cli'), 'saved_irq_family', 'unmapped')])
            write_tsv(out/'operations.tsv', ['form_id', 'semantic_class', 'status'],
                      [(17, 'saved_operation', 'saved_requirement')])
            for metadata in [False, True]:
                with self.subTest(metadata=metadata):
                    report = out/('recorded' if metadata else 'missing')
                    report.mkdir()
                    (report/'merged-asm-table.tsv').write_text('stale generated policy\n')
                    command = ['python3', str(HERE.parents[1] / 'compiler.py'), 'plan', 'koperation-frontier',
                               '--providers', str(out/'providers.tsv'),
                               '--baseline', str(out/'baseline.tsv'),
                               '--plugin', str(PLUGIN), '--out', str(report), '--workers', '2']
                    if metadata:
                        command += ['--recorded-koperations', str(out/'operations.tsv')]
                    result = subprocess.run(command, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn('providers=2 callsites=6 distinct_forms=4 new_forms=2', result.stdout)
                    self.assertFalse((report/'merged-asm-table.tsv').exists())
                    with (report/'frontier-forms.tsv').open() as stream:
                        rows = list(csv.DictReader(stream, delimiter='\t'))
                    pause = next(row for row in rows if row['asm_or_intrinsic_b64'] == encoded('pause'))
                    self.assertEqual((pause['sites'], pause['provider_units']), ('3', '2'))
                    self.assertEqual((pause['family'], pause['lowering'], pause['baseline']),
                                     ('saved_pause_family', 'saved_pause_rule', 'yes'))
                    self.assertEqual(pause['semantic_class'], 'saved_operation' if metadata else 'not_recorded')
                    self.assertEqual(pause['status'], 'saved_requirement' if metadata else 'not_recorded')
                    for row in rows:
                        if row is pause:
                            continue
                        self.assertEqual((row['semantic_class'], row['status']),
                                         ('not_recorded', 'not_recorded'))
                        if row['baseline'] == 'no':
                            self.assertEqual((row['family'], row['lowering']),
                                             ('not_recorded', 'not_recorded'))
                    with (report/'classes.tsv').open() as stream:
                        classes = list(csv.DictReader(stream, delimiter='\t'))
                    self.assertEqual(sum(int(row['sites']) for row in classes), 6)
                    self.assertEqual(sum(int(row['distinct_forms']) for row in classes), 4)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', required=True, type=Path)
    args, remaining = parser.parse_known_args()
    PLUGIN = args.plugin.resolve()
    unittest.main(argv=[str(Path(__file__)), *remaining])
