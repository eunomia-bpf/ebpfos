#!/usr/bin/env python3
"""MC wrapper proof, exclusions, native random differentials and BPF codegen."""
import argparse
import csv
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
REGS = ['rbp', 'rdi', 'rsi', 'rdx', 'rcx', 'rax', 'r8', 'r9', 'r10', 'r11']
SAVE = ['pushq %' + reg for reg in REGS]
RESTORE = ['popq %' + reg for reg in reversed(REGS)]
WRAPPERS = {
    'wrapper': SAVE[:1] + ['movq %rsp,%rbp'] + SAVE[1:] + ['call effect'] + RESTORE + ['retq'],
    'permuted': list(reversed(SAVE)) + ['call effect'] + list(reversed(RESTORE)) + ['retq'],
    'unsaved': SAVE[:5] + SAVE[6:] + ['call effect'] + RESTORE[:4] + RESTORE[5:] + ['retq'],
    'imbalance': SAVE + ['call effect'] + RESTORE[:-1] + ['retq'],
    'wrong_restore': SAVE + ['call effect'] + RESTORE[:-1] + ['popq %rax', 'retq'],
    'write': SAVE + ['movq $1,(%rdi)', 'call effect'] + RESTORE + ['retq'],
    'arithmetic': SAVE + ['call effect', 'addq $1,%rax'] + RESTORE + ['retq'],
    'two_calls': SAVE + ['call effect', 'call effect'] + RESTORE + ['retq'],
    'addend': SAVE + ['call effect+4'] + RESTORE + ['retq'],
    'argument': SAVE + ['call with_argument'] + RESTORE + ['retq'],
    'value': SAVE + ['call with_result'] + RESTORE + ['retq'],
    'noreturn': SAVE + ['call never_returns'] + RESTORE + ['retq'],
    'unknown': SAVE + ['call absent'] + RESTORE + ['retq'],
    'mutable': SAVE + ['call effect'] + RESTORE + ['retq'],
    'ret_pop': SAVE + ['call effect'] + RESTORE + ['retq $8'],
}


def fixture():
    lines = ['target triple = "x86_64-pc-linux-gnu"']
    for name, instructions in WRAPPERS.items():
        for text in [f'.section .text.{name},"ax",@progbits',
                     '.globl ' + name, '.type ' + name + ',@function', name + ':',
                     *instructions, '.size ' + name + ',.-' + name]:
            lines.append('module asm "' + text.replace('"', '\\22') + '"')
    lines += ['declare void @effect()', 'declare void @with_argument(i64)',
              'declare i64 @with_result()', 'declare void @never_returns() noreturn',
              'declare i64 @llvm.read_register.i64(metadata)',
              'declare void @llvm.write_register.i64(metadata, i64)']
    for name in [*WRAPPERS, 'live']:
        good = name in ('wrapper', 'permuted', 'live')
        function = 'good_' + name if good else 'bad_' + name
        target = 'wrapper' if name == 'live' else name
        constraint = '={rsp},0' if name == 'permuted' else '={rsp},{rsp}'
        lines.append(f'''define i64 @{function}(i64 %x, i64 %y) {{
 %sp = call i64 @llvm.read_register.i64(metadata !0)
 %out = call i64 asm sideeffect " callq {target} ", "{constraint},~{{dirflag}},~{{fpsr}},~{{flags}}"(i64 %sp)
 call void @llvm.write_register.i64(metadata !0, i64 %out)
 %v = xor i64 %x, %y
 %r = add i64 %v, {'%out' if name == 'live' else '%x'}
 ret i64 %r
}}''')
    lines += ['!0 = !{!"rsp"}', '!ebpfos.static.calls = !{!1}',
              '!1 = !{!"mutable", !"key", !2}', '!2 = !{}']
    return '\n'.join(lines)

HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
uint64_t state, calls;
void effect(void) {
  state = (state ^ (state >> 7)) * 0x9e3779b97f4a7c15ULL + 13;
  state ^= (uintptr_t)__builtin_return_address(0);
  ++calls;
  __asm__ volatile("" ::: "rax","rcx","rdx","rsi","rdi","r8","r9","r10","r11","cc");
}
uint64_t original_good_wrapper(uint64_t,uint64_t), lifted_good_wrapper(uint64_t,uint64_t);
uint64_t original_good_permuted(uint64_t,uint64_t), lifted_good_permuted(uint64_t,uint64_t);
int main(void) {
 uint64_t seed=7;
 uint64_t (*original[])(uint64_t,uint64_t)={original_good_wrapper,original_good_permuted};
 uint64_t (*lifted[])(uint64_t,uint64_t)={lifted_good_wrapper,lifted_good_permuted};
 for(unsigned i=0;i<10000;++i) {
  seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
  for(unsigned f=0;f<2;++f) {
   uint64_t x=seed,y=~seed+(uint64_t)i;
   state=seed;calls=0;uint64_t a=original[f](x,y),s=state;
   if(calls!=1)return 1;
   state=seed;calls=0;uint64_t b=lifted[f](x,y);
   if(a!=b||a!=(x^y)+x||state!=s||calls!=1) {
    fprintf(stderr,"CALL mismatch wrapper=%u case=%u\n",f,i);return 2;
   }
  }
 }
 puts("STACK_CALL_NATIVE_PASS comparisons=20000 effects=exactly_once registers/live_values/SP/callee_return_site");
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--splitter', type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    (work / 'table.tsv').write_text('')
    env = {**os.environ, 'P_X86_TABLE': str(work / 'table.tsv')}
    flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs',
        'core', 'passes', 'mc', 'mcparser', 'mcdisassembler', 'object', 'irreader',
        'bitwriter', '--system-libs'], text=True).split()
    def run(*args):
        subprocess.run(list(map(str, args)), check=True, cwd=ROOT, env=env)
    for name, source in [('module_asm', HERE / 'module_asm.cpp'),
                         ('lifter', ROOT / 'tools/componentizer/plan/x86_ir_pass.cpp')]:
        run('clang++', '-O2', '-shared', '-fPIC', source, '-o', work / (name + '.so'),
            *flags, '-Wl,-z,defs')
    run('clang++', '-O2', HERE / 'test-stack-calls.cpp', '-o', work / 'check', *flags)
    (work / 'fixture.ll').write_text(fixture())
    run('opt', '-load-pass-plugin=' + str(work / 'module_asm.so'),
        '-passes=ebpfos-module-asm-return,verify', work / 'fixture.ll', '-o', work / 'annotated.bc')
    run(work / 'check', 'annotated', work / 'annotated.bc', work / 'annotated-copy.bc')
    run('opt', '-load-pass-plugin=' + str(work / 'lifter.so'),
        '-passes=p-x86-lower,verify', work / 'annotated-copy.bc', '-o', work / 'lifted.bc')
    run(work / 'check', 'lifted', work / 'lifted.bc', work / 'lifted-native.bc')
    run(work / 'check', 'original', work / 'fixture.ll', work / 'original-native.bc')
    (work / 'harness.c').write_text(HARNESS)
    run('clang', '-O2', '-c', work / 'original-native.bc', '-o', work / 'original.o')
    run('clang', '-O2', '-c', work / 'lifted-native.bc', '-o', work / 'lifted.o')
    # Unused negative wrappers have separate ELF sections. Let the native
    # linker discard them; no missing symbol is executed or stubbed.
    run('clang', '-O2', work / 'harness.c', work / 'original.o', work / 'lifted.o',
        '-Wl,--gc-sections', '-o', work / 'execute')
    run(work / 'execute')
    # Exercise the .S path separately: the ELF has linked CALL displacements,
    # while this source module has no assembly definitions or relocations.
    run(work / 'check', 'external-source', work / 'fixture.ll', work / 'external-source.bc')
    subprocess.run(['opt', '-load-pass-plugin=' + str(work / 'module_asm.so'),
        '-passes=ebpfos-module-asm-return,verify', str(work / 'external-source.bc'),
        '-o', str(work / 'external-annotated.bc')], check=True, cwd=ROOT,
        env={**env, 'EBPFOS_ROUTE_RUNTIME_BTF': str(work / 'execute')})
    run(work / 'check', 'annotated', work / 'external-annotated.bc', work / 'external-copy.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'lifted-native.bc', '-o', work / 'lifted-bpf.o')
    if args.splitter:
        splitter = args.splitter.resolve()
        (work / 'addresses.tsv').write_text('wrapper\t1234\n')
        (work / 'btf-functions.txt').write_text('') # MC ABI is known; native BTF absent.
        common = [splitter, '--input', work / 'annotated.bc', '--out', work / 'cut']
        run(*common)
        with (work / 'cut/functions.tsv').open() as stream:
            row = next(row for row in csv.DictReader(stream, delimiter='\t')
                       if row['function'] == 'good_wrapper')
        (work / 'selection.txt').write_text(row['id'] + '\n')
        run(*common, '--selection-file', work / 'selection.txt', '--cut-native-callees',
            '--native-addresses', work / 'addresses.tsv', '--native-btf-functions', work / 'btf-functions.txt')
        with (work / 'cut/functions.tsv').open() as stream:
            row = next(row for row in csv.DictReader(stream, delimiter='\t')
                       if row['function'] == 'good_wrapper')
        run(work / 'check', 'cut', row['unit'], work / 'unused.bc')
        run('opt', '-load-pass-plugin=' + str(work / 'lifter.so'),
            '-passes=p-x86-lower,verify', row['unit'], '-o', work / 'cut-lifted.bc')
        run(work / 'check', 'cut-lifted', work / 'cut-lifted.bc', work / 'unused.bc')
    print('STACK_CALL_PASS 2 closed/1 live lifted; 13 unsupported wrappers retained; BPF CALL emitted')


if __name__ == '__main__':
    main()
