#!/usr/bin/env python3
"""Exercise the boundary between a typed ksym import and a cut eBPF callee."""
import argparse
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''target triple = "x86_64-unknown-linux-gnu"
declare !ebpfos.native.entry !0 void @native() section ".ksyms"
define i32 @root() {
  call void @native()
  %value = call i32 @ordinary()
  ret i32 %value
}
; A text-section spelling on a definition cannot turn it into a native import.
define i32 @ordinary() section ".ksyms" {
  ret i32 7
}
!0 = !{!"native", !"native", i32 1, i32 2}
'''

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--units', type=Path, required=True)
    parser.add_argument('--split', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        source = folder / 'source.ll'
        source.write_text(SOURCE)
        for tool, options in [(args.units, ['--select-function=root']),
                              (args.split, ['--start', '0', '--count', '1'])]:
            output = folder / tool.name
            subprocess.run([str(tool.resolve()), '--input', str(source), '--out',
                            str(output), *options], check=True, capture_output=True)
            text = subprocess.check_output(['llvm-dis-18', str(output / '0.bc'),
                                            '-o', '-'], text=True)
            native = next(line for line in text.splitlines() if line.startswith('declare ') and '@native(' in line)
            ordinary = next(line for line in text.splitlines() if line.startswith('declare i32 @ordinary'))
            assert 'section ".ksyms"' in native and '!ebpfos.native.entry' in native
            assert 'section ".ksyms"' not in ordinary and '!ebpfos.native.entry' not in ordinary
            assert 'call void @native' in text and 'call i32 @ordinary' in text
            print(tool.name + ': native import preserved; cut ordinary callee unresolved PASS')

if __name__ == '__main__':
    main()
