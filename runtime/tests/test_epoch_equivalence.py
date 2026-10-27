"""A field permutation cannot hide changed algorithms or shared state."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.environ.get('RT_SOURCE_POPULATION') and os.environ.get('RT_EPOCH_EQUIVALENCE'),
                     'set RT_SOURCE_POPULATION and RT_EPOCH_EQUIVALENCE')
class EpochEquivalence(unittest.TestCase):
    original = '''struct state { int left; int right; };
static struct state values={.left=2,.right=5};
int flag=7;
void clear(void){__builtin_memset(&values,0,sizeof(values));}
int read_value(void){return values.left*7+values.right;}
int other(void){return flag+3;}
'''

    def compare(self, change=lambda text: text, *, new_flags=(), native=False):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
            root = Path(directory)
            source, variant = root/'source.c', root/'new.c'
            source.write_text(self.original)
            plugin = ['-Xclang', '-load', '-Xclang', os.environ['RT_SOURCE_POPULATION'],
                '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-population',
                '-Xclang', '-plugin-arg-ebpfos-source-population']
            subprocess.run(['clang-18', '-fsyntax-only', *plugin, '-Xclang', str(root/'initial.json'),
                '-Xclang', '-plugin-arg-ebpfos-source-population', '-Xclang', str(variant),
                str(source)], check=True, capture_output=True)
            variant.write_text(change(variant.read_text()))
            overlay = root/'overlay.json'
            overlay.write_text(json.dumps(dict(version=0, roots=[dict(type='file', name=str(source),
                **{'external-contents': str(variant), 'use-external-name': False})])))
            for label, flags in [('old', []), ('new', ['-ivfsoverlay', str(overlay), *new_flags])]:
                subprocess.run(['clang-18', '-g', '-O1', '-fno-strict-aliasing', '-fno-pic',
                    '-fno-pie', *flags, '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c',
                    *plugin, '-Xclang', str(root/(label+'.json')), str(source), '-o',
                    str(root/(label+'.bc'))], check=True, capture_output=True)
                subprocess.run(['opt-18', '-passes=function(sroa,mem2reg),always-inline,function(sroa,mem2reg,sccp,simplifycfg)',
                    str(root/(label+'.bc')), '-o', str(root/(label+'.analyzed.bc'))],
                    check=True, capture_output=True)
            result = subprocess.run([os.environ['RT_EPOCH_EQUIVALENCE'], str(root/'old.analyzed.bc'),
                str(root/'old.json'), str(root/'new.analyzed.bc'), str(root/'new.json'),
                str(root/'report.json')], capture_output=True)
            self.assertIn(result.returncode, (0, 1), result.stderr.decode(errors='replace'))
            if native:
                tool = os.environ.get('RT_NATIVE_EPOCH')
                if not tool:
                    self.skipTest('set RT_NATIVE_EPOCH')
                command = [tool, str(root/'old.analyzed.bc'), str(root/'old.json'),
                    str(root/'new.analyzed.bc'), str(root/'new.json'), str(root/'package.bc'),
                    str(root/'manifest.tsv'), str(root/'roots.txt'), str(root/'package.json')]
                package = subprocess.run(command, capture_output=True)
                self.assertEqual(package.returncode, result.returncode, package.stderr)
                receipt = json.loads((root/'package.json').read_text())
                if package.returncode:
                    return receipt
                self.assertEqual(receipt['source_accessors'], 2)
                self.assertTrue(receipt['shared_original_storage'])
                self.assertEqual(len((root/'roots.txt').read_text().splitlines()), 6)
                ir = subprocess.check_output(['llvm-dis-18', str(root/'package.bc'), '-o', '-'], text=True)
                self.assertEqual(sum(line.startswith('@values =') for line in ir.splitlines()), 1)
                self.assertNotIn('@values.', ir)
                # Add an unrelated existing reservation, then append this unit.
                ir += '\n@seed_entries = private constant [1 x ptr] [ptr @other]\n'
                ir += '@ebpfos_native_entry_functions = constant ptr @seed_entries\n'
                ir += '@ebpfos_native_entry_function_count = constant i32 1\n'
                # The existing entry already has the ordinary compiler padding.
                ir = '\n'.join(line.replace(' !dbg ', ' "patchable-function-entry"="5" !dbg ', 1)
                    if line.startswith('define ') and '@other(' in line else line
                    for line in ir.splitlines())+'\n'
                (root/'reservation.ll').write_text(ir)
                assembled = subprocess.run(['llvm-as-18', str(root/'reservation.ll'), '-o',
                    str(root/'reservation.bc')], capture_output=True)
                self.assertEqual(assembled.returncode, 0, assembled.stderr)
                reserved = subprocess.run([tool, '--reserve', str(root/'reservation.bc'),
                    str(root/'roots.txt'), str(root/'reserved.bc'), str(root/'reservations.json')], capture_output=True)
                self.assertEqual(reserved.returncode, 0, reserved.stderr)
                reservation = json.loads((root/'reservations.json').read_text())
                self.assertEqual(reservation['previous_reservations'], 1)
                self.assertEqual(reservation['added_reservations'], 6)
                self.assertEqual(reservation['reservations'], 7)
                return receipt
            return json.loads((root/'report.json').read_text())

    def test_named_values_and_all_bodies_match_under_field_permutation(self):
        result = self.compare()
        self.assertTrue(result['allowed'], result['reason'])
        self.assertEqual(result['compared_functions'], 3)
        self.assertEqual(result['moved_fields'], 2)
        self.assertEqual(result['contract'], 'closed-scalar-layout-epoch')
        self.assertEqual(result['candidate_population']['records'][0]['objects'][0]['symbol'], 'values')

    def test_changed_algorithm_and_unrelated_body_refuse(self):
        for before, after in [('values.left*7', 'values.left*8'), ('flag+3', 'flag+4')]:
            with self.subTest(before=before):
                result = self.compare(lambda text: text.replace(before, after))
                self.assertFalse(result['allowed'])
                self.assertEqual(result['reason'], 'body_differs')

    def test_changed_initial_values_and_field_types_refuse(self):
        for before, after, reason in [('.left=2', '.left=3', 'logical initializer changed'),
                                    ('flag=7', 'flag=8', 'unrelated initializer changed'),
                                    ('int left;', 'unsigned int left;', 'field type changed')]:
            with self.subTest(before=before):
                result = self.compare(lambda text: text.replace(before, after))
                self.assertFalse(result['allowed'])
                self.assertIn(reason, result['reason'])

    def test_partial_clear_refuses_before_comparing_bodies(self):
        result = self.compare(lambda text: text.replace('0,sizeof(values)', '0,4'))
        self.assertFalse(result['allowed'])
        self.assertEqual(result['reason'], 'population footprint refused')

    def test_changed_codegen_flags_refuse(self):
        result = self.compare(new_flags=['-fPIC'])
        self.assertFalse(result['allowed'])
        self.assertEqual(result['reason'], 'module metadata differs')

    def test_native_package_keeps_one_storage_and_appends_all_reservations(self):
        self.compare(native=True)

    def test_native_package_refuses_changed_algorithm(self):
        result = self.compare(lambda text: text.replace('values.left*7', 'values.left*8'), native=True)
        self.assertFalse(result['allowed'])
        self.assertEqual(result['reason'], 'body_differs')


if __name__ == '__main__':
    unittest.main()
