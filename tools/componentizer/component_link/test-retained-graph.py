#!/usr/bin/env python3
"""Cut graph traversal through compiler-retained bodies; host evidence only."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import shutil
import subprocess

SOURCE = r'''
#ifdef NATIVE_FIXTURE
#define LOCAL_DEBUG __attribute__((nodebug))
#else
#define LOCAL_DEBUG
#endif
__attribute__((noinline)) long bar(long value) { return value + 7; }
LOCAL_DEBUG __attribute__((noinline)) long local_one(long value) { return bar(value) + 1; }
LOCAL_DEBUG __attribute__((noinline)) long local_two(long value) { return local_one(value) + 2; }
#ifdef INDIRECT_FIXTURE
long (*volatile current)(long) = local_two;
__attribute__((section("syscall"), used)) int root(void *ctx) { return current(42) + 3; }
#else
__attribute__((section("syscall"), used)) int root(void *ctx) { return local_two(42) + 3; }
#endif
const char lk_license[] __attribute__((section("license"), used)) = "GPL";
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'splitter', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--entry-plugins', type=Path)
    parser.add_argument('--state-plugin', type=Path)
    parser.add_argument('--indirect-plugin', type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        p = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + p.stdout + p.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if ok and p.returncode:
            raise RuntimeError(logs[-1])
        return p

    (work / 'source.c').write_text(SOURCE)
    shutil.copy2(work / 'source.c', out / 'source.c')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    # Only fixture DWARF changes: the actual native ELF has no local helper FUNCs.
    run('clang', '-O1', '-g', '-DNATIVE_FIXTURE', '-c', work / 'source.c', '-o', out / 'image.o')
    run('pahole', '-J', out / 'image.o')
    run(args.btf_versions.resolve(), '--btf', out / 'image.o', '--out', out / 'types.json')
    types = json.loads((out / 'types.json').read_text())
    assert 'local_one' not in types['functions'] and 'local_two' not in types['functions']
    addresses, native = work / 'addresses.tsv', work / 'native.txt'
    addresses.write_text('bar\t1000\nlocal_one\t2000\nlocal_two\t3000\nroot\t4000\n')
    native.write_text('bar\nroot\n')
    run(args.splitter.resolve(), '--input', work / 'source.bc', '--out', work / 'cut',
        '--count', '4', '--cut-native-callees', '--native-addresses', addresses,
        '--native-btf-functions', native)
    units = work / 'cut/functions.tsv'
    with units.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    cached = {row['function']: (Path(row['unit']), Path(row['unit']).read_bytes()) for row in rows}
    coverage, manifest = work / 'coverage.tsv', work / 'manifest.json'
    coverage.write_text('function\tbpf_codegen\tverified\nbar\tpass\tpass\nroot\tpass\tpass\n')
    manifest.write_text('{"components": []}')
    common = ['--manifest', manifest, '--units', units, '--coverage', coverage,
              '--image-btf', out / 'image.o', '--derive-cut-components']
    if args.before:
        run(args.before.resolve(), *common, '--cut-manifest-out', out / 'before-manifest.json',
            '--plan-out', out / 'before-plan.json')
        old = json.loads((out / 'before-plan.json').read_text())
        assert old['native_candidates'] == [{'importer': 'cut:root', 'symbol': 'local_two',
            'kind': 'native_candidate_requires_counted_U_binding'}], old
        assert len(json.loads((out / 'before-manifest.json').read_text())['components']) == 2
    run(args.linker.resolve(), *common, '--cut-manifest-out', out / 'derived.json', '--plan-out', out / 'plan.json')
    generated = json.loads((out / 'derived.json').read_text())
    component, = generated['components']
    assert component['member_functions'] == ['bar', 'root'] and component['imports'] == []
    assert component['retained_local_functions'] == ['local_one', 'local_two']
    assert {row['symbol'] for row in component['exports']} == {'bar', 'root'}
    plan = json.loads((out / 'plan.json').read_text())
    assert plan['native_candidates'] == [] and plan['summary']['per_function_admitted'] == 2
    link = [args.linker.resolve(), '--manifest', out / 'derived.json', '--component', component['id'],
            '--units', units, '--native-addresses', addresses, '--image-btf', out / 'image.o']
    run(*link, '--out', work / 'inventory-ignored.bc', '--graph', work / 'inventory-ignored.tsv',
        '--inventory', out / 'inventory.tsv')
    with (out / 'inventory.tsv').open() as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    assert {row['function'] for row in inventory} == {'bar', 'local_one', 'local_two', 'root'}
    assert {row['function'] for row in inventory if row['unit_root'] == '1'} == {'bar', 'root'}
    run(*link, '--entry', 'root', '--out', work / 'linked.bc',
        '--graph', out / 'calls.tsv', '--layout', out / 'layout.tsv')
    assert 'local_one\tbar\tcompiled_direct' in (out / 'calls.tsv').read_text()
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', out / 'linked.o')
    run('clang', '-shared', work / 'linked.bc', '-o', work / 'linked.so')
    lib = ctypes.CDLL(str(work / 'linked.so'))
    lib.bar.argtypes, lib.bar.restype = [ctypes.c_long], ctypes.c_long
    lib.root.argtypes, lib.root.restype = [ctypes.c_void_p], ctypes.c_int
    for value in (-123, -1, 0, 1, 42, 123):
        assert lib.bar(value) == value + 7 and lib.root(value) == 55
    if args.entry_plugins:
        assert args.state_plugin
        cfg = {'btf': str(out / 'image.o'), 'native_addresses': str(addresses),
            'entry_plugin': str(args.entry_plugins.resolve() / 'route_entry.so'),
            'env': {'EBPFOS_NATIVE_ADDRESSES': str(addresses)}, 'steps': []}
        (work / 'config.json').write_text(json.dumps(cfg))
        pipeline = out / 'entry-pipeline'
        run('python3', Path(__file__).resolve().parents[3] / 'experiments/lk-component-linker/build-component.py',
            '--config', work / 'config.json', '--native-abi', work / 'source.bc',
            '--manifest', out / 'derived.json', '--units', units, '--linker', args.linker.resolve(),
            '--state-plugin', args.state_plugin.resolve(), '--component', component['id'],
            '--publication-plugin', args.entry_plugins.resolve() / 'route_publish.so',
            '--work', work / 'entry-pipeline', '--out', pipeline)
        summary = json.loads((pipeline / 'summary.json').read_text())
        assert summary['stage'] == 'opened' and summary['members'] == 4, summary
        assert summary['component_entries'] == summary['unit_roots'] == summary['programs'] == 2, summary
        assert summary['planned_member_copies'] == 5 and summary['planned_duplication'] == 1.25, summary
        assert summary['planned_reachability'] == 'direct' and summary['pending_component_imports'] == [], summary
        shutil.copy2(summary['object'], pipeline / 'linked.o')
    # An existing M3 component remains authoritative. The actual bar import
    # inside local_one now resolves to it and precedes cut:root in load order.
    assigned = {'components': [{'id': 'm3-bar', 'member_functions': ['bar'],
        'exports': [{'symbol': 'bar', 'btf': types['functions']['bar']}], 'imports': []}]}
    manifest.write_text(json.dumps(assigned))
    run(args.linker.resolve(), *common, '--cut-manifest-out', out / 'assigned-manifest.json',
        '--plan-out', out / 'assigned-plan.json')
    actual = json.loads((out / 'assigned-manifest.json').read_text())
    assert actual['components'][0] == assigned['components'][0]
    assert actual['components'][1]['retained_local_functions'] == ['local_one', 'local_two']
    assert [row['symbol'] for row in actual['components'][1]['imports']] == ['bar']
    binding, = json.loads((out / 'assigned-plan.json').read_text())['bindings']
    assert binding['importer'] == 'cut:root' and binding['exporter'] == 'm3-bar' and binding['symbol'] == 'bar'
    assert json.loads((out / 'assigned-plan.json').read_text())['dependency_order'] == [
        {'components': ['m3-bar'], 'stubs_first': False}, {'components': ['cut:root'], 'stubs_first': False}]
    run(args.linker.resolve(), '--manifest', out / 'assigned-manifest.json', '--component', 'cut:root',
        '--units', units, '--image-btf', out / 'image.o', '--native-addresses', addresses,
        '--entry', 'root', '--out', work / 'pending.bc', '--graph', out / 'pending-calls.tsv')
    assert 'local_one\tbar\tcomponent_entry_pending' in (out / 'pending-calls.tsv').read_text()
    assert all(path.read_bytes() == original for path, original in cached.values())
    # A retained verified provider is still an admitted graph root, not a
    # private helper. Its authoritative unit supplies the body during linking.
    manifest.write_text('{"components": []}')
    run(args.splitter.resolve(), '--input', work / 'source.bc', '--out', work / 'provider-cut',
        '--count', '4', '--cut-native-callees', '--native-addresses', addresses,
        '--native-btf-functions', native, '--provider-coverage', coverage)
    run(args.linker.resolve(), *common, '--units', work / 'provider-cut/functions.tsv',
        '--cut-manifest-out', out / 'provider-manifest.json', '--plan-out', out / 'provider-plan.json')
    provider = json.loads((out / 'provider-manifest.json').read_text())
    assert provider == generated, provider
    run(args.linker.resolve(), '--manifest', out / 'provider-manifest.json', '--component', component['id'],
        '--units', work / 'provider-cut/functions.tsv', '--image-btf', out / 'image.o',
        '--native-addresses', addresses, '--entry', 'root', '--out', work / 'provider-linked.bc',
        '--graph', out / 'provider-calls.tsv')
    assert (out / 'provider-calls.tsv').read_bytes() == (out / 'calls.tsv').read_bytes()
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'provider-linked.bc',
        '-o', out / 'provider-linked.o')
    if args.indirect_plugin:
        run('clang', '-O1', '-g', '-DINDIRECT_FIXTURE', '-emit-llvm', '-c',
            work / 'source.c', '-o', work / 'indirect-source.bc')
        run('opt', '-load-pass-plugin=' + str(args.indirect_plugin.resolve()),
            '-passes=ebpfos-indirect-candidates,verify', work / 'indirect-source.bc',
            '-o', work / 'indirect-candidates.bc')
        run(args.splitter.resolve(), '--input', work / 'indirect-candidates.bc',
            '--out', work / 'indirect-cut', '--count', '4', '--cut-native-callees',
            '--native-addresses', addresses, '--native-btf-functions', native)
        run(args.linker.resolve(), *common, '--units', work / 'indirect-cut/functions.tsv',
            '--cut-manifest-out', out / 'indirect-manifest.json', '--plan-out', out / 'indirect-plan.json')
        assert json.loads((out / 'indirect-manifest.json').read_text()) == generated
    print('LK_RETAINED_GRAPH_HOST_PASS real two-level retained cut; actual import/group/dependency; M3 assignment unchanged; four source members with two unit roots; 12 host comparisons; cached inputs unchanged; KVM unmeasured')


if __name__ == '__main__':
    main()
