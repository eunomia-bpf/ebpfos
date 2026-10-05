#!/usr/bin/env python3
"""Real cut/dispatch handoff; host comparisons are not KVM execution evidence."""
import argparse
import csv
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess

SOURCE = r'''
typedef long (*callback)(long);
__attribute__((noinline)) long a(long value) { return value + 7; }
__attribute__((noinline)) long b(long value) { return value * 3; }
callback choices[2] = {a, b};
callback volatile current = a;
volatile long value = 42;
void install(callback target) { current = target; }
__attribute__((section("syscall"), used)) int root(void *ctx) {
    return current(value);
}
const char lk_license[] __attribute__((section("license"), used)) = "GPL";
'''


def run(*args, ok=True, **kwargs):
    result = subprocess.run(list(map(str, args)), text=True, capture_output=True, **kwargs)
    if ok and result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'splitter', 'plugin', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    source = work / 'source.c'
    source.write_text(SOURCE)
    shutil.copy2(source, out / 'source.c')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'source.bc')
    run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
        '-passes=ebpfos-indirect-candidates,verify', work / 'source.bc', '-o', work / 'candidates.bc')
    addresses = work / 'addresses.tsv'
    addresses.write_text('a\t1000\nb\t2000\nroot\t3000\n')
    native = work / 'native.txt'
    native.write_text('root\n')
    run(args.splitter.resolve(), '--input', work / 'candidates.bc', '--out', work / 'cut',
        '--count', '4', '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
    units = {row['function']: Path(row['unit']) for row in rows(work / 'cut/functions.tsv') if row['unit']}
    cached = {name: unit.read_bytes() for name, unit in units.items()}
    members, table = work / 'members.txt', work / 'units.tsv'
    members.write_text('root\n')
    table.write_text('function\tunit\nroot\t' + str(units['root']) + '\n')
    common = ['--units', table, '--members', members, '--entry', 'root',
              '--native-addresses', addresses, '--native-btf-functions', native]
    if args.before:
        failure = run(args.before.resolve(), *common, '--out', work / 'before.bc',
                      '--graph', out / 'before.tsv', ok=False)
        assert failure.returncode and 'component member needs typed indirect lowering' in failure.stderr, failure.stderr
        (out / 'before-refusal.log').write_text(failure.stderr)
    (work / 'static.txt').write_text('a\nb\n')
    comparisons = 0
    for mode in ('global', 'static', 'explicit-static'):
        if mode == 'explicit-static':
            members.write_text('a\nb\nroot\n')
            table.write_text('function\tunit\n' + ''.join(
                name + '\t' + str(units[name]) + '\n' for name in ('a', 'b', 'root')))
        policy = [] if mode == 'global' else ['--static-members', work / 'static.txt']
        linked, lowered = work / (mode + '.bc'), work / (mode + '-lowered.bc')
        run(args.linker.resolve(), *common, *policy, '--out', linked,
            '--graph', out / (mode + '-calls.tsv'), '--layout', out / (mode + '-layout.tsv'),
            '--inventory', out / (mode + '-inventory.tsv'))
        # Inventory is a separate read-only linker mode.
        run(args.linker.resolve(), *common, *policy, '--out', linked,
            '--graph', out / (mode + '-calls.tsv'), '--layout', out / (mode + '-layout.tsv'))
        calls = rows(out / (mode + '-calls.tsv'))
        assert {row['callee'] for row in calls if row['kind'] == 'compiled_indirect_candidate'} == {'a', 'b'}
        layout = {row['function']: row for row in rows(out / (mode + '-layout.tsv'))}
        assert set(layout) == {'a', 'b', 'root'} and all(
            row['reachability'] == 'candidate_upper_bound' and row['entry_programs'] == '1' for row in layout.values())
        assert all(layout[name]['policy'] == ('global' if mode == 'global' else 'static') for name in ('a', 'b'))
        result = run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=ebpfos-indirect-dispatch,verify', linked, '-o', lowered,
            env={**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(addresses)})
        (out / (mode + '-dispatch.log')).write_text(result.stderr)
        assert result.stderr.count('compiled_subprogram') == 2 and 'native_import' not in result.stderr
        run('clang', '-shared', '-fPIC', '-Wl,-Bsymbolic', lowered, '-o', work / (mode + '.so'))
        library = ctypes.CDLL(str(work / (mode + '.so')))
        library.root.argtypes, library.root.restype = [ctypes.c_void_p], ctypes.c_int
        current = ctypes.c_void_p.in_dll(library, 'current')
        value = ctypes.c_long.in_dll(library, 'value')
        for number in (-123, -1, 0, 1, 42, 123):
            value.value = number
            for address, expected in ((0x1000, number + 7), (0x2000, number * 3), (0x9999, -14)):
                current.value = address
                assert library.root(None) == expected
                comparisons += 1
        run('opt', '-passes=default<O1>,verify', lowered, '-o', work / (mode + '-optimized.bc'))
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            work / (mode + '-optimized.bc'), '-o', out / (mode + '.o'))
        (out / (mode + '-lowered.ll')).write_text(run('llvm-dis', lowered, '-o', '-').stdout)
    # Missing addresses still fail before I can silently invent an identity.
    missing = work / 'missing.tsv'
    missing.write_text('a\t1000\nroot\t3000\n')
    failure = run(args.linker.resolve(), *common, '--native-addresses', missing,
        '--out', work / 'missing.bc', '--graph', work / 'missing-calls.tsv', ok=False)
    assert failure.returncode and 'component member address identity unavailable: b' in failure.stderr, failure.stderr
    (out / 'missing-address-refusal.log').write_text(failure.stderr)
    # An authoritative helper with a changed scalar ABI must still refuse.
    (work / 'stale.c').write_text('__attribute__((noinline)) long a(int value) { return value + 7; }')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'stale.c', '-o', work / 'stale.bc')
    table.write_text('function\tunit\na\t' + str(work / 'stale.bc') + '\nb\t' + str(units['b']) +
                     '\nroot\t' + str(units['root']) + '\n')
    failure = run(args.linker.resolve(), *common, '--out', work / 'stale-linked.bc',
        '--graph', work / 'stale-calls.tsv', ok=False)
    assert failure.returncode and any(message in failure.stderr for message in (
        'component member call ABI mismatch: a', 'component unit ABI mismatch: a')), failure.stderr
    (out / 'stale-abi-refusal.log').write_text(failure.stderr)
    assert all(unit.read_bytes() == cached[name] for name, unit in units.items())
    # A mixed inventory must keep its native branch counted. The actual cut
    # retains a locally and imports BTF-present b; dispatch owns both branches.
    native.write_text('b\nroot\n')
    run(args.splitter.resolve(), '--input', work / 'candidates.bc', '--out', work / 'mixed-cut',
        '--count', '4', '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
    mixed = next(row for row in rows(work / 'mixed-cut/functions.tsv') if row['function'] == 'root')
    original = Path(mixed['unit']).read_bytes()
    members.write_text('root\n')
    table.write_text('function\tunit\nroot\t' + mixed['unit'] + '\n')
    (work / 'static.txt').write_text('a\n')
    run(args.linker.resolve(), *common, '--static-members', work / 'static.txt',
        '--out', work / 'mixed.bc', '--graph', out / 'mixed-calls.tsv', '--layout', out / 'mixed-layout.tsv')
    result = run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
        '-passes=ebpfos-indirect-dispatch,verify', work / 'mixed.bc', '-o', work / 'mixed-lowered.bc',
        env={**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(addresses)})
    (out / 'mixed-dispatch.log').write_text(result.stderr)
    assert result.stderr.count('compiled_subprogram') == result.stderr.count('native_import') == 1
    (work / 'native-b.c').write_text('long b(long value) { return value * 3; }')
    run('clang', '-shared', '-fPIC', '-Wl,-Bsymbolic', work / 'mixed-lowered.bc', work / 'native-b.c',
        '-o', work / 'mixed.so')
    library = ctypes.CDLL(str(work / 'mixed.so'))
    library.root.argtypes, library.root.restype = [ctypes.c_void_p], ctypes.c_int
    current = ctypes.c_void_p.in_dll(library, 'current')
    value = ctypes.c_long.in_dll(library, 'value')
    counter = ctypes.c_ulonglong.in_dll(library, '__ebpfos_indirect_native_calls')
    native_calls = 0
    for number in (-123, -1, 0, 1, 42, 123):
        value.value = number
        for address, expected in ((0x1000, number + 7), (0x2000, number * 3), (0x9999, -14)):
            current.value = address
            assert library.root(None) == expected
            native_calls += address == 0x2000
            assert counter.value == native_calls
            comparisons += 1
    assert native_calls == 6 and Path(mixed['unit']).read_bytes() == original
    summary = {'host_comparisons': comparisons, 'source_members': 3, 'objects': 3,
               'candidate_copies_per_entry': 1, 'native_target_calls': 0,
               'host_counted_native_control_calls': native_calls,
               'kvm_admitted': None, 'kvm_running': None, 'per_call_cost_ns': None,
               'linked_busybox_composed': 0, 'source_caches_unchanged': True}
    (out / 'host-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('LK_INDIRECT_MEMBERS_HOST_PASS ' + json.dumps(summary))


if __name__ == '__main__':
    main()
