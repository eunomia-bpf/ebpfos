#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check retained call-site stack facts with the existing SSA/CFG transport proof."""
import argparse
from pathlib import Path
import subprocess
import tempfile


def run(argv):
    result = subprocess.run(list(map(str, argv)), capture_output=True, text=True, timeout=90)
    assert not result.returncode, result.stdout + result.stderr
    return result.stdout


BASE = '''target triple = "x86_64-unknown-linux-gnu"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata, i64)
declare void @action()
declare i32 @status_action(i32)
declare void @opaque()
define i32 @transport(i1 %mode, i32 %value, ptr %escape) {
entry: br i1 %mode, label %left, label %right
left:
  %a = call i64 @llvm.read_register.i64(metadata !0)
  call void @action() #0
  br label %join
right:
  %b = call i64 @llvm.read_register.i64(metadata !0)
  %status = call i32 @status_action(i32 %value) #0
  br label %join
join:
  %sp = phi i64 [%a, %left], [%b, %right]
  %result = phi i32 [0, %left], [%status, %right]
  call void @llvm.write_register.i64(metadata !0, i64 %sp)
  ret i32 %result
}
attributes #0 = { "ebpfos.asm.stack-identity" }
!0 = !{!"rsp"}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--query', type=Path, required=True)
    args = parser.parse_args()
    cases = [
        ('merged_calls', BASE, 1),
        ('one_call_unproved', BASE.replace('call void @action() #0', 'call void @action()'), 0),
        ('all_calls_unproved', BASE.replace(' #0\n', '\n'), 0),
        ('stack_observed', BASE.replace('call void @action() #0', 'store i64 %a, ptr %escape\n  call void @action() #0'), 0),
        ('other_effect', BASE.replace('br label %join\nright:', 'call void @opaque()\n  br label %join\nright:'), 0),
        ('dynamic_alloca', BASE.replace('call void @action() #0', '%scratch = alloca i8, i32 %value\n  call void @action() #0'), 0),
        ('different_register', BASE.replace('!"rsp"', '!"rbp"'), 0),
        ('changed_restore', BASE.replace('i64 %sp)\n', 'i64 0)\n'), 0),
        ('noreturn_target', BASE.replace('declare void @action()', 'declare void @action() noreturn'), 0),
        ('returns_twice_target', BASE.replace('declare void @action()', 'declare void @action() returns_twice'), 0),
        ('naked_target', BASE.replace('declare void @action()', 'declare void @action() naked'), 0),
        ('non_C_ABI', BASE.replace('declare void @action()', 'declare fastcc void @action()').replace('call void @action()', 'call fastcc void @action()'), 0),
        ('noreturn_site', BASE.replace('attributes #0 = {', 'attributes #0 = { noreturn'), 0),
        ('returns_twice_site', BASE.replace('attributes #0 = {', 'attributes #0 = { returns_twice'), 0),
        ('unrelated_stack_read', BASE.replace('entry: br', 'entry:\n  %observed = call i64 @llvm.read_register.i64(metadata !0)\n  store i64 %observed, ptr %escape\n  br'), 1),
    ]
    with tempfile.TemporaryDirectory(prefix='native-stack-facts-') as temp:
        work = Path(temp)
        for label, text, expected in cases:
            before, after = work/(label+'.ll'), work/(label+'-after.ll')
            before.write_text(text)
            count = int(run([args.query.resolve(), before, after]).strip())
            assert count == expected, (label, count, expected)
            changed = after.read_text()
            assert 'call void @action()' in changed or 'call fastcc void @action()' in changed, label
            assert 'call i32 @status_action(i32 %value)' in changed, label
            if expected:
                assert 'call void @llvm.write_register' not in changed, label
                if label == 'unrelated_stack_read':
                    assert 'call i64 @llvm.read_register' in changed, label
                else:
                    assert 'call i64 @llvm.read_register' not in changed, label
                again = work/(label+'-again.ll')
                assert int(run([args.query.resolve(), after, again]).strip()) == 0, label
            else:
                assert 'call void @llvm.write_register' in changed, label
            print(label+' PASS')


if __name__ == '__main__':
    main()
