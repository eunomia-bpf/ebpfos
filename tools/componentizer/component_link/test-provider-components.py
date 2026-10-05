#!/usr/bin/env python3
"""Available-provider selection and real C++ counted-native fallback controls."""
import argparse
import copy
import csv
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess

SOURCE = '''
__attribute__((noinline)) long foo(long x) { return x + 10; }
__attribute__((noinline)) long outside(long x) { return x + 20; }
__attribute__((noinline)) long root(long x) { return foo(x) + outside(x); }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'splitter', 'indirect-plugin', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'controls.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    (work / 'source.c').write_text(SOURCE)
    run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    run('clang', '-g', '-O1', '-c', work / 'source.c', '-o', work / 'image.o')
    run('pahole', '-J', work / 'image.o')
    run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
    types = json.loads((work / 'types.json').read_text())
    interface = lambda symbol: {'symbol': symbol, 'btf': copy.deepcopy(types['functions'][symbol])}
    manifest = {'components': [
        {'id': 'caller', 'member_functions': ['root'], 'exports': [interface('root')],
         'imports': [interface('foo'), interface('outside')]},
        {'id': 'provider', 'member_functions': ['foo'], 'exports': [interface('foo')], 'imports': []},
        {'id': 'alternative', 'member_functions': ['foo'], 'exports': [interface('foo')], 'imports': []}]}
    file = work / 'manifest.json'
    file.write_text(json.dumps(manifest))
    providers, addresses, native = [work / name for name in ('providers.txt', 'addresses.tsv', 'native.txt')]
    providers.write_text('')
    addresses.write_text('foo\t1000\noutside\t2000\n')
    native.write_text('foo\noutside\n')
    run(args.splitter.resolve(), '--input', work / 'source.bc', '--out', work / 'cut', '--count', '3',
        '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
    roots = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
    unit = Path(next(row['unit'] for row in roots if row['function'] == 'root'))
    original = unit.read_bytes()
    common = [args.linker.resolve(), '--manifest', file, '--component', 'caller', '--input', unit,
              '--entry', 'root', '--out', work / 'linked.bc', '--graph', out / 'calls.tsv',
              '--native-addresses', addresses, '--image-btf', work / 'image.o',
              '--plan-out', out / 'plan.json']
    failed = run(*common, ok=False)
    assert failed.returncode and 'ambiguous_export_owner' in failed.stderr
    run(*common, '--provider-components', providers)
    plan = json.loads((out / 'plan.json').read_text())
    assert not plan['bindings'] and not plan['refused_bindings']
    assert plan['provider_selection']['components'] == []
    foo = next(record for record in plan['native_candidates'] if record['symbol'] == 'foo')
    assert foo['unavailable_manifest_exporters'] == ['alternative', 'provider']
    shutil.copyfile(work / 'linked.bc', work / 'native-linked.bc')
    env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(addresses)}
    result = run('opt', '-load-pass-plugin=' + str(args.indirect_plugin.resolve()),
        '-passes=ebpfos-indirect-dispatch,verify', work / 'linked.bc', '-o', work / 'native.bc', env=env)
    assert result.stderr.count('native_import') == 2
    (out / 'native-dispatch.log').write_text(result.stderr)
    (work / 'native.c').write_text(SOURCE[:SOURCE.index('__attribute__((noinline)) long root')])
    run('clang', '-shared', '-fPIC', '-Wl,-Bsymbolic', work / 'native.bc', work / 'native.c', '-o', work / 'native.so')
    lib = ctypes.CDLL(str(work / 'native.so'))
    lib.root.argtypes, lib.root.restype = [ctypes.c_long], ctypes.c_long
    counter = ctypes.c_ulonglong.in_dll(lib, '__ebpfos_indirect_native_calls')
    comparisons = 0
    for value in (-101, -1, 0, 1, 42, 101):
        assert lib.root(value) == 2 * value + 30
        comparisons += 1
        assert counter.value == comparisons * 2
    # One explicitly available export resolves. The other candidate remains
    # ownership evidence; availability does not rewrite M3 membership.
    providers.write_text('provider\n')
    run(*common, '--provider-components', providers)
    plan = json.loads((out / 'plan.json').read_text())
    assert plan['ambiguous_members'] == {}  # No census was supplied.
    assert len(plan['bindings']) == 1 and plan['bindings'][0]['exporter'] == 'provider'
    graph = list(csv.DictReader((out / 'calls.tsv').open(), delimiter='\t'))
    assert any(row['callee'] == 'foo' and row['kind'] == 'component_entry_pending' for row in graph)
    result = run('opt', '-load-pass-plugin=' + str(args.indirect_plugin.resolve()),
        '-passes=ebpfos-indirect-dispatch,verify', work / 'linked.bc', '-o', work / 'pending.bc', env=env)
    assert 'indirect_target\troot\tfoo\tnative_import' not in result.stderr
    assert result.stderr.count('native_import') == 1
    providers.write_text('provider\nalternative\n')
    failed = run(*common, '--provider-components', providers, ok=False)
    assert failed.returncode and 'ambiguous_export_owner' in failed.stderr
    # An available provider with the wrong actual interface is refused, never
    # demoted to native just because its dynamic contract check failed.
    stale = copy.deepcopy(manifest)
    stale['components'][1]['exports'][0]['btf'][0]['prototype'] = '["fn","int",["int"]]'
    file.write_text(json.dumps(stale))
    providers.write_text('provider\n')
    failed = run(*common, '--provider-components', providers, ok=False)
    assert failed.returncode and 'mismatched BTF function type' in failed.stderr
    providers.write_text('not-a-component\n')
    failed = run(*common, '--provider-components', providers, ok=False)
    assert failed.returncode and 'unknown provider component' in failed.stderr
    # The compiled collection must use the same availability choice: native
    # externs require no component object, but a represented selected import
    # still requires its actual provider and its binary contract.
    file.write_text(json.dumps(manifest))
    providers.write_text('')
    (work / 'caller.c').write_text('''
extern long foo(long); extern long outside(long);
__attribute__((noinline, btf_decl_tag("ebpfos.component.typed_entry")))
long typed_root(long x) { return foo(x) + outside(x); }
__attribute__((section("fentry/root"),used))
int admission_root(unsigned long long *ctx) { return typed_root(ctx[0]); }
''')
    (work / 'provider.c').write_text('''
__attribute__((noinline, btf_decl_tag("ebpfos.component.typed_entry")))
long typed_foo(long x) { return x + 10; }
__attribute__((section("fentry/foo"),used))
int admission_foo(unsigned long long *ctx) { return typed_foo(ctx[0]); }
''')
    for name, symbol in (('caller', 'root'), ('provider', 'foo')):
        run('clang', '-target', 'bpf', '-g', '-O1', '-c', work / (name + '.c'), '-o', work / (name + '.o'))
        (work / (name + '-pairs.tsv')).write_text(
            f'symbol\tentry\ttyped_entry\n{symbol}\tadmission_{symbol}\ttyped_{symbol}\n')
        (work / (name + '-inventory.tsv')).write_text('function\n' + symbol + '\n')
    table = work / 'components.tsv'
    header = 'component\tobject\tentry_pairs\tinventory\n'
    caller = 'caller\tcaller.o\tcaller-pairs.tsv\tcaller-inventory.tsv\n'
    table.write_text(header + caller)
    collection_command = [args.linker.resolve(), '--manifest', file,
        '--linked-components', table, '--provider-components', providers,
        '--image-btf', work / 'image.o', '--plan-out', out / 'collection.json']
    run(*collection_command)
    collection = json.loads((out / 'collection.json').read_text())['linked_collection']
    assert collection['components'][0]['export_check']['component_import_symbols'] == []
    assert collection['dependency_order'] == [{'components': ['caller'], 'stubs_first': False}]
    providers.write_text('provider\n')
    failed = run(*collection_command, ok=False)
    assert failed.returncode and 'linked collection missing component dependency: caller -> provider' in failed.stderr
    table.write_text(header + caller + 'provider\tprovider.o\tprovider-pairs.tsv\tprovider-inventory.tsv\n')
    run(*collection_command)
    collection = json.loads((out / 'collection.json').read_text())['linked_collection']
    assert collection['components'][0]['export_check']['component_import_symbols'] == ['foo']
    assert collection['dependency_order'] == [
        {'components': ['provider'], 'stubs_first': False},
        {'components': ['caller'], 'stubs_first': False}]
    assert unit.read_bytes() == original
    (out / 'summary.json').write_text(json.dumps(dict(
        host_comparisons=comparisons, counted_native_calls=comparisons * 2,
        caches_unchanged=True, programs_loaded=0, admitted_functions=0,
        per_call_cost_ns=None, composed_count=0, runtime_binding='not_run'), indent=2) + '\n')
    print('LK_PROVIDER_COMPONENTS_HOST_PASS availability, actual cut/dispatch native counters, ambiguity/type refusals; no execution claim')


if __name__ == '__main__':
    main()
