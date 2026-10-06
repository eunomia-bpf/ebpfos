#!/usr/bin/env python3
"""Execute an ELF-bound value and reject raw memory access in stock KVM."""
import argparse
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SOURCE = '''
extern unsigned char __end_rodata[];
struct input { unsigned long expected; };
__attribute__((section("syscall"), used)) int program(struct input *input) {
#ifdef MEMORY
    return *(volatile unsigned char *)__end_rodata;
#else
    return input->expected != (unsigned long)__end_rodata;
#endif
}
__attribute__((section("license"), used)) char _license[] = "GPL";
'''

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plugin', 'checker', 'image', 'elf', 'libbpf', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve(); work.mkdir(parents=True, exist_ok=True)
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(*command, **kwargs):
        command = list(map(str, command)); commands.append(command)
        subprocess.run(command, check=True, **kwargs)
    run(args.checker.resolve(), '--symbols', args.elf.resolve(), work / 'symbols.tsv')
    symbols = dict(line.split() for line in (work / 'symbols.tsv').read_text().splitlines())
    expected = symbols['__end_rodata']
    # The fixture imports only this global; local ELF names can repeat.
    (work / 'symbols.tsv').write_text('__end_rodata\t' + expected + '\n')
    env = {**os.environ, 'EBPFOS_ROUTE_RUNTIME_BTF': str(args.elf.resolve()),
           'EBPFOS_NATIVE_ADDRESSES': str(work / 'symbols.tsv')}
    (work / 'source.c').write_text(SOURCE)
    for kind in ('value', 'memory'):
        run('clang', '-O1', '-g', '-emit-llvm', '-c',
            *(['-DMEMORY'] if kind == 'memory' else []),
            work / 'source.c', '-o', work / (kind + '.bc'))
        with (out / (kind + '-pass.log')).open('w') as log:
            run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-native-globals,verify', work / (kind + '.bc'),
                '-o', work / (kind + '-fixed.bc'), env=env, stderr=log)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            work / (kind + '-fixed.bc'), '-o', work / (kind + '.o'))
    (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    run('sh', HERE / 'test_address_symbols_kvm.sh', args.image.resolve(),
        work / 'value.o', work / 'memory.o', expected, args.libbpf.resolve(),
        work / 'guest', out / 'kvm')

if __name__ == '__main__':
    main()
