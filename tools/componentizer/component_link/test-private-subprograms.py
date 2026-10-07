#!/usr/bin/env python3
"""Observe real MC-lowered private helper symbols/BTF without ELF repairs."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import subprocess

SOURCE = r'''
typedef unsigned long long u64;
struct sample { u64 high, low, divisor, quotient, remainder; };
__attribute__((section("syscall"), used, visibility("hidden"))) int division(struct sample *p) {
    if (!p->divisor || p->high >= p->divisor) return -22;
    u64 quotient, remainder;
    __asm__("divq %2" : "=a"(quotient), "=d"(remainder)
                     : "rm"(p->divisor), "0"(p->low), "1"(p->high));
    p->quotient = quotient; p->remainder = remainder;
    return 0;
}
char lk_license[] __attribute__((section("license"), used)) = "GPL";
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plugin', 'lifter', 'btf-versions', 'build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    plugin, lifter, btf, work, out = [p.resolve() for p in
        (args.plugin, args.lifter, args.btf_versions, args.build, args.out)]
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if result.returncode:
            raise RuntimeError(logs[-1])
        return result

    (work / 'source.c').write_text(SOURCE)
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    # Source visibility still applies to native compilation. The BPF export
    # below must instead survive libbpf's hidden-symbol-to-static conversion.
    run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-component-subprograms,verify',
        work / 'source.bc', '-o', work / 'native.bc')
    native = run('llvm-dis', work / 'native.bc', '-o', '-').stdout
    assert 'define hidden' in native and '@division(' in native
    (work / 'empty-table.tsv').write_text('')
    env = {**os.environ, 'P_X86_TABLE': str(work / 'empty-table.tsv')}
    run('opt', '-load-pass-plugin=' + str(lifter), '-passes=p-x86-lower,verify',
        work / 'source.bc', '-o', work / 'before.bc', env=env)
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'before.bc', '-o', work / 'before.o')
    run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-component-subprograms,verify',
        work / 'before.bc', '-o', work / 'after.bc')
    run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-component-subprograms,verify',
        work / 'after.bc', '-o', work / 'repeated.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'after.bc', '-o', work / 'after.o')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'repeated.bc', '-o', work / 'repeated.o')
    assert (work / 'after.o').read_bytes() == (work / 'repeated.o').read_bytes()

    def executable(path):
        report = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--sections', '--symbols', path).stdout)[0]
        function_names = {item['Symbol']['Name']['Name']: item['Symbol']['Binding']['Name']
            for item in report['Symbols'] if item['Symbol']['Type']['Name'] == 'Function'}
        data = {}
        for item in report['Sections']:
            section = item['Section']
            if any(flag['Name'] == 'SHF_EXECINSTR' for flag in section['Flags']['Flags']):
                name = section['Name']['Name']
                dump = work / ('dump-' + str(section['Index']))
                # Dump bytes for diagnostics only. Neither input nor emitted
                # object is changed or reconstructed by Python or objcopy.
                run('llvm-objcopy', '--dump-section', name + '=' + str(dump), path)
                data[name] = dump.read_bytes()
                dump.unlink()
        return function_names, data

    before, before_bytes = executable(work / 'before.o')
    after, after_bytes = executable(work / 'after.o')
    assert before_bytes == after_bytes
    before_symbols = run('llvm-readelf', '--symbols', '--wide', work / 'before.o').stdout
    after_symbols = run('llvm-readelf', '--symbols', '--wide', work / 'after.o').stdout
    assert any('GLOBAL HIDDEN' in line and line.rstrip().endswith('division')
               for line in before_symbols.splitlines())
    assert any('GLOBAL DEFAULT' in line and line.rstrip().endswith('division')
               for line in after_symbols.splitlines())
    assert 'p.lift.div64' not in before and after['p.lift.div64'] == 'Local'
    run(btf, '--btf', work / 'after.o', '--out', out / 'btf.json')
    types = json.loads((out / 'btf.json').read_text())
    assert 'p.lift.div64' in types['functions']
    lib = ctypes.CDLL('libbpf.so.1')
    lib.bpf_object__open_file.argtypes, lib.bpf_object__open_file.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
    lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
    lib.bpf_object__close.argtypes = [ctypes.c_void_p]
    obj = lib.bpf_object__open_file(bytes(work / 'after.o'), None)
    assert obj and not lib.libbpf_get_error(obj)
    lib.bpf_object__close(obj)
    # Catch the observed kernel BTF rejection: even a static defined FUNC
    # requires named parameters. Read the emitted binary through libbpf.
    class BtfType(ctypes.Structure):
        _fields_ = [('name_off', ctypes.c_uint32), ('info', ctypes.c_uint32),
                    ('type_id', ctypes.c_uint32)]

    class BtfParam(ctypes.Structure):
        _fields_ = [('name_off', ctypes.c_uint32), ('type_id', ctypes.c_uint32)]

    lib.btf__parse_elf.argtypes, lib.btf__parse_elf.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
    lib.btf__type_by_id.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    lib.btf__type_by_id.restype = ctypes.POINTER(BtfType)
    lib.btf__name_by_offset.argtypes, lib.btf__name_by_offset.restype = [ctypes.c_void_p, ctypes.c_uint32], ctypes.c_char_p
    lib.btf__free.argtypes = [ctypes.c_void_p]
    binary = lib.btf__parse_elf(bytes(work / 'after.o'), None)
    assert binary and not lib.libbpf_get_error(binary)
    helper = lib.btf__type_by_id(binary, types['functions']['p.lift.div64'][0]['btf_id']).contents
    assert helper.info & 0xffff == 0  # BTF_FUNC_STATIC
    prototype = lib.btf__type_by_id(binary, helper.type_id).contents
    parameters = (BtfParam * (prototype.info & 0xffff)).from_address(
        ctypes.addressof(prototype) + ctypes.sizeof(BtfType))
    assert [lib.btf__name_by_offset(binary, p.name_off) for p in parameters] == [b'arg0', b'arg1', b'arg2', b'arg3']
    lib.btf__free(binary)
    (out / 'inventory.tsv').write_text('function\ndivision\n')
    (out / 'symbols.json').write_text(json.dumps({'before': before, 'after': after,
        'executable_sections_identical': True, 'repeated_object_identical': True}, indent=2) + '\n')
    print('LK_PRIVATE_SUBPROGRAMS_HOST_PASS actual MC DIV64 helper gains local FUNC and lowered-ABI BTF; executable bytes identical; repeated pass identical; no KVM claim')


if __name__ == '__main__':
    main()
