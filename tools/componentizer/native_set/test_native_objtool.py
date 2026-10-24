"""The native relinker must retain Kbuild's ORC output, not just bootable text."""
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('native_relink', Path(__file__).with_name('relink_registered_image.py'))
relink = importlib.util.module_from_spec(spec)
spec.loader.exec_module(relink)


class NativeObjtool(unittest.TestCase):
    def test_recorded_flags_generate_real_orc_tables(self):
        tool = os.environ.get('RT_NATIVE_OBJTOOL')
        if not tool:
            self.skipTest('set RT_NATIVE_OBJTOOL to the configured Linux objtool')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'entry.c').write_text('long entry(long x){return x*17+3;}\n')
            subprocess.run(['clang-18', '-O2', '-g', '-fcf-protection=branch', '-c',
                            root/'entry.c', '-o', root/'entry.o'], check=True)
            (root/'.vmlinux.o.cmd').write_text('savedcmd_vmlinux.o := ld.lld-18 -r -o vmlinux.o input.a ; '+
                str(Path(tool).resolve())+' --orc --ibt --link vmlinux.o\n')
            command = relink.configured_objtool_command(root, root/'entry.o')
            self.assertIn('--orc', command)
            self.assertIn('--ibt', command)
            subprocess.run(command, check=True)
            for section in ['.orc_unwind', '.orc_unwind_ip']:
                target = root/(section+'.bin')
                subprocess.run(['llvm-objcopy-18', '--dump-section='+section+'='+str(target),
                                root/'entry.o'], check=True)
                self.assertGreater(target.stat().st_size, 0)

    def test_relative_tool_and_quoted_option_survive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'.vmlinux.o.cmd').write_text('savedcmd_vmlinux.o := ld.lld-18 -r -o vmlinux.o input.a ; ./tools/objtool/objtool --orc --hacks="jump_label,noinstr" --link vmlinux.o\n')
            self.assertEqual(relink.configured_objtool_command(root, 'new.o'),
                [str(root/'tools/objtool/objtool'), '--orc', '--hacks=jump_label,noinstr', '--link', 'new.o'])


if __name__ == '__main__':
    unittest.main()
