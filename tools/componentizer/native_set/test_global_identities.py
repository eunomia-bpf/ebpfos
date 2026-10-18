#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host controls for typed allocation identity; no guest or source fixture."""
import argparse
import os
from pathlib import Path
import shlex
import subprocess


def run(*args):
    subprocess.run(list(map(str, args)), check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--plugin', type=Path,
                        help='also check identity-only packet callback imports')
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[3]
    source = Path(__file__).with_suffix('.cpp')
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    binary = work / 'global-identities'
    run('clang++-18', *flags, '-std=c++17', '-I'+str(root/'kernel/tools/lib'),
        '-I'+str(root/'kernel/tools/include'), source, '-l:libbpf.so.1', '-lelf', '-lz',
        '-o', binary)
    cases = ['static_eq', 'static_ne', 'static_wrong_debug', 'static_duplicate_symbol',
             'static_wrong_size', 'static_global_symbol', 'static_nonalloc',
             'static_tls', 'static_executable', 'static_undefined']
    for name in cases:
        section = '.section .rodata,"a",@progbits'
        if name == 'static_nonalloc':
            section = '.section .private_data,"",@progbits'
        elif name == 'static_tls':
            section = '.section .tdata,"awT",@progbits'
        elif name == 'static_executable':
            section = '.text'
        binding = '.globl' if name == 'static_global_symbol' else '.local'
        size = 8 if name == 'static_wrong_size' else 16
        text = (f'{section}\n{binding} operations\n.type operations,@object\n'
                f'operations: .zero {size}\n.size operations,{size}\n')
        if name == 'static_undefined':
            text = '.data\n.quad operations\n'
        assembly = work / (name+'.s')
        assembly.write_text(text)
        obj = work / (name+'.o')
        run('llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj', assembly, '-o', obj)
        objects = [obj]
        if name == 'static_duplicate_symbol':
            other = work / (name+'-other.o')
            run('llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj', assembly, '-o', other)
            objects.append(other)
        run('ld.lld-18', '-shared', *objects, '-o', work/(name+'.elf'))
    run(binary, work, work)
    if args.plugin:
        packet_controls(work, args.plugin.resolve())


def packet_controls(work, plugin):
    schema = '''struct operations {
 long (*call)(long,long,long,long,long,long); long flag;
};
extern long original(long,long,long,long,long,long);
const struct operations operations = { original, 7 };
'''
    image = work/'packet-image.c'
    image.write_text(schema + 'long physical(long a,long b,long c,long d,void*p){return a;}\n')
    run('clang-18', '-O0', '-g', '-target', 'bpf', '-c', image,
        '-o', work/'packet-image.o')
    definition = work/'packet.def'
    definition.write_text('NATIVE_FUNCTION(original, physical, 0)\n')
    env = {**os.environ, 'EBPFOS_TYPE_BTF': str(work/'packet-image.o'),
           'EBPFOS_NATIVE_SET': str(definition)}
    cases = [
        ('identity', 'return p==&operations;', '', True),
        ('live_call', 'return (p==&operations)+original(1,2,3,4,5,6);', '', False),
        ('field_read', 'return operations.flag;', '', False),
        ('field_call', 'return operations.call(1,2,3,4,5,6);', '', False),
        ('escape', 'return (long)&operations;', '', False),
        ('retained', 'return p==&operations;', 'retain', False),
        ('wrong_layout', 'return p==&operations;', 'layout', False),
        ('missing_allocation', 'return p==&operations;', 'missing', False),
    ]
    for name, body, change, accepted in cases:
        source = schema
        if change=='layout':source=source.replace('long flag;', 'int flag;')
        if change=='missing':source=source.replace(' operations =', ' absent =')
        if change=='missing':body=body.replace('&operations', '&absent')
        if change=='retain':source+='const void *const __attribute__((used)) retained=&operations;\n'
        path=work/('packet-'+name+'.c');path.write_text(source+'long caller(void*p){'+body+'}\n')
        unit=path.with_suffix('.bc');output=work/('packet-'+name+'-after.bc')
        run('clang-18', '-O1', '-g', '-emit-llvm', '-c', path, '-o', unit)
        result=subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin),
            '-passes=ebpfos-native-set,verify', str(unit), '-o', str(output)],
            env=env,capture_output=True,text=True)
        assert (result.returncode==0)==accepted,(name,result.stdout,result.stderr)
        if accepted:
            ir=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
            line=next(line for line in ir.splitlines()if line.startswith('@operations ='))
            assert 'external' in line and 'section ".ksyms"' in line,line
            assert 'ebpfos.native.global.identity' in ir
            assert 'call ' not in '\n'.join(line for line in ir.splitlines()
                                           if '@original(' in line)
            assert '@physical(' not in ir,ir
        else:
            assert 'source ABI differs' in result.stderr,(name,result.stderr)
        print('packet_callback_'+name+' PASS',flush=True)


if __name__ == '__main__':
    main()
