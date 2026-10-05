#!/usr/bin/env python3
"""Link real C++ checked-context entries without fabricating typed exports."""
import argparse
import copy
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess


SOURCE = r'''
struct pair { unsigned long first, second; };
__attribute__((noinline)) unsigned long wide(signed char a, unsigned short b,
    unsigned long c, unsigned long d, unsigned long e, unsigned long f) {
    return a - b + c + d * 3 + e * 5 + f * 7;
}
__attribute__((noinline)) unsigned long byvalue(unsigned long a, unsigned long b,
    unsigned long c, unsigned long d, unsigned long e, struct pair p, unsigned long f) {
    return a+b*3+c*5+d*7+e*11+p.first*13+p.second*17+f*19;
}
__attribute__((noinline)) long scalar(long x) { return x + 7; }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'plugins', 'abi-plugin', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    args = parser.parse_args()
    work, out, plugins = args.work.resolve(), args.out.resolve(), args.plugins.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    (work / 'source.c').write_text(SOURCE)
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    run('clang', '-O1', '-g', '-c', work / 'source.c', '-o', work / 'image.o')
    run('pahole', '-J', work / 'image.o')
    run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
    functions = json.loads((work / 'types.json').read_text())['functions']
    component = {'id': 'selected', 'member_functions': ['wide', 'byvalue', 'scalar'],
                 'exports': [{'symbol': name, 'btf': functions[name]} for name in ('wide', 'byvalue', 'scalar')],
                 'imports': []}
    manifest = work / 'manifest.json'
    manifest.write_text(json.dumps({'components': [component]}))
    env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(work / 'image.o'),
           'EBPFOS_ROUTE_NATIVE_ABI': str(work / 'source.bc')}
    env.pop('EBPFOS_ROUTE_COHORT', None)
    for name in component['member_functions']:
        selected_env = {**env, 'EBPFOS_ROUTE_SYMBOL': name}
        run('opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', work / 'source.bc', '-o', work / (name + '.bc'), env=selected_env)
        report = run('opt', '-load-pass-plugin=' + str(plugins / 'route_publish.so'),
            '-passes=ebpfos-route-publish-entry,verify', work / (name + '.bc'), '-o', work / (name + '.bc'), env=selected_env)
        (out / (name + '-publication.json')).write_text(report.stdout)
    (work / 'units.tsv').write_text('function\tunit\n' + ''.join(name + '\t' + name + '.bc\n' for name in component['member_functions']))
    common = ['--manifest', manifest, '--component', 'selected', '--units', work / 'units.tsv',
              '--compiled-entries', '--out', work / 'linked.bc', '--graph', out / 'calls.tsv',
              '--layout', out / 'layout.tsv', '--entry-pairs-out', out / 'pairs.tsv',
              '--public-api-out', out / 'public-api.tsv']
    if args.before:
        run(args.before.resolve(), *common)
        before_pairs = list(csv.DictReader((out / 'pairs.tsv').open(), delimiter='\t'))
        assert {row['symbol'] for row in before_pairs} == {'scalar'}
        before_layout = {row['function']: row['policy'] for row in csv.DictReader((out / 'layout.tsv').open(), delimiter='\t')}
        assert before_layout['wide'] == 'global'
        (out / 'before-pairs.tsv').write_text((out / 'pairs.tsv').read_text())
        (out / 'before-layout.tsv').write_text((out / 'layout.tsv').read_text())
    run(args.linker.resolve(), *common)
    rows = list(csv.DictReader((out / 'pairs.tsv').open(), delimiter='\t'))
    modes = {row['symbol']: row['entry_mode'] for row in rows}
    assert modes == {'scalar': 'typed-export', 'wide': 'typed-native-context', 'byvalue': 'typed-native-context'}, modes
    assert all(not row['typed_entry'] for row in rows if row['entry_mode'] == 'typed-native-context')
    layout = {row['function']: row['policy'] for row in csv.DictReader((out / 'layout.tsv').open(), delimiter='\t')}
    assert layout['wide'] == 'static' and layout['scalar'] == 'global' and layout['byvalue'] == 'inlined_entry', layout
    public = [row['symbol'] for row in csv.DictReader((out / 'public-api.tsv').open(), delimiter='\t')]
    assert 'wide' not in public
    run('opt', '-load-pass-plugin=' + str(args.abi_plugin.resolve()),
        '-passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,internalize,globaldce,verify',
        '-internalize-public-api-list=' + ','.join(public), work / 'linked.bc', '-o', work / 'final.bc')
    run('opt', '-load-pass-plugin=' + str(args.linker.resolve().parent / 'subprograms.so'),
        '-passes=ebpfos-component-subprograms,verify', work / 'final.bc', '-o', work / 'final.bc')
    run('opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
        '-passes=ebpfos-route-validate-entry,verify', work / 'final.bc', '-disable-output', env=env)
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'final.bc', '-o', work / 'linked.o')
    command = [args.linker.resolve(), '--manifest', manifest, '--component', 'selected',
               '--linked-object', work / 'linked.o', '--entry-pairs', out / 'pairs.tsv',
               '--image-btf', work / 'image.o', '--plan-out', out / 'object-plan.json']
    run(*command)
    check = json.loads((out / 'object-plan.json').read_text())['linked_object_check']
    assert check['exports'] == 3 and check['native_context_exports'] == 2
    # Execute the emitted context roots as a native host differential. This
    # helper captures the L1 result service; it is not KVM or a verifier proof.
    (work / 'capture.c').write_text('unsigned long captured; void bpf_ebpfos_component_result(unsigned long value, void *aux) { captured=value; }\n')
    run('clang', '-shared', '-fPIC', work / 'final.bc', work / 'capture.c', '-o', work / 'linked.so')
    library = ctypes.CDLL(str(work / 'linked.so'))
    count = 0
    for row in rows:
        if row['entry_mode'] != 'typed-native-context':
            continue
        entry = getattr(library, row['entry'])
        entry.argtypes, entry.restype = [ctypes.c_void_p], ctypes.c_int
        for seed in (0, 1, 7, 101):
            words = [seed + index for index in range(8)]
            weights = [1, -1, 1, 3, 5, 7] if row['symbol'] == 'wide' else [1, 3, 5, 7, 11, 13, 17, 19]
            frame = (ctypes.c_uint64 * 8)(*words)
            assert entry(frame) == 0
            assert ctypes.c_ulong.in_dll(library, 'captured').value == sum(a*b for a,b in zip(words, weights))
            count += 1
    # Pair metadata cannot turn a typed helper into the checked-root backend.
    def pairs(value):
        with (out / 'pairs.tsv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
            writer.writeheader()
            writer.writerows(value)

    invalid = copy.deepcopy(rows)
    next(row for row in invalid if row['symbol'] == 'wide')['typed_entry'] = 'wide'
    pairs(invalid)
    failure = run(*command, ok=False)
    assert failure.returncode and 'invalid or duplicate entry pair' in failure.stderr
    invalid = copy.deepcopy(rows)
    next(row for row in invalid if row['symbol'] == 'wide')['entry'] = next(row['entry'] for row in rows if row['symbol'] == 'byvalue')
    pairs([row for row in invalid if row['symbol'] != 'byvalue'])
    failure = run(*command, ok=False)
    assert failure.returncode and 'attach target mismatch' in failure.stderr, failure.stderr
    pairs(rows)
    stale = copy.deepcopy(component)
    stale['exports'][0]['btf'][0]['prototype'] = 'wrong'
    manifest.write_text(json.dumps({'components': [stale]}))
    failure = run(*command, ok=False)
    assert failure.returncode and 'loading image BTF function type mismatch' in failure.stderr
    manifest.write_text(json.dumps({'components': [component]}))
    run(*command)
    (out / 'summary.json').write_text(json.dumps({'exports':3, 'native_context_exports':2,
        'native_host_comparisons':count, 'kvm':'unmeasured'}, indent=2) + '\n')
    print('LK_NATIVE_CONTEXT_HOST_PASS actual wide/byval/scalar C++ entries, static wide member, checked-root contracts and 8 host comparisons; KVM unmeasured')


if __name__ == '__main__':
    main()
