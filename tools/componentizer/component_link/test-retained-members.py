#!/usr/bin/env python3
"""Preserve C++ cut-retained local bodies; authoritative member units win."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import shutil
import subprocess

SOURCE = '''
__attribute__((noinline)) long helper(long x) { return x + 7; }
__attribute__((section("syscall"),used)) int root(void *ctx) { return helper(42); }
__attribute__((section("syscall"),used)) int second(void *ctx) { return helper(49); }
const char lk_license[] __attribute__((section("license"),used)) = "GPL";
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'splitter', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--entry-plugins', type=Path)
    parser.add_argument('--state-plugin', type=Path)
    parser.add_argument('--btf-versions', type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    (work / 'source.c').write_text(SOURCE)
    run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    (work / 'addresses.tsv').write_text('helper\t1000\nroot\t2000\nsecond\t3000\n')
    # Model a cut catalogue without native FUNC BTF for the image-addressed
    # helper. The actual C++ producer must mark and retain its intact body.
    (work / 'native.txt').write_text('root\nsecond\n')
    run(args.splitter.resolve(), '--input', work / 'source.bc', '--out', work / 'cut', '--count', '3',
        '--cut-native-callees', '--native-addresses', work / 'addresses.tsv',
        '--native-btf-functions', work / 'native.txt')
    rows = {r['function']: r for r in csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t')}
    original = {name: Path(row['unit']).read_bytes() for name, row in rows.items()}
    table = work / 'units.tsv'
    table.write_text('function\tunit\nroot\t' + rows['root']['unit'] + '\n')
    members = work / 'members.txt'
    members.write_text('root\n')
    common = ['--units', table, '--members', members, '--entry', 'root']
    if args.before:
        run(args.before.resolve(), *common, '--out', work / 'before.bc', '--graph', out / 'before-calls.tsv')
        assert 'root\thelper\timport_boundary' in (out / 'before-calls.tsv').read_text()
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'before.bc', '-o', work / 'before.o')
        lib = ctypes.CDLL('libbpf.so.1')
        lib.bpf_object__open_file.argtypes, lib.bpf_object__open_file.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
        lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
        lib.bpf_object__close.argtypes = [ctypes.c_void_p]
        obj = lib.bpf_object__open_file(bytes(work / 'before.o'), None)
        error = lib.libbpf_get_error(obj)
        if obj and not error:
            lib.bpf_object__close(obj)
        assert not obj or error, 'old object lost body but unexpectedly opened'
        (out / 'before-open.txt').write_text(str(error) + '\n')
    run(args.linker.resolve(), *common, '--inventory', out / 'inventory.tsv',
        '--out', work / 'ignored.bc', '--graph', work / 'ignored.tsv')
    inventory = {r['function']: r for r in csv.DictReader((out / 'inventory.tsv').open(), delimiter='\t')}
    assert set(inventory) == {'helper', 'root'}
    assert inventory['helper']['unit_root'] == '0' and inventory['root']['unit_root'] == '1'
    assert inventory['helper']['component_entry'] == '0' and inventory['root']['component_entry'] == '1'
    for mode, inputs in [('units', ['--units', table]), ('module', ['--input', rows['root']['unit']])]:
        run(args.linker.resolve(), *inputs, '--members', members, '--entry', 'root',
            '--out', work / (mode + '.bc'), '--graph', out / (mode + '-calls.tsv'),
            '--layout', out / (mode + '-layout.tsv'))
        assert 'root\thelper\tcompiled_direct' in (out / (mode + '-calls.tsv')).read_text()
        layout = list(csv.DictReader((out / (mode + '-layout.tsv')).open(), delimiter='\t'))
        assert {r['function'] for r in layout} == {'helper', 'root'}
        assert all(r['policy'] == 'global' and r['entry_programs'] == '1' for r in layout)
        run('opt', '-passes=verify', work / (mode + '.bc'), '-disable-output')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (mode + '.bc'), '-o', work / (mode + '.o'))
    run('clang', '-shared', work / 'units.bc', '-o', work / 'linked.so')
    library = ctypes.CDLL(str(work / 'linked.so'))
    library.helper.argtypes, library.helper.restype = [ctypes.c_long], ctypes.c_long
    library.root.argtypes, library.root.restype = [ctypes.c_void_p], ctypes.c_int
    for value in (-123, -1, 0, 1, 42, 123):
        assert library.helper(value) == value + 7
        assert library.root(value) == 49
    # Two caches cannot silently choose competing retained definitions. Supply
    # the helper's authoritative unit to coalesce the member correctly.
    members.write_text('root\nsecond\n')
    table.write_text('function\tunit\nroot\t' + rows['root']['unit'] + '\nsecond\t' + rows['second']['unit'] + '\n')
    failure = run(args.linker.resolve(), *common, '--out', work / 'duplicate.bc', '--graph', work / 'duplicate.tsv', ok=False)
    assert failure.returncode and 'multiply defined' in failure.stderr, failure.stderr
    (out / 'duplicate-refusal.log').write_text(failure.stderr)
    members.write_text('helper\nroot\nsecond\n')
    table.write_text('function\tunit\n' + ''.join(name + '\t' + rows[name]['unit'] + '\n' for name in sorted(rows)))
    run(args.linker.resolve(), *common, '--entry', 'second', '--out', work / 'authoritative.bc',
        '--graph', out / 'authoritative-calls.tsv', '--layout', out / 'authoritative-layout.tsv')
    layout = {r['function']: r for r in csv.DictReader((out / 'authoritative-layout.tsv').open(), delimiter='\t')}
    assert layout['helper']['entry_programs'] == '2' and layout['helper']['policy'] == 'global'
    # Unmarked source definitions outside membership still remain imports.
    members.write_text('root\n')
    run(args.linker.resolve(), '--input', work / 'source.bc', '--members', members, '--entry', 'root',
        '--out', work / 'unmarked.bc', '--graph', out / 'unmarked-calls.tsv')
    assert 'root\thelper\timport_boundary' in (out / 'unmarked-calls.tsv').read_text()
    for name, row in rows.items():
        assert Path(row['unit']).read_bytes() == original[name]
    # A raw native-cut unit has no admission entry section yet. The control
    # uses the old whole-module compiler with explicit required members.
    (work / 'baseline-members.txt').write_text('helper\nroot\n')
    run((args.before or args.linker).resolve(), '--input', rows['root']['unit'],
        '--members', work / 'baseline-members.txt', '--entry', 'root',
        '--out', work / 'baseline.bc', '--graph', out / 'baseline-calls.tsv')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'baseline.bc', '-o', work / 'baseline.o')
    for name in ('units.o', 'baseline.o'):
        shutil.copy2(work / name, out / name)
    if args.entry_plugins:
        assert args.state_plugin and args.btf_versions
        # Disable helper DWARF, preserving its native fixture instructions, to
        # obtain actual native BTF without that FUNC. Only the root is an export.
        (work / 'image-source.c').write_text(SOURCE.replace('__attribute__((noinline))',
                                                          '__attribute__((noinline,nodebug))'))
        run('clang', '-O1', '-g', '-c', work / 'image-source.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
        types = json.loads((work / 'types.json').read_text())
        assert 'helper' not in types['functions']
        cfg = {'btf': str(work / 'image.o'), 'native_addresses': str(work / 'addresses.tsv'),
               'entry_plugin': str(args.entry_plugins.resolve() / 'route_entry.so'),
               'env': {'EBPFOS_NATIVE_ADDRESSES': str(work / 'addresses.tsv')}, 'steps': []}
        (work / 'config.json').write_text(json.dumps(cfg))
        table.write_text('function\tunit\n' + ''.join(name + '\t' + rows[name]['unit'] + '\n' for name in sorted(rows)))
        for mode, selected in [('retained', ['root']), ('explicit', ['root', 'helper'])]:
            manifest = {'components': [{'id': 'root-component', 'member_functions': selected,
                'exports': [{'symbol': 'root', 'btf': types['functions']['root']}], 'imports': []}]}
            (work / 'manifest.json').write_text(json.dumps(manifest))
            pipeline = out / ('pipeline-' + mode)
            run('python3', Path(__file__).resolve().parents[3] / 'experiments/lk-component-linker/build-component.py',
                '--config', work / 'config.json', '--native-abi', work / 'source.bc',
                '--manifest', work / 'manifest.json', '--units', table, '--linker', args.linker.resolve(),
                '--state-plugin', args.state_plugin.resolve(), '--component', 'root-component',
                '--publication-plugin', args.entry_plugins.resolve() / 'route_publish.so',
                '--work', work / ('pipeline-' + mode), '--out', pipeline)
            summary = json.loads((pipeline / 'summary.json').read_text())
            assert summary['stage'] == 'opened' and summary['programs'] == summary['component_entries'] == 1, summary
            assert summary['members'] == 2 and summary['unit_roots'] == len(selected), summary
            assert summary['global_members'] == 2 and summary['static_members'] == 0, summary
            assert summary['admitted'] is summary['running'] is None
            assert len(list(pipeline.glob('*-entry.json'))) == 1
            shutil.copy2(summary['object'], pipeline / 'linked.o')
    print('LK_RETAINED_MEMBERS_HOST_PASS real C++ retained body; root/helper inventory; module/cache paths; 12 host comparisons; authoritative shared body; competing copies refused; unmarked boundary unchanged; cached inputs unchanged; KVM unmeasured')


if __name__ == '__main__':
    main()
