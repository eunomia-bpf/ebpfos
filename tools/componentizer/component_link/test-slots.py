#!/usr/bin/env python3
"""Orchestrate C++ cut/entry/slot/link; host parsing controls, no admission."""
import argparse
import csv
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--plugins', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    linker, splitter, plugins, build, out = [path.resolve() for path in
        (args.linker, args.splitter, args.plugins, args.build, args.out)]
    build.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run(name, *command, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        (out / (name + '.log')).write_text(' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        return result

    source = ROOT / 'experiments/lk-component-linker/slot-fixture.c'
    run('source', 'clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', build / 'source.bc')
    run('native', 'clang', '-O1', '-g', '-c', source, '-o', build / 'image.o')
    run('btf', 'pahole', '-J', build / 'image.o')
    names = ['lk_slot_first', 'lk_slot_second', 's_slot_mix']
    addresses, native = build / 'addresses.tsv', build / 'native.txt'
    addresses.write_text(''.join(name + '\t' + format(0x1000 + index * 0x1000, 'x') + '\n'
                                 for index, name in enumerate(names)))
    native.write_text('\n'.join(names) + '\n')
    run('cut', splitter, '--input', build / 'source.bc', '--out', build / 'cut', '--count', '3',
        '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
    rows = {row['function']: row for row in csv.DictReader((build / 'cut/functions.tsv').open(), delimiter='\t')}
    prepared = []
    for name in names:
        env = {**os.environ, 'EBPFOS_ROUTE_SYMBOL': name, 'EBPFOS_ROUTE_BTF': str(build / 'image.o'),
               'EBPFOS_ROUTE_NATIVE_ABI': str(build / 'source.bc')}
        env.pop('EBPFOS_ROUTE_COHORT', None)
        entry, slot = build / (name + '-entry.bc'), build / (name + '-slot.bc')
        run(name + '-entry', 'opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', rows[name]['unit'], '-o', entry, env=env)
        run(name + '-slot', 'opt', '-load-pass-plugin=' + str(plugins / 'route_slot.so'),
            '-passes=ebpfos-route-slot-program,verify', entry, '-o', slot, env=env)
        entry.unlink()
        prepared.append((name, slot))
    table = build / 'units.tsv'
    table.write_text('function\tunit\n' + ''.join(name + '\t' + str(path) + '\n' for name, path in prepared))
    manifest = build / 'manifest.json'
    manifest.write_text(json.dumps({'components': [{'id': 'slot-fixture', 'member_functions': names,
        'exports': [{'symbol': name} for name in names[:2]], 'imports': []}]}))
    run('link', linker, '--manifest', manifest, '--component', 'slot-fixture', '--units', table,
        '--compiled-entries', '--out', build / 'linked.bc', '--graph', out / 'calls.tsv',
        '--layout', out / 'layout.tsv', '--entries-out', out / 'entries.tsv',
        '--native-addresses', addresses, '--native-btf-functions', native)
    run('backend', 'llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', build / 'linked.bc', '-o', build / 'linked.o')
    run('disassembly', 'llvm-objdump', '-dr', build / 'linked.o')
    lib = ctypes.CDLL('libbpf.so.1')
    lib.bpf_object__open_file.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    lib.bpf_object__open_file.restype = ctypes.c_void_p
    lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
    lib.bpf_object__next_program.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    lib.bpf_object__next_program.restype = ctypes.c_void_p
    lib.bpf_object__close.argtypes = [ctypes.c_void_p]
    obj = lib.bpf_object__open_file(os.fsencode(build / 'linked.o'), None)
    assert not lib.libbpf_get_error(obj)
    sections = json.loads(run('sections', 'llvm-readobj', '--sections', '--elf-output-style=JSON',
                             build / 'linked.o').stdout)[0]['Sections']
    license = None
    for item in sections:
        section = item['Section']
        if section['Name']['Name'] == 'license':
            license = (build / 'linked.o').read_bytes()[section['Offset']:section['Offset'] + section['Size']].rstrip(b'\0')
    programs, program = 0, None
    while True:
        program = lib.bpf_object__next_program(obj, program)
        if not program:
            break
        programs += 1
    lib.bpf_object__close(obj)
    report = {'programs_in_object': programs, 'license': license.decode() if license else None,
              'admitted': None, 'executed': None, 'composed_busybox': None}
    (out / 'host.json').write_text(json.dumps(report, indent=2) + '\n')
    assert programs == 2 and license == b'GPL', report
    shutil.copyfile(manifest, out / 'manifest.json')
    print('LK_CPP_SLOTS_HOST_PASS two real context entries, GPL license, one member set; no KVM admission claim')


if __name__ == '__main__':
    main()
