#!/usr/bin/env python3
"""Host ELF/LLVM diagnostic for native address symbols; no execution claim."""
import argparse
from pathlib import Path
import os
import subprocess

HERE = Path(__file__).resolve().parent
SOURCE = '''
extern unsigned char address_marker[], allocated_zero[], allocated_full[];
extern unsigned char wrong_marker[], undefined_marker[];
extern unsigned char scalar_marker;
unsigned long address_value(void) { return (unsigned long)address_marker; }
unsigned char read_address(void) { return *(volatile unsigned char *)address_marker; }
void write_address(unsigned char value) { *(volatile unsigned char *)address_marker = value; }
unsigned long other_values(void) {
 return (unsigned long)allocated_zero + (unsigned long)allocated_full +
 (unsigned long)&scalar_marker + (unsigned long)wrong_marker + (unsigned long)undefined_marker;
}
'''
ASSEMBLY = '''
.section .data,"aw",@progbits
.globl address_marker, allocated_zero, allocated_full, scalar_marker, wrong_marker
address_marker: .byte 7
.type allocated_zero,@object
allocated_zero:
.size allocated_zero,0
.type allocated_full,@object
allocated_full: .quad 9
.size allocated_full,8
scalar_marker: .byte 13
wrong_marker: .byte 17
.section .note.GNU-stack,"",@progbits
'''

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve(); work.mkdir(parents=True, exist_ok=True)
    def run(*command, **kwargs):
        subprocess.run(list(map(str, command)), check=True, **kwargs)
    flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs',
                                    'core', 'object', 'irreader', '--system-libs'], text=True).split()
    run('clang++', '-O2', HERE / 'test_address_symbols.cpp', '-o', work / 'check', *flags)
    (work / 'source.c').write_text(SOURCE); (work / 'labels.S').write_text(ASSEMBLY)
    run('clang', '-O1', '-g', '-fno-pic', '-fno-pie', '-c', work / 'source.c', '-o', work / 'source.o')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    run('clang', '-c', work / 'labels.S', '-o', work / 'labels.o')
    run('ld.lld', '-e', 'address_value', '--unresolved-symbols=ignore-all',
        work / 'source.o', work / 'labels.o', '-o', work / 'image')
    run('pahole', '-J', work / 'image')
    run(work / 'check', '--symbols', work / 'image', work / 'symbols.tsv')
    symbols = dict(line.split() for line in (work / 'symbols.tsv').read_text().splitlines())
    symbols['wrong_marker'] = f"{int(symbols['wrong_marker'], 16) + 1:x}"
    symbols['undefined_marker'] = 'deadbeef'
    (work / 'symbols.tsv').write_text(''.join(f'{name}\t{value}\n' for name, value in symbols.items()))
    env = {**os.environ, 'EBPFOS_ROUTE_RUNTIME_BTF': str(work / 'image'),
           'EBPFOS_NATIVE_ADDRESSES': str(work / 'symbols.tsv')}
    run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
        '-passes=ebpfos-native-globals,verify', work / 'source.bc', '-o', work / 'fixed.bc', env=env)
    run(work / 'check', '--check', work / 'fixed.bc', work / 'symbols.tsv')

if __name__ == '__main__':
    main()
