#!/usr/bin/env python3
"""Test frozen-driver handoffs without the removed KOperation classifier."""
import argparse
import csv
import importlib.util
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('indirect_rerun', HERE/'rerun.py')
rerun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rerun)
FIELDS = ['kind', 'asm_or_intrinsic_b64', 'constraints_b64', 'signature_b64',
          'side_effect', 'call_kind']


def write_table(path, fields, rows):
    with path.open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(rows)


class HandoffTest(unittest.TestCase):
    def test_current_driver_receives_named_koperation_environment(self):
        with tempfile.TemporaryDirectory(prefix='indirect-current-driver-') as temp:
            table = Path(temp)/'table.tsv'
            write_table(table, ['id', *FIELDS, 'lowering'], [])
            def current(row, base, plugins, bound_pairs, p_table, runtime,
                        kop_env, entry_mode='syscall', pack_defined_abi=False):
                return row, kop_env, entry_mode, pack_defined_abi
            ids = {'P_X86_KOP_RDTSC_BTF_ID': '123'}
            options = rerun.compile_configuration(current, {
                'global_data_probe': 'dual', 'pack_defined_abi': True,
                'row': 'must not override the selected unit', 'unused': True}, table, ids)
            self.assertNotIn('classify', options)
            self.assertNotIn('form_rules', options)
            self.assertEqual(current('selected', None, {}, None, table, None, **options),
                             ('selected', ids, 'dual', True))

    def test_old_reporting_callback_reads_only_saved_metadata(self):
        with tempfile.TemporaryDirectory(prefix='indirect-recorded-driver-') as temp:
            root = Path(temp)
            table, report = root/'table.tsv', root/'recorded.tsv'
            key = ['asm', 'Y2xp', '', 'dm9pZCAoKQ==', '1', 'call']
            write_table(table, ['id', *FIELDS, 'lowering'], [[7, *key, 'unmapped']])
            write_table(report, ['form_id', 'semantic_class', 'status'],
                        [[7, 'saved_semantic', 'saved_requirement']])
            def old(row, base, plugins, bound_pairs, p_table, runtime,
                    form_rules, classify, kop_env, entry_mode='syscall'):
                return form_rules, classify
            for recorded in [None, report]:
                options = rerun.compile_configuration(old, {}, table, {}, recorded)
                rules, classify = old(None, None, {}, None, table, None, **options)
                self.assertEqual(rules, {tuple(key): 'unmapped'})
                supplied = dict(zip(FIELDS, key))
                expected = ('saved_semantic', 'saved_requirement') if recorded else \
                           ('not_recorded', 'not_recorded')
                self.assertEqual(classify(supplied), expected)
                # Historical callbacks omit these two fields. A unique saved
                # row can supply metadata; ambiguous rows must remain unknown.
                del supplied['side_effect'], supplied['call_kind']
                self.assertEqual(classify(supplied), expected)
                supplied['asm_or_intrinsic_b64'] = 'unrecorded'
                self.assertEqual(classify(supplied), ('not_recorded','not_recorded'))
            other = [*key[:4], '0', 'call']
            write_table(table, ['id', *FIELDS, 'lowering'],
                        [[7, *key, 'unmapped'], [8, *other, 'unmapped']])
            options = rerun.compile_configuration(old, {}, table, {}, report)
            partial = dict(zip(FIELDS[:4], key[:4]))
            self.assertEqual(options['classify'](partial), ('not_recorded','not_recorded'))
            self.assertEqual(options['classify'](dict(zip(FIELDS,key))),
                             ('saved_semantic','saved_requirement'))

    def test_modern_snapshot_emits_data_with_the_cpp_pass(self):
        with tempfile.TemporaryDirectory(prefix='indirect-cpp-data-') as temp:
            root = Path(temp)
            base, out = root/'base', root/'out'
            base.mkdir(); out.mkdir()
            # Without the C++ header, historical snapshots use retained data.
            rerun.emit_cpp_data(base, Path('unused-plugin'), Path('/dev/null'), out)
            self.assertFalse((out/'koperation-data').exists())
            (base/'koperation_data.h').write_text('// frozen C++ snapshot\n')
            rerun.emit_cpp_data(base, PLUGIN, Path('/dev/null'), out)
            headers = list((out/'koperation-data').glob('*.h'))
            self.assertEqual(len(headers), 11)
            for header in headers:
                with self.subTest(header=header.name):
                    expected = (rerun.ROOT/'kernel/kernel/ebpfos'/header.name).read_text().splitlines()
                    actual = header.read_text().splitlines()
                    self.assertEqual(actual[:1]+actual[2:], expected[:1]+expected[2:])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args, remaining = parser.parse_known_args()
    PLUGIN = args.plugin.resolve()
    unittest.main(argv=[__file__, *remaining])
