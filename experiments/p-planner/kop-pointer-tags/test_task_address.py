#!/usr/bin/env python3
"""Check numeric current uses without discarding its typed pointer uses."""
import argparse
import base64
import csv
import os
from pathlib import Path
import subprocess
import tempfile

ASM = 'movq %gs:${1:a}, $0'
CONSTRAINTS = '=r,i,~{dirflag},~{fpsr},~{flags}'
IR = '''target triple = "x86_64-linux-gnu"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n8:16:32:64-S128"
@current_task = external global ptr
@other = external global ptr

define i64 @flags_only() {
  %task = call i64 asm "ASM", "CONSTRAINTS"(ptr @current_task)
  %flags = or i64 %task, 1
  ret i64 %flags
}
define i64 @pointer_and_flags(ptr %out) {
  %task = call i64 asm "ASM", "CONSTRAINTS"(ptr @current_task)
  %flags = or i64 %task, 3
  store i64 %flags, ptr %out
  %pointer = inttoptr i64 %task to ptr
  %pid = load i32, ptr %pointer
  %wide = zext i32 %pid to i64
  ret i64 %wide
}
define i64 @other_address() {
  %task = call i64 asm "ASM", "CONSTRAINTS"(ptr @other)
  %flags = or i64 %task, 1
  ret i64 %flags
}
define i64 @pointer_offset() {
  %task = call i64 asm "ASM", "CONSTRAINTS"(ptr @current_task)
  %offset = add i64 %task, 8
  %pointer = inttoptr i64 %offset to ptr
  %value = load i64, ptr %pointer
  ret i64 %value
}
'''.replace('ASM', ASM).replace('CONSTRAINTS', CONSTRAINTS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='current-task-address-') as temp:
        work = Path(temp)
        (work / 'source.ll').write_text(IR)
        encode = lambda text: base64.b64encode(text.encode()).decode()
        for rule in ['current_task', 'kop_current_task']:
            row = ['1', 'asm', 'current', encode(ASM), encode(CONSTRAINTS),
                   encode('i64 (ptr)'), '0', 'call', '3', '1', '1', rule]
            (work / 'table.tsv').write_text('\t'.join(row) + '\n')
            env = dict(os.environ, P_X86_TABLE=str(work / 'table.tsv'),
                       P_X86_KOP_CURRENT_TASK_BTF_ID='42')
            subprocess.run(['opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                            '-passes=p-x86-lower,verify', '-S', work / 'source.ll',
                            '-o', work / 'lowered.ll'], env=env, check=True)
            text = (work / 'lowered.ll').read_text()
            sections = {name: text.split('@' + name + '(')[1].split('\n}')[0]
                        for name in ['flags_only', 'pointer_and_flags', 'other_address', 'pointer_offset']}
            for name in ['flags_only', 'pointer_and_flags']:
                assert 'call i64 inttoptr (i64 35 to ptr)()' in sections[name]
                assert 'or i64 %current.address' in sections[name]
            assert 'i64 158' not in sections['flags_only']
            assert '.byte' not in sections['flags_only']
            if rule == 'current_task':
                assert 'call ptr inttoptr (i64 158 to ptr)()' in sections['pointer_and_flags']
            else:
                assert '.byte' in sections['pointer_and_flags']
            assert 'i64 35' not in sections['other_address']
            assert 'i64 35' not in sections['pointer_offset']
    print('PASS: address arithmetic uses helper 35; pointer uses keep typed helper/KOperation; other origins unchanged')


if __name__ == '__main__':
    main()
