#!/usr/bin/env python3
"""Check that final IR keeps live native data imports and drops dead ones."""
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'tools/componentizer/imports/machine.cpp'
IR = '''
@dead = external global i64, section ".ksyms"
@live = external global i64, section ".ksyms"
@volatile = external global i64, section ".ksyms"

define i64 @entry() {
  %unused = load i64, ptr @dead
  %value = load i64, ptr @live
  %effect = load volatile i64, ptr @volatile
  ret i64 %value
}
'''


def main():
    with tempfile.TemporaryDirectory(prefix='unused-extern-') as directory:
        folder = Path(directory)
        plugin = folder / 'machine.so'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'passes'],
            text=True).split()
        subprocess.run(['clang++', '-O2', '-std=c++17', '-fPIC', '-shared', SOURCE,
                        '-o', plugin, *flags, '-Wl,-z,defs'], check=True)
        (folder / 'input.ll').write_text(IR)
        subprocess.run(['opt', '-load-pass-plugin=' + str(plugin),
                        '-passes=function(dce),u-prune-unused-externs,verify',
                        '-S', folder / 'input.ll', '-o', folder / 'output.ll'], check=True)
        lowered = (folder / 'output.ll').read_text()
        assert '@dead' not in lowered
        assert '@live = external global i64' in lowered
        assert '@volatile = external global i64' in lowered
        print('dead import removed; live and volatile imports retained')


if __name__ == '__main__':
    main()
