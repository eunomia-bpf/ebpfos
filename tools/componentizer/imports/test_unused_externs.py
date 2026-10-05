#!/usr/bin/env python3
"""Check that final IR keeps live native data imports and drops dead ones."""
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'tools/componentizer/imports/machine.cpp'
IR = '''
@dead = external global i64, section ".ksyms"
@unreachable_import = external global i64, section ".ksyms"
@foldable = external global i64, section ".ksyms"
@live = external global i64, section ".ksyms"
@volatile = external global i64, section ".ksyms"
declare void @llvm.assume(i1)

define i64 @entry() {
entry:
  %unused = load i64, ptr @dead
  %raw = load i64, ptr @foldable
  %test = icmp eq i64 %raw, 0
  %byte = zext i1 %test to i8
  %always = icmp ult i8 %byte, 2
  call void @llvm.assume(i1 %always)
  %value = load i64, ptr @live
  %effect = load volatile i64, ptr @volatile
  ret i64 %value
unreachable_block:
  %unused_volatile = load volatile i64, ptr @unreachable_import
  ret i64 %unused_volatile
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
                        '-passes=function(instcombine,dce),u-prune-unused-externs,verify',
                        '-S', folder / 'input.ll', '-o', folder / 'output.ll'], check=True)
        lowered = (folder / 'output.ll').read_text()
        assert '@dead' not in lowered
        assert '@foldable' not in lowered
        assert '@unreachable_import' not in lowered
        assert '@live = external global i64' in lowered
        assert '@volatile = external global i64' in lowered
        print('dead, foldable and unreachable imports removed; live and volatile imports retained')


if __name__ == '__main__':
    main()
