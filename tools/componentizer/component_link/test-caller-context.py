#!/usr/bin/env python3
"""Exercise C++ linkage-only retries with unchanged executable sections."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import shutil
import subprocess

SOURCE = '''
const volatile int values[4] = {3, 5, 7, 11};
__attribute__((noinline)) int picked(unsigned index) { return values[index]; }
__attribute__((section("syscall"))) int first(void *ctx) { return picked(1); }
__attribute__((section("syscall"))) int second(void *ctx) { return picked(3); }
'''
BOUNDARY = '''
__attribute__((noinline, section(".text"), btf_decl_tag("ebpfos.component.typed_entry")))
int published(unsigned value) { return value + 7; }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'work', 'out', 'btf-versions'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    linker, work, out = args.linker.resolve(), args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'controls.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    (work / 'source.c').write_text(SOURCE)
    run('clang', '-O2', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    (work / 'members.txt').write_text('picked\n')
    run(linker, '--input', work / 'source.bc', '--members', work / 'members.txt',
        '--entry', 'first', '--entry', 'second', '--out', work / 'global.bc',
        '--graph', out / 'calls.tsv', '--layout', out / 'global-layout.tsv')
    original = (work / 'global.bc').read_bytes()
    report = json.loads(run(linker, '--input', work / 'global.bc', '--caller-context-retry',
                            'picked', '--out', work / 'static.bc').stdout)
    assert report['caller_context_retry'] == 'picked' and report['admission'] == 'not_run'
    inventories = {}
    for variant in ('global', 'static'):
        run('opt', '-passes=verify', work / (variant + '.bc'), '-disable-output')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (variant + '.bc'),
            '-o', work / (variant + '.o'))
        run(args.btf_versions.resolve(), '--btf', work / (variant + '.o'),
            '--out', out / (variant + '-btf.json'))
        inventories[variant] = json.loads((out / (variant + '-btf.json')).read_text())['functions']
        elf = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--symbols',
                            work / (variant + '.o')).stdout)[0]['Symbols']
        funcs = {r['Symbol']['Name']['Name']: r['Symbol'] for r in elf
                 if r['Symbol']['Type']['Name'] == 'Function'}
        assert funcs['picked']['Binding']['Name'] == ('Global' if variant == 'global' else 'Local')
        assert all(funcs[name]['Binding']['Name'] == 'Global' for name in ('first', 'second'))
        for section in ('.text', 'syscall'):
            run('llvm-objcopy', '--dump-section=' + section + '=' + str(work / (variant + section)),
                work / (variant + '.o'))
        run('clang', '-shared', '-fPIC', '-Wl,-Bsymbolic', work / (variant + '.bc'),
            '-o', work / (variant + '.so'))
        lib = ctypes.CDLL(str(work / (variant + '.so')))
        for name, expected in [('first', 5), ('second', 11)]:
            entry = getattr(lib, name)
            entry.argtypes, entry.restype = [ctypes.c_void_p], ctypes.c_int
            assert entry(None) == expected
    for section in ('.text', 'syscall'):
        assert (work / ('global' + section)).read_bytes() == (work / ('static' + section)).read_bytes()
    for name in ('picked', 'first', 'second'):
        before, after = inventories['global'][name][0], inventories['static'][name][0]
        for field in ('prototype', 'type_versions'):
            assert before[field] == after[field]
    assert (work / 'global.bc').read_bytes() == original
    # Program roots and imports cannot be made static to evade a boundary.
    for member, source in [('first', 'global.bc'), ('picked', 'static.bc'), ('missing', 'global.bc')]:
        failed = run(linker, '--input', work / source, '--caller-context-retry', member,
                     '--out', work / 'refused.bc', ok=False)
        assert failed.returncode and 'requires a global member' in failed.stderr
    (work / 'boundary.c').write_text(BOUNDARY)
    run('clang', '-O2', '-g', '-emit-llvm', '-c', work / 'boundary.c', '-o', work / 'boundary.bc')
    failed = run(linker, '--input', work / 'boundary.bc', '--caller-context-retry', 'published',
                 '--out', work / 'refused.bc', ok=False)
    assert failed.returncode and 'refuses a published typed boundary' in failed.stderr
    (out / 'inventory.tsv').write_text('function\nfirst\nsecond\npicked\n')
    (out / 'test-returns.tsv').write_text('first 5\nsecond 11\n')
    for file in ('source.c', 'global.o', 'static.o'):
        shutil.copyfile(work / file, out / file)
    (out / 'summary.json').write_text(json.dumps(dict(
        source_functions=3, entry_programs=2, planned_copies=4, duplication=4 / 3,
        executable_sections_unchanged=True, source_cache_unchanged=True,
        global_policy=dict(global_members=3, static_members=0),
        static_policy=dict(global_members=2, static_members=1),
        programs_loaded=0, admitted_functions=0, per_call_cost_ns=None, composed_count=0), indent=2) + '\n')
    print('LK_CALLER_CONTEXT_HOST_PASS unchanged executable sections/BTF prototypes; entries protected; static policy requires stock reload')


if __name__ == '__main__':
    main()
