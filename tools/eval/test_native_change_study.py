"""Controls for module construction counts in the real stable-fix study."""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.eval.native_change_study import join, outcome, labeled_source, overlay_recipe


class NativeStudyTest(unittest.TestCase):
    def test_frontend_success_does_not_count_as_a_native_version(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root/'version.source.bc').write_bytes(b'frontend IR')
            result = subprocess.CompletedProcess([], 0, b'', b'')
            self.assertFalse(outcome(root, result)['built'])
            (root/'wk_stable_version.ko').write_bytes(b'module')
            self.assertFalse(outcome(root, result)['built'])
            (root/'versions.json').write_text(json.dumps(dict(versions=[dict(entries=[dict(source='changed')])])))
            self.assertTrue(outcome(root, result)['built'])

    def test_real_modpost_failure_is_retained_even_with_partial_module_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            message = json.dumps(dict(argv=['make', 'modules'], rc=2))+'\nERROR: modpost: unknown symbol'
            (root/'module.log.gz').write_bytes(gzip.compress(message.encode()))
            (root/'wk_stable_version.ko').write_bytes(b'stale module')
            verdict = outcome(root, subprocess.CompletedProcess([], 1, b'', b'wrapper traceback'))
            self.assertFalse(verdict['built'])
            self.assertEqual(verdict['stage'], 'module')
            self.assertEqual(verdict['message'], 'ERROR: modpost: unknown symbol')

    def test_native_builds_do_not_change_verifier_or_effects_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = Path(temporary)
            rows = [dict(commit=name, direct_admitted='0', effects_allowed='0', historical_context_admitted='2')
                    for name in ['fix1', 'fix2']]
            with (report/'results.csv').open('w') as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
            results = [dict(commit='fix1', function='same_name', built=True, message=''),
                       dict(commit='fix2', function='same_name', built=False, message='private import', stage='extract')]
            self.assertEqual(join(report, results, report), dict(tested=2, built=1))
            with (report/'results.csv').open() as stream: revised = list(csv.DictReader(stream))
            for before, after in zip(rows, revised):
                self.assertEqual(before, {key: after[key] for key in before})
            self.assertEqual([r['native_version_built'] for r in revised], ['1', '0'])

    def test_actual_c_macro_keeps_the_image_source_filename(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)/'changed.c'
            source.write_bytes(labeled_source(b'const char *where(void) { return __FILE__; }\n', Path('/image/source/fs/fixed.c')))
            result = subprocess.run(['clang-18', '-S', '-emit-llvm', '-o', '-', source], capture_output=True, check=True)
            self.assertIn(b'/image/source/fs/fixed.c', result.stdout)
            self.assertNotIn(str(source).encode(), result.stdout.split(b'private unnamed_addr constant')[1])

    def test_native_replay_uses_changed_headers_with_the_saved_recipe(self):
        from runtime.native.native_build import compiler_command
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root/'value.h').write_text('#define VALUE 1\n')
            (root/'fixed.h').write_text('#define VALUE 2\n')
            source = root/'changed.c';source.write_text('#include "value.h"\nint value(void) { return VALUE; }\n')
            overlay = root/'overlay.json';overlay.write_text(json.dumps(dict(version=0, roots=[dict(
                type='file', name=str(root/'value.h'), **{'external-contents':str(root/'fixed.h')})])))
            original = root/'original.cmd';original.write_text('cmd_value := clang-18 -O1 -c -o value.o '+str(source)+'\n')
            recipe = root/'changed.cmd';overlay_recipe(original, overlay, recipe)
            result = subprocess.run([*compiler_command(recipe), '-S', '-emit-llvm', source, '-o', '-'], capture_output=True, check=True)
            self.assertIn(b'ret i32 2', result.stdout)
            self.assertEqual((root/'value.h').read_text(), '#define VALUE 1\n')


if __name__ == '__main__':unittest.main()
