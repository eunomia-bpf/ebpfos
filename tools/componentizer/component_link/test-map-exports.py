#!/usr/bin/env python3
"""Exercise linked map retention with ordinary LLVM codegen and libbpf."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import subprocess


SOURCE = r'''
struct map_definition {
    int (*type)[2]; int (*max_entries)[1]; unsigned *key; unsigned long *value;
};
struct map_definition first_map __attribute__((section(".maps"), used));
struct map_definition second_map __attribute__((section(".maps"), used));
static void *(*lookup)(void *, const void *) = (void *)1;
__attribute__((noinline)) unsigned long first(void) {
    unsigned key = 0; unsigned long *value = lookup(&first_map, &key);
    return value ? *value : 0;
}
__attribute__((noinline)) unsigned long second(void) {
    unsigned key = 0; unsigned long *value = lookup(&second_map, &key);
    return value ? *value : 0;
}
__attribute__((section("syscall"), used)) int first_entry(void *ctx) { return first(); }
__attribute__((section("syscall"), used)) int second_entry(void *ctx) { return second(); }
char fixture_license[] __attribute__((section("license"), used)) = "GPL";
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if result.returncode:
            raise RuntimeError(logs[-1])
        return result.stdout

    (work / 'source.c').write_text(SOURCE)
    (work / 'members.txt').write_text('first\nsecond\n')
    (out / 'inventory.tsv').write_text('function\nfirst\nsecond\n')
    run('clang', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
        work / 'source.c', '-o', work / 'source.bc')
    lib = ctypes.CDLL('libbpf.so.1')
    lib.bpf_object__open_file.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    lib.bpf_object__open_file.restype = ctypes.c_void_p
    lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
    lib.bpf_object__close.argtypes = [ctypes.c_void_p]
    lib.bpf_object__next_map.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    lib.bpf_object__next_map.restype = ctypes.c_void_p
    lib.bpf_map__name.argtypes, lib.bpf_map__name.restype = [ctypes.c_void_p], ctypes.c_char_p
    lib.bpf_object__next_program.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    lib.bpf_object__next_program.restype = ctypes.c_void_p

    def build(linker, label, public_table):
        linked, obj = work / (label + '.bc'), work / (label + '.o')
        command = [linker.resolve(), '--input', work / 'source.bc', '--members', work / 'members.txt',
                   '--entry', 'first_entry', '--entry', 'second_entry', '--out', linked,
                   '--graph', out / (label + '-calls.tsv'), '--layout', out / (label + '-layout.tsv')]
        if public_table:
            command += ['--public-api-out', out / 'public-api.tsv']
        run(*command)
        public = ['first', 'second', 'first_entry', 'second_entry', 'fixture_license']
        if public_table:
            public = [row['symbol'] for row in csv.DictReader((out / 'public-api.tsv').open(), delimiter='\t')]
            assert set(public) == {'first', 'second', 'first_entry', 'second_entry',
                                   'fixture_license', 'first_map', 'second_map'}
        run('opt', '-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=' + ','.join(public), linked, '-o', linked)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', linked, '-o', obj)
        sections = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--sections', obj))[0]['Sections']
        map_sections = sum(row['Section']['Name']['Name'] == '.maps' for row in sections)
        opened = lib.bpf_object__open_file(bytes(obj), None)
        error = lib.libbpf_get_error(opened)
        maps, programs = [], 0
        if opened and not error:
            try:
                current = None
                while True:
                    current = lib.bpf_object__next_map(opened, current)
                    if not current:
                        break
                    maps.append(lib.bpf_map__name(current).decode())
                current = None
                while True:
                    current = lib.bpf_object__next_program(opened, current)
                    if not current:
                        break
                    programs += 1
            finally:
                lib.bpf_object__close(opened)
        return dict(map_sections=map_sections, open_error=error, maps=maps, programs=programs)

    summary = {}
    if args.before:
        summary['before'] = build(args.before, 'before', False)
        assert summary['before']['map_sections'] == 2 and summary['before']['open_error'], summary
    summary['after'] = build(args.linker, 'after', True)
    assert summary['after'] == dict(map_sections=1, open_error=0,
                                   maps=['first_map', 'second_map'], programs=2), summary
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('LK_MAP_EXPORTS_HOST_PASS two retained maps in one ELF section, C++ public API survives internalization; stock admission/execution unmeasured')


if __name__ == '__main__':
    main()
