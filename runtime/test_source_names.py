"""Host controls for name selection, not Linux execution evidence."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from runtime.source_names import source_manifest, missing_source_providers


class SourceNameTests(unittest.TestCase):
    def test_missing_provider_wave_is_scoped_deduplicated_and_nonrecursive(self):
        def refused(caller, callee, load='libbpf_failure'):
            return dict(function=caller, verdict=dict(load_verification=load,
                load_verifier_message="libbpf: failed to find BTF for extern '"+callee+"' [7] section: -2"))
        failures=[refused('a','helper'),refused('b','helper'),
                  refused('a','b'),refused('helper','next'),
                  refused('foreign','unselected'),refused('a','stale','admitted'),
                  dict(function='a',diagnostic="failed to find BTF for extern 'compiler_text'")]
        self.assertEqual(missing_source_providers(['a','b'],failures),
                         [dict(function='helper',callers=['a','b'])])

    def test_archive_owner_and_recipes_resolve_header_defined_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            build, old, selected = (root / name for name in ['build', 'old', 'selected'])
            for path in [build / 'sub', old / 'sub', selected / 'sub']:
                path.mkdir(parents=True)
            (build / 'source').symlink_to(old, target_is_directory=True)
            (old / 'sub/owner.c').write_text('/* old source */')
            (selected / 'sub/owner.c').write_text('/* selected source */')
            (build / 'sub/.owner.o.cmd').write_text(
                f'source_sub/owner.o := {build}/source/sub/owner.c\n')
            output = 'sub/owner.o:\nfrom_header t 0 8\nhelper t 8 8\nweak_root W 16 8\n'
            with patch('runtime.source_names.subprocess.check_output', return_value=output) as nm:
                rows = source_manifest(['from_header', 'missing', 'from_header', 'weak_root'], build, selected)
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]['source'], str(selected / 'sub/owner.c'))
            self.assertEqual(rows[0]['source_command'], 'sub/.owner.o.cmd')
            self.assertEqual(rows[1]['source_error'], 'no native archive definition')
            self.assertNotIn('source_error', rows[2])
            self.assertEqual(nm.call_args.args[0][-1], str(build / 'vmlinux.a'))

    def test_ambiguous_missing_recipe_and_missing_selected_source_stay_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); build = root / 'build'; old = root / 'old'
            build.mkdir(); old.mkdir(); (build / 'source').symlink_to(old)
            for name in ['a', 'b']:
                (old / (name + '.c')).touch()
                (build / ('.' + name + '.o.cmd')).write_text(
                    f'source_{name}.o := {build}/source/{name}.c\n')
            output = ('a.o:\nambiguous t 0 8\nabsent_source t 8 8\n'
                      'b.o:\nambiguous t 0 8\n'
                      'no_recipe.o:\nmissing_recipe t 0 8\n')
            with patch('runtime.source_names.subprocess.check_output', return_value=output):
                rows = source_manifest(['ambiguous', 'missing_recipe', 'absent_source'], build, root / 'new')
            self.assertEqual([row['source_error'] for row in rows], [
                'ambiguous configured C source recipes', 'no configured C source recipe',
                'configured C source absent from selected tree'])

    def test_strong_definition_wins_without_falling_back_on_missing_recipe(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);build=root/'build';old=root/'old';selected=root/'selected'
            for path in [build,old,selected]:path.mkdir()
            (build/'source').symlink_to(old)
            for name in ['weak','strong']:
                (old/(name+'.c')).touch();(selected/(name+'.c')).touch()
                (build/('.'+name+'.o.cmd')).write_text(f'source_{name}.o := {build}/source/{name}.c\n')
            output=('weak.o:\nmember W 0 8\nmissing_recipe W 8 8\n'
                    'strong.o:\nmember T 0 8\n'
                    'unconfigured.o:\nmissing_recipe T 0 8\n')
            with patch('runtime.source_names.subprocess.check_output',return_value=output):
                result=source_manifest(['member','missing_recipe'],build,selected)
            self.assertEqual(result[0]['source_command'],'.strong.o.cmd')
            self.assertEqual(result[1]['source_error'],'no configured C source recipe')

    def test_empty_list_does_not_start_archive_scan(self):
        with patch('runtime.source_names.subprocess.check_output') as nm:
            with self.assertRaisesRegex(ValueError, 'empty function-name list'):
                source_manifest([], Path('.'), Path('.'))
            nm.assert_not_called()


if __name__ == '__main__':
    unittest.main()
