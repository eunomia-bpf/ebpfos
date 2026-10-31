"""A configured C refresh must consume the selected source tree's headers."""
import shlex
import subprocess
import tempfile
import unittest
from tests.toolchain import build as tool
from pathlib import Path
from tools.componentizer.native_set.compile_original_unit import configured_command, preserve_source


class ConfiguredSourceTreeTests(unittest.TestCase):
    def test_relocated_version_keeps_original_quoted_header_search(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original, versions = root / 'original', root / 'versions'
            original.mkdir(); versions.mkdir()
            (original / 'local.h').write_text('#define VALUE 17\n')
            before = original / 'unit.c'
            before.write_text('#include "local.h"\nstruct holder { int value; }; struct holder object;\nint value(void) { return VALUE; }\n')
            changed = versions / 'unit.c'
            changed.write_text(before.read_text())
            recipe = root / 'unit.cmd'
            command = ['clang-18', '-g', '-nostdinc', '-O1', '-S', '-emit-llvm', '-c',
                       '-Xclang','-load','-Xclang',str(root/'inherited/source-declarations.so'),
                       '-Xclang','-add-plugin','-Xclang','ebpfos-source-declarations',
                       '-Xclang','-plugin-arg-ebpfos-source-declarations','-Xclang','abi-types',
                       '-o', str(root / 'before.ll'), str(before)]
            recipe.write_text('savedcmd := ' + shlex.join(command) + '\n')
            from tools.componentizer.native_set.compile_original_unit import without_source_declaration_plugin
            stale = [*without_source_declaration_plugin(command[:-1]), str(changed)]
            refused = subprocess.run(stale, capture_output=True)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn(b'local.h', refused.stderr)
            def run(label, argv):
                # Keep the source frontend; this include-search control omits
                # only the separate LLVM boundary-rewriting pass.
                argv = [a for a in argv if not str(a).startswith('-fpass-plugin=')]
                subprocess.run(argv, cwd=root, capture_output=True, check=True)
            (root/'source-declarations.so').symlink_to(tool('native_set/source_declarations.cpp',plugin=True))
            output = root / 'after.ll'
            preserve_source(root, Path('unit.cmd'), output, root / 'unused.so', run, source=changed)
            self.assertIn('ret i32 17', output.read_text())
            self.assertIn('bpf:abi-align:4',output.read_text())

    def test_actual_frontend_uses_new_source_and_headers_with_saved_config(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build, old, new = [root / name for name in ['build', 'old', 'new']]
            build.mkdir()
            (build / 'source').symlink_to(old, target_is_directory=True)
            (build / 'include').mkdir()
            (build / 'include/config.h').write_text('#define CONFIG_VALUE 100\n')
            for tree, value in [(old, 1), (new, 40)]:
                (tree / 'include').mkdir(parents=True)
                (tree / 'unit.c').write_text('#include <value.h>\n#include <config.h>\nint value(void) { return VALUE + FORCED + CONFIG_VALUE; }\n')
                (tree / 'include/value.h').write_text('#define VALUE ' + str(value) + '\n')
                (tree / 'include/forced.h').write_text('#define FORCED 2\n')
            argv = ['clang-18', '-nostdinc', '-I' + str(old / 'include'), '-I./include',
                    '-include', str(old / 'include/forced.h'), '-fmacro-prefix-map=' + str(old) + '/=',
                    '-S', '-emit-llvm', '-O2', '-c', '-o', 'unit.ll', str(old / 'unit.c')]
            (build / 'unit.cmd').write_text('savedcmd := ' + shlex.join(argv) + '\n')
            stale = configured_command(build, Path('unit.cmd'))
            stale[-1] = str(new / 'unit.c')
            subprocess.run(stale, cwd=build, capture_output=True, check=True)
            self.assertIn('ret i32 103', (build / 'unit.ll').read_text())
            changed = configured_command(build, Path('unit.cmd'), source_root=new)
            subprocess.run(changed, cwd=build, capture_output=True, check=True)
            self.assertIn('ret i32 142', (build / 'unit.ll').read_text())
            self.assertIn('-I./include', changed)
            self.assertNotIn('-I' + str(old / 'include'), changed)
            self.assertIn('-fmacro-prefix-map=' + str(new) + '/=', changed)

    def test_default_preserves_recipe_and_rebase_preserves_sibling_roots(self):
        with tempfile.TemporaryDirectory() as directory:
            build = Path(directory)
            old = build / 'source'
            old.mkdir()
            argv = ['clang-18', '-I' + str(old) + '-other/include', '-I' + str(old / 'include'),
                    '-c', '-o', 'unit.o', str(old / 'unit.c')]
            (build / 'unit.cmd').write_text('savedcmd := ' + shlex.join(argv) + '\n')
            self.assertEqual(configured_command(build, Path('unit.cmd')), argv)
            changed = configured_command(build, Path('unit.cmd'), source_root=build / 'fresh')
            self.assertIn(argv[1], changed)
            self.assertIn('-I' + str(build / 'fresh/include'), changed)

    def test_restored_kbuild_without_source_link_refreshes_actual_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build, old, new = [root / name for name in ['build', 'old', 'new']]
            (build / 'mm').mkdir(parents=True)
            (build / 'include').mkdir()
            (build / 'include/config.h').write_text('#define CONFIG_VALUE 100\n')
            for tree, value in [(old, 1), (new, 40)]:
                (tree / 'include').mkdir(parents=True)
                (tree / 'mm').mkdir()
                (tree / 'include/value.h').write_text('#define VALUE ' + str(value) + '\n')
                (tree / 'include/forced.h').write_text('#define FORCED 2\n')
                (tree / 'mm/unit.c').write_text('#include <value.h>\n#include <config.h>\nint value(void) { return VALUE + FORCED + CONFIG_VALUE; }\n')
            argv = ['clang-18', '-nostdinc', '-I' + str(old / 'include'), '-I./include',
                    '-include', str(old / 'include/forced.h'), '-fdebug-prefix-map=' + str(old) + '/=',
                    '-c', '-o', 'mm/unit.o', str(old / 'mm/unit.c')]
            (build / 'mm/.unit.o.cmd').write_text('savedcmd := ' + shlex.join(argv) + '\n')
            # A stale or missing build/source link must not select other headers.
            for anchor in [None, root / 'unrelated']:
                if anchor is not None:
                    anchor.mkdir();(build / 'source').symlink_to(anchor)
                changed = configured_command(build, Path('mm/.unit.o.cmd'), source_root=new)
                self.assertIn('-I' + str(new / 'include'), changed)
                self.assertIn(str(new / 'include/forced.h'), changed)
                self.assertIn('-I./include', changed)
                result = subprocess.run([*changed, '-S', '-emit-llvm', '-O2', '-o', 'result.ll'], cwd=build, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('ret i32 142', (build / 'result.ll').read_text())

    def test_missing_anchor_with_non_kbuild_input_refuses_instead_of_stale_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            build = Path(directory)
            argv = ['clang-18', '-I/old/include', '-c', '-o', 'different.o', '/old/mm/unit.c']
            (build / 'unit.cmd').write_text('savedcmd := ' + shlex.join(argv) + '\n')
            with self.assertRaisesRegex(ValueError, 'saved source root'):
                configured_command(build, Path('unit.cmd'), source_root=build / 'new')
