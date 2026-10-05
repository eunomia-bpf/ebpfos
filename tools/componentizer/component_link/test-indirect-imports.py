#!/usr/bin/env python3
"""Real cut callback imports; host diagnostics, no L1 publication claim."""
import argparse
import copy
import csv
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess


SOURCE = r'''
typedef long (*callback)(long);
__attribute__((noinline)) long a(long x) { return x + 7; }
__attribute__((noinline)) long b(long x) { return x * 3; }
__attribute__((noinline)) long c(long x) { return x - 9; }
callback choices[3] = {a, b, c};
callback volatile current = b;
volatile long value = 42;
__attribute__((section("syscall"), used)) int root(void *ctx) {
    return current(value);
}
const char lk_license[] __attribute__((section("license"), used)) = "GPL";
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'splitter', 'plugin', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--before-plugin', type=Path)
    parser.add_argument('--bound-plugin', type=Path)
    parser.add_argument('--before-bound', type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append(' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'controls.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    (work / 'source.c').write_text(SOURCE)
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    run('clang', '-O1', '-g', '-c', work / 'source.c', '-o', work / 'image.o')
    run('pahole', '-J', work / 'image.o')
    run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
    functions = json.loads((work / 'types.json').read_text())['functions']
    manifest = {'components': [
        {'id': 'caller', 'member_functions': ['root'],
         'exports': [{'symbol': 'root', 'btf': functions['root']}],
         'imports': [{'symbol': name, 'btf': functions[name]} for name in ('b', 'c')]},
        {'id': 'provider', 'member_functions': ['b'],
         'exports': [{'symbol': 'b', 'btf': functions['b']}], 'imports': []}]}
    contract = work / 'manifest.json'
    contract.write_text(json.dumps(manifest))
    addresses = work / 'addresses.tsv'
    addresses.write_text('a\t1000\nb\t2000\nc\t3000\nroot\t4000\n')
    native = work / 'native.txt'
    native.write_text('b\nc\nroot\n')
    run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
        '-passes=ebpfos-indirect-candidates,verify', work / 'source.bc', '-o', work / 'candidates.bc')
    run(args.splitter.resolve(), '--input', work / 'candidates.bc', '--out', work / 'cut',
        '--count', '4', '--cut-native-callees', '--native-addresses', addresses,
        '--native-btf-functions', native)
    rows = list(csv.DictReader((work / 'cut/functions.tsv').open(), delimiter='\t'))
    unit = Path(next(row for row in rows if row['function'] == 'root')['unit'])
    cached = {Path(row['unit']): Path(row['unit']).read_bytes() for row in rows if row['unit']}
    common = ['--manifest', contract, '--component', 'caller', '--input', unit, '--entry', 'root',
              '--native-addresses', addresses, '--native-btf-functions', native,
              '--image-btf', work / 'image.o', '--graph', out / 'calls.tsv']
    if args.before:
        failure = run(args.before.resolve(), *common, '--out', work / 'before.bc', ok=False)
        assert failure.returncode and 'needs typed indirect entry lowering: b' in failure.stderr
        (out / 'before-refusal.log').write_text(failure.stderr)
    env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(addresses),
           # Legacy U/I maps must never override a resolved component contract.
           'U_BOUND_PAIRS': str(work / 'bound.tsv'),
           'EBPFOS_COMPONENT_EXPORTS': str(work / 'exports.tsv')}
    (work / 'bound.tsv').write_text('b\tbpf_ebpfos_import_b\tbound\n')
    (work / 'exports.tsv').write_text('b\ta\n')
    run(args.linker.resolve(), *common, '--out', work / 'linked.bc', '--layout', out / 'layout.tsv')
    assert 'root\tb\tcomponent_indirect_entry_pending' in (out / 'calls.tsv').read_text()
    result = run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
        '-passes=ebpfos-indirect-dispatch,verify', work / 'linked.bc', '-o', work / 'dispatch.bc', env=env)
    assert 'root\ta\tcompiled_subprogram' in result.stderr
    assert 'root\tb\tcomponent_entry_pending' in result.stderr
    assert 'root\tc\tnative_import' in result.stderr
    ir = run('llvm-dis', work / 'dispatch.bc', '-o', '-').stdout
    declaration = next(line for line in ir.splitlines() if line.startswith('declare ') and '@b(' in line)
    assert '!ebpfos.component.import' in declaration and '.ksyms' not in declaration
    assert any('call ' in line and '@b(' in line and '!ebpfos.component.import' in line
               for line in ir.splitlines())
    assert 'bpf_ebpfos_import_b' not in ir
    run('opt', '-passes=default<O2>,verify', work / 'dispatch.bc', '-o', work / 'optimized.bc')
    (work / 'providers.c').write_text('__attribute__((noinline)) long b(long x) { return x + 100; }\n'
                                    '__attribute__((noinline)) long c(long x) { return x - 9; }\n')
    run('clang', '-shared', '-fPIC', '-Wl,-Bsymbolic', work / 'optimized.bc', work / 'providers.c',
        '-o', work / 'host.so')
    library = ctypes.CDLL(str(work / 'host.so'))
    library.root.argtypes, library.root.restype = [ctypes.c_void_p], ctypes.c_int
    current = ctypes.c_void_p.in_dll(library, 'current')
    value = ctypes.c_long.in_dll(library, 'value')
    counter = ctypes.c_ulong.in_dll(library, '__ebpfos_indirect_native_calls')
    comparisons = 0
    for x in (-123, -1, 0, 1, 42, 123):
        value.value = x
        for address, expected, native_call in ((0x1000, x + 7, False), (0x2000, x + 100, False),
                                               (0x3000, x - 9, True), (0x9999, -14, False)):
            current.value = address
            before = counter.value
            assert library.root(None) == expected
            assert counter.value - before == int(native_call)
            comparisons += 1
    assert counter.value == 6
    bound_records = []
    bound_env = dict(env)
    (work / 'native-bound.tsv').write_text('source\timport\tstatus\nb\tb\tbound\nc\tc\tbound\n')
    bound_env['U_BOUND_PAIRS'] = str(work / 'native-bound.tsv')
    if args.bound_plugin:
        # This is U's actual explicit pass and automatic optimization callback,
        # following I dispatch. Native c may bind; checked component b may not.
        (work / 'bound-providers.c').write_text(
            'long b(long x) { return x + 100; }\n'
            'long c(long x) { return x - 9; }\n'
            'volatile unsigned long native_b_calls;\n'
            'long bpf_ebpfos_import_b(long x) { ++native_b_calls; return x + 200; }\n'
            'long bpf_ebpfos_import_c(long x) { return x - 9; }\n')
        plugins = [('after', args.bound_plugin, False)]
        if args.before_bound:
            plugins.insert(0, ('before', args.before_bound, True))
        for label, plugin, wrong in plugins:
            for mode, pipeline in (('explicit', 'u-bound-imports,verify'),
                                   ('automatic', 'default<O1>,verify')):
                name = label + '-bound-' + mode
                artifact = work / (name + '.bc')
                run('opt', '-load-pass-plugin=' + str(plugin.resolve()), '-passes=' + pipeline,
                    work / 'dispatch.bc', '-o', artifact, env=bound_env)
                text = run('llvm-dis', artifact, '-o', '-').stdout
                declaration = next(line for line in text.splitlines() if line.startswith('declare ') and
                                   ('@bpf_ebpfos_import_b(' if wrong else '@b(') in line)
                assert '!ebpfos.component.import' in declaration
                assert ('section ".ksyms"' in declaration) == wrong
                assert '@bpf_ebpfos_import_c(' in text
                run('clang', '-shared', '-fPIC', '-Wl,-Bsymbolic', artifact,
                    work / 'bound-providers.c', '-o', work / (name + '.so'))
                lib = ctypes.CDLL(str(work / (name + '.so')))
                lib.root.argtypes, lib.root.restype = [ctypes.c_void_p], ctypes.c_int
                selection = ctypes.c_void_p.in_dll(lib, 'current')
                number = ctypes.c_long.in_dll(lib, 'value')
                native_count = ctypes.c_ulong.in_dll(lib, '__ebpfos_indirect_native_calls')
                native_b_count = ctypes.c_ulong.in_dll(lib, 'native_b_calls')
                mismatches = 0
                for x in (-123, -1, 0, 1, 42, 123):
                    number.value = x
                    for address, expected in ((0x1000, x + 7), (0x2000, x + 100),
                                              (0x3000, x - 9), (0x9999, -14)):
                        selection.value = address
                        observed = lib.root(None)
                        if wrong and address == 0x2000:
                            assert observed == x + 200
                            mismatches += observed != expected
                        else:
                            assert observed == expected
                assert mismatches == (6 if wrong else 0) and native_count.value == 6
                assert native_b_count.value == (6 if wrong else 0)
                bound_records.append(dict(variant=name, comparisons=24, wrong_results=mismatches,
                                          native_calls=native_count.value,
                                          uncounted_native_b_calls=native_b_count.value, host_only=True))
        (out / 'bound-results.json').write_text(json.dumps(bound_records, indent=2) + '\n')
        # U also has a native-only IPI effect rule outside its binding table.
        # Use real C/LLVM/BTF contracts to ensure it cannot consume a selected
        # component's identically shaped declaration, while native-only use
        # retains that existing rule. No IPI is executed by this control.
        ipi = '__SCT__apic_call_send_IPI'
        (work / 'ipi.c').write_text(
            'volatile int observed;\n__attribute__((noinline)) void ' + ipi + '(int a, int b) { observed = a + b; }\n'
            '__attribute__((section("syscall"),used)) int root(void *ctx) { ' + ipi + '(1, 2); return 0; }\n')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'ipi.c', '-o', work / 'ipi.bc')
        run('clang', '-O1', '-g', '-c', work / 'ipi.c', '-o', work / 'ipi.o')
        run('pahole', '-J', work / 'ipi.o')
        run(args.btf_versions.resolve(), '--btf', work / 'ipi.o', '--out', work / 'ipi-types.json')
        ipi_types = json.loads((work / 'ipi-types.json').read_text())['functions']
        ipi_contract = work / 'ipi-manifest.json'
        ipi_contract.write_text(json.dumps({'components': [
            {'id': 'caller', 'member_functions': ['root'], 'exports': [],
             'imports': [{'symbol': ipi, 'btf': ipi_types[ipi]}]},
            {'id': 'provider', 'member_functions': [ipi], 'imports': [],
             'exports': [{'symbol': ipi, 'btf': ipi_types[ipi]}]}]}))
        ipi_command = [args.linker.resolve(), '--manifest', ipi_contract, '--component', 'caller',
                       '--input', work / 'ipi.bc', '--entry', 'root', '--graph', work / 'ipi-calls.tsv']
        run(*ipi_command, '--out', work / 'ipi-linked.bc')
        for label, plugin, wrong in plugins:
            for mode, pipeline in (('explicit', 'u-bound-imports,verify'),
                                   ('automatic', 'default<O1>,verify')):
                artifact = work / (label + '-ipi-' + mode + '.bc')
                run('opt', '-load-pass-plugin=' + str(plugin.resolve()), '-passes=' + pipeline,
                    work / 'ipi-linked.bc', '-o', artifact, env=bound_env)
                text = run('llvm-dis', artifact, '-o', '-').stdout
                symbol = 'bpf_ebpfos_effect_send_ipi' if wrong else ipi
                declaration = next(line for line in text.splitlines() if line.startswith('declare ') and
                                   '@' + symbol + '(' in line)
                assert '!ebpfos.component.import' in declaration
                assert ('section ".ksyms"' in declaration) == wrong
        (work / 'no-providers.txt').write_text('')
        run(*ipi_command, '--provider-components', work / 'no-providers.txt', '--out', work / 'ipi-native.bc')
        run('opt', '-load-pass-plugin=' + str(args.bound_plugin.resolve()), '-passes=u-bound-imports,verify',
            work / 'ipi-native.bc', '-o', work / 'ipi-native-bound.bc', env=bound_env)
        text = run('llvm-dis', work / 'ipi-native-bound.bc', '-o', '-').stdout
        assert '@bpf_ebpfos_effect_send_ipi(' in text and '!ebpfos.component.import' not in text
        for name in ('ipi.c', 'ipi.o', 'ipi-manifest.json', 'ipi-types.json'):
            shutil.copy2(work / name, out / name)
    if args.before_plugin:
        before = run('opt', '-load-pass-plugin=' + str(args.before_plugin.resolve()),
            '-passes=ebpfos-indirect-dispatch,verify', work / 'linked.bc',
            '-o', work / 'before-dispatch.bc', env=env)
        assert 'root\ta\tcomponent_export' in before.stderr
        run('clang', '-shared', '-fPIC', '-Wl,-Bsymbolic', work / 'before-dispatch.bc',
            work / 'providers.c', '-o', work / 'before.so')
        old = ctypes.CDLL(str(work / 'before.so'))
        old.root.argtypes, old.root.restype = [ctypes.c_void_p], ctypes.c_int
        old_current = ctypes.c_void_p.in_dll(old, 'current')
        old_value = ctypes.c_long.in_dll(old, 'value')
        for x in (-123, -1, 0, 1, 42, 123):
            old_current.value, old_value.value = 0x2000, x
            # The old dispatch lets the legacy map replace the checked b
            # contract with unrelated member a; all six results are wrong.
            assert old.root(None) == x + 7 and x + 7 != x + 100
        (out / 'before-dispatch.log').write_text(before.stderr)
    cut_ir = run('llvm-dis', unit, '-o', '-').stdout
    declaration = next(line for line in cut_ir.splitlines() if line.startswith('declare ') and '@b(' in line)
    changed = declaration.replace('i64 @b(i64', 'i64 @b(i32')
    assert changed != declaration
    (work / 'changed-abi.ll').write_text(cut_ir.replace(declaration, changed))
    stale = list(common)
    stale[stale.index('--input') + 1] = work / 'changed-abi.ll'
    failure = run(args.linker.resolve(), *stale, '--out', work / 'bad.bc', ok=False)
    assert failure.returncode and 'component cut import ABI mismatch: b' in failure.stderr
    # Missing identities and changed contracts must fail, including metadata-
    # only candidates whose declarations have no ordinary call-site users.
    addresses.write_text('a\t1000\nc\t3000\nroot\t4000\n')
    failure = run(args.linker.resolve(), *common, '--out', work / 'bad.bc', ok=False)
    assert failure.returncode and 'address identity mismatch or unavailable: b' in failure.stderr
    addresses.write_text('a\t1000\nb\t2000\nc\t3000\nroot\t4000\n')
    bad = copy.deepcopy(manifest)
    bad['components'][0]['imports'][0]['btf'][0]['prototype'] = 'wrong'
    contract.write_text(json.dumps(bad))
    failure = run(args.linker.resolve(), *common, '--out', work / 'bad.bc', ok=False)
    assert failure.returncode and 'component import refused: b:' in failure.stderr
    # Emit a separate all-pending diagnostic: providers are linked *after*
    # dispatch as ordinary subprogram oracles. No installed L1 entry is claimed.
    manifest['components'][1]['exports'].append({'symbol': 'c', 'btf': functions['c']})
    manifest['components'][1]['member_functions'].append('c')
    contract.write_text(json.dumps(manifest))
    run(args.linker.resolve(), *common, '--out', work / 'all.bc')
    result = run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
        '-passes=ebpfos-indirect-dispatch,verify', work / 'all.bc', '-o', work / 'all-dispatch.bc', env=env)
    assert result.stderr.count('component_entry_pending') == 2 and 'native_import' not in result.stderr
    all_dispatched = work / 'all-dispatch.bc'
    if args.bound_plugin:
        all_dispatched = work / 'all-bound.bc'
        run('opt', '-load-pass-plugin=' + str(args.bound_plugin.resolve()), '-passes=u-bound-imports,verify',
            work / 'all-dispatch.bc', '-o', all_dispatched, env=bound_env)
    run('opt', '-passes=default<O1>,verify', all_dispatched, '-o', work / 'all-optimized.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'all-optimized.bc',
        '-o', out / 'pending.o')
    libbpf = ctypes.CDLL('libbpf.so.1', use_errno=True)
    libbpf.bpf_object__open_file.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    libbpf.bpf_object__open_file.restype = ctypes.c_void_p
    libbpf.libbpf_get_error.argtypes = [ctypes.c_void_p]
    libbpf.libbpf_get_error.restype = ctypes.c_long
    libbpf.bpf_object__close.argtypes = [ctypes.c_void_p]
    obj = libbpf.bpf_object__open_file(os.fsencode(out / 'pending.o'), None)
    error = libbpf.libbpf_get_error(obj)
    if obj and error == 0:
        libbpf.bpf_object__close(obj)
        raise AssertionError('pending callback component opened as a native kfunc')
    (out / 'pending-open.json').write_text(json.dumps(dict(error=error, errno=ctypes.get_errno())) + '\n')
    if args.before_bound:
        run('opt', '-load-pass-plugin=' + str(args.before_bound.resolve()), '-passes=u-bound-imports,verify',
            work / 'all-dispatch.bc', '-o', work / 'before-all-bound.bc', env=bound_env)
        run('opt', '-passes=default<O1>,verify', work / 'before-all-bound.bc', '-o', work / 'before-all-optimized.bc')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'before-all-optimized.bc',
            '-o', out / 'before-bound-pending.o')
        obj = libbpf.bpf_object__open_file(os.fsencode(out / 'before-bound-pending.o'), None)
        assert obj and libbpf.libbpf_get_error(obj) == 0
        libbpf.bpf_object__close(obj)
        (out / 'before-pending-open.json').write_text(json.dumps(dict(error=0,
            scope='old native binding opens unresolved component calls as kfunc imports; not admission')) + '\n')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'providers.c', '-o', work / 'providers.bc')
    run('llvm-link', work / 'all-optimized.bc', work / 'providers.bc', '-o', work / 'oracle.bc')
    run('opt', '-load-pass-plugin=' + str(args.linker.resolve().parent / 'subprograms.so'),
        '-passes=ebpfos-component-subprograms,verify', work / 'oracle.bc', '-o', work / 'oracle.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'oracle.bc', '-o', out / 'oracle.o')
    run(args.btf_versions.resolve(), '--btf', out / 'oracle.o', '--out', out / 'oracle-btf.json')
    emitted = json.loads((out / 'oracle-btf.json').read_text())['functions']
    assert all(emitted[name][0]['prototype'] == functions[name][0]['prototype'] for name in ('a', 'b', 'c', 'root'))
    assert all(path.read_bytes() == data for path, data in cached.items())
    shutil.copy2(work / 'source.c', out / 'source.c')
    shutil.copy2(work / 'image.o', out / 'image.o')
    (out / 'inventory.tsv').write_text('function\nroot\na\nb\nc\n')
    (out / 'test-returns.tsv').write_text('root\t142\n')
    (out / 'summary.json').write_text(json.dumps(dict(host_comparisons=comparisons, native_calls=6,
        bound_pipeline_comparisons=sum(row['comparisons'] for row in bound_records),
        bound_wrong_results=sum(row['wrong_results'] for row in bound_records),
        before_wrong_results=6 if args.before_plugin else None,
        cached_units_unchanged=True, btf_prototypes_unchanged=True, scope_joins=0,
        programs_loaded=0, admitted_functions=0, per_call_costs=None, linked_composed_count=0), indent=2) + '\n')
    print('LK_INDIRECT_IMPORT_HOST_PASS 24 comparisons, six counted native calls, pending contracts and refusals')
    if bound_records:
        print('LK_BOUND_IMPORT_HOST_PASS ' + str(sum(row['comparisons'] for row in bound_records)) +
              ' comparisons, ' + str(sum(row['wrong_results'] for row in bound_records)) +
              ' baseline wrong results, explicit/automatic binding, component/native IPI controls')


if __name__ == '__main__':
    main()
