#!/usr/bin/env python3
"""Link actual pointer publishers without aliasing private result storage."""
import argparse
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess

SOURCE = '''
struct node { unsigned long value; struct node *next; };
struct other { unsigned long values[3]; };
__attribute__((noinline)) struct node *first(struct node *p, int choose) {
    return choose ? p : (void *)0;
}
__attribute__((noinline)) struct other *second(struct other *p, int choose) {
    return choose ? (void *)0 : p;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'plugins', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--bpftool', default='bpftool')
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    linker, plugins = args.linker.resolve(), args.plugins.resolve()
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    (work / 'source.c').write_text(SOURCE)
    run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    run('clang', '-g', '-O1', '-c', work / 'source.c', '-o', work / 'image.o')
    run('pahole', '-J', work / 'image.o')
    run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
    functions = json.loads((work / 'types.json').read_text())['functions']
    manifest = work / 'manifest.json'
    manifest.write_text(json.dumps({'components': [{'id': 'selected',
        'member_functions': ['first', 'second'], 'imports': [], 'exports': [
            {'symbol': name, 'btf': functions[name]} for name in ('first', 'second')]}]}))
    units = work / 'units.tsv'
    units.write_text('function\tunit\nfirst\tfirst.bc\nsecond\tsecond.bc\n')
    for name in ('first', 'second'):
        env = {**os.environ, 'EBPFOS_ROUTE_SYMBOL': name,
               'EBPFOS_ROUTE_BTF': str(work / 'image.o'),
               'EBPFOS_ROUTE_NATIVE_ABI': str(work / 'source.bc')}
        env.pop('EBPFOS_ROUTE_COHORT', None)
        run('opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', work / 'source.bc', '-o', work / (name + '.bc'), env=env)
        run('opt', '-load-pass-plugin=' + str(plugins / 'route_publish.so'),
            '-passes=ebpfos-route-publish-entry,verify', work / (name + '.bc'),
            '-o', work / (name + '.bc'), env=env)
    command = ['--manifest', manifest, '--component', 'selected', '--units', units,
               '--compiled-entries', '--out', work / 'linked.bc', '--graph', out / 'calls.tsv',
               '--layout', out / 'layout.tsv', '--entry-pairs-out', out / 'pairs.tsv',
               '--public-api-out', out / 'public.tsv']
    if args.before:
        before = run(args.before.resolve(), *command, ok=False)
        assert before.returncode and 'duplicate state needs binding: ebpfos_result' in before.stderr
        (out / 'before-refusal.log').write_text(before.stderr)
    run(linker, *command)
    public = list(csv.DictReader((out / 'public.tsv').open(), delimiter='\t'))
    maps = [row['symbol'] for row in public if row['kind'] == '.maps']
    assert len(maps) == 2 and len(set(maps)) == 2
    assert all(name.startswith('ebpfos_result_') for name in maps)
    names = ','.join(row['symbol'] for row in public)
    run('opt', '-passes=internalize,globaldce,verify', '-internalize-public-api-list=' + names,
        work / 'linked.bc', '-o', work / 'final.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'final.bc', '-o', work / 'linked.o')
    run(linker, '--manifest', manifest, '--component', 'selected', '--linked-object', work / 'linked.o',
        '--entry-pairs', out / 'pairs.tsv', '--image-btf', work / 'image.o', '--plan-out', out / 'object-plan.json')
    lib = ctypes.CDLL('libbpf.so.1')
    lib.bpf_object__open_file.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    lib.bpf_object__open_file.restype = ctypes.c_void_p
    lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
    lib.bpf_object__close.argtypes = [ctypes.c_void_p]
    lib.bpf_object__next_map.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    lib.bpf_object__next_map.restype = ctypes.c_void_p
    lib.bpf_map__name.argtypes, lib.bpf_map__name.restype = [ctypes.c_void_p], ctypes.c_char_p
    obj = lib.bpf_object__open_file(bytes(work / 'linked.o'), None)
    assert obj and not lib.libbpf_get_error(obj)
    try:
        actual, current = [], None
        while True:
            current = lib.bpf_object__next_map(obj, current)
            if not current:
                break
            actual.append(lib.bpf_map__name(current).decode())
        assert sorted(actual) == sorted(maps), actual
    finally:
        lib.bpf_object__close(obj)
    # Binary BTF/CO-RE must retain the different pointees, not just two names.
    btf_dump = json.loads(run(args.bpftool, '-j', 'btf', 'dump', 'file', work / 'linked.o', 'format', 'raw').stdout)
    types = {t['id']: t for t in btf_dump['types']}
    pointees = []
    for name in maps:
        variable = next(t for t in types.values() if t['kind'] == 'VAR' and t['name'] == name)
        definition = types[variable['type_id']]
        value_pointer = next(m for m in definition['members'] if m['name'] == 'value')
        value = types[types[value_pointer['type_id']]['type_id']]
        pointer = types[value['members'][0]['type_id']]
        target = types[pointer['type_id']]
        while target['kind'] in ('TYPE_TAG', 'CONST', 'VOLATILE', 'TYPEDEF'):
            target = types[target['type_id']]
        pointees.append((target['name'], target['size']))
    assert sorted(pointees) == [('node', 16), ('other', 24)], pointees
    sections = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--sections', work / 'linked.o').stdout)[0]['Sections']
    assert sum(s['Section']['Name']['Name'] == '.maps' for s in sections) == 1
    # Input order does not change identities or compiler output.
    reference = (work / 'linked.bc').read_bytes()
    units.write_text('function\tunit\nsecond\tsecond.bc\nfirst\tfirst.bc\n')
    run(linker, *command)
    assert (work / 'linked.bc').read_bytes() == reference
    (out / 'summary.json').write_text(json.dumps({'maps': maps, 'pointees': pointees,
        'opened_programs': 2, 'global_members': 0, 'static_members': 2,
        'planned_duplication': 1.0, 'scope_joins': 0, 'programs_loaded': 0,
        'admitted_functions': 0, 'per_call_cost': None, 'composed_count': 0}, indent=2) + '\n')
    print('LK_PRIVATE_STORAGE_HOST_PASS two pointer entries/maps, different pointees, one .maps section, stable order; programs_loaded=0 admitted=0 costs=unmeasured composed=0')


if __name__ == '__main__':
    main()
