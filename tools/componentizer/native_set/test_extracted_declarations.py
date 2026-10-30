#!/usr/bin/env python3
"""Exercise the boundary between a typed ksym import and a cut eBPF callee."""
import argparse
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''target triple = "x86_64-unknown-linux-gnu"
@native_state = global i64 23, !source.related !2
@nested_state = global i64 71
declare !ebpfos.native.entry !0 !source.contract !1 void @native() section ".ksyms"
declare !source.contract !3 void @metadata_only() section ".ksyms"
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
!1 = !{ptr @native_state, ptr @metadata_only}
!2 = !{ptr @nested_state}
!3 = !{ptr @nested_state}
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
            assert '!source.contract' in native
            assert '@native_state =' in text and 'global i64 23' in text
            assert '@nested_state =' in text and 'global i64 71' in text
            assert 'ptr @native_state, ptr @metadata_only' in text
            assert 'declare !source.contract' in text
            subprocess.run(['opt-18', '-passes=verify', output/'0.bc', '-disable-output'], check=True)
            print(tool.name + ': native import preserved; cut ordinary callee unresolved PASS')
