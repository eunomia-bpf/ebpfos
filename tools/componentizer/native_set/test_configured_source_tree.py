"""A configured C refresh must consume the selected source tree's headers."""
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path
from tools.componentizer.native_set.compile_original_unit import configured_command


class ConfiguredSourceTreeTests(unittest.TestCase):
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


if __name__ == '__main__':
    unittest.main()
