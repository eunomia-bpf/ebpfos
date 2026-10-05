#!/usr/bin/env python3
"""Inferred native returned arguments must not survive component replacement."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import shutil
import subprocess

SOURCE = '''
__attribute__((noinline)) long imported(long x) { return x; }
__attribute__((noinline)) long middle(long x) { return imported(x); }
__attribute__((noinline)) long first(long x) { return middle(x) == x; }
__attribute__((section("syscall"),used)) int root(void *ctx) { return first(7); }
const char lk_license[] __attribute__((section("license"),used)) = "GPL";
'''
REPLACEMENT = '''
volatile unsigned long imported_calls;
__attribute__((noinline)) long imported(long x) {
    ++imported_calls; return x + 1;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'splitter', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path, help='previous linker for the wrong-result reproducer')
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, **kwargs):
        result = subprocess.run(list(map(str, command)), capture_output=True, text=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if result.returncode:
            raise RuntimeError(logs[-1])
        return result

    for name, source in [('source', SOURCE), ('replacement', REPLACEMENT)]:
        (work / (name + '.c')).write_text(source)
        (out / (name + '.c')).write_text(source)
    run('clang', '-g', '-O0', '-Xclang', '-disable-O0-optnone', '-emit-llvm', '-c',
        work / 'source.c', '-o', work / 'raw.bc')
    # Infer summaries without simplifying the caller's comparison beforehand.
    run('opt', '-passes=function(mem2reg),cgscc(function-attrs),verify',
        work / 'raw.bc', '-o', work / 'source.bc')
    run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'replacement.c', '-o', work / 'replacement.bc')
    run('clang', '-g', '-O1', '-c', work / 'source.c', '-o', out / 'image.o')
    run('pahole', '-J', out / 'image.o')
    run(args.btf_versions.resolve(), '--btf', out / 'image.o', '--out', work / 'types.json')
    functions = json.loads((work / 'types.json').read_text())['functions']
    interface = lambda name: {'symbol': name, 'btf': functions[name]}
    manifest = {'components': [
        {'id': 'caller', 'member_functions': ['first', 'middle', 'root'],
         'exports': [interface('first')], 'imports': [interface('imported')]},
        {'id': 'callee', 'member_functions': ['imported'],
         'exports': [interface('imported')], 'imports': []}]}
    contract = work / 'manifest.json'
    contract.write_text(json.dumps(manifest))
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    common = ['--manifest', contract, '--component', 'caller', '--entry', 'root']
    frozen = (work / 'source.bc').read_bytes()
    records = []

    def check(label, inputs, compiler, expected):
        linked, optimized = work / (label + '-linked.bc'), work / (label + '-optimized.bc')
        run(compiler.resolve(), *common, *inputs, '--out', linked, '--graph', out / (label + '-calls.tsv'))
        graph = list(csv.DictReader((out / (label + '-calls.tsv')).open(), delimiter='\t'))
        assert any(row['caller'] == 'middle' and row['callee'] == 'imported' and
                   row['kind'] == 'component_entry_pending' for row in graph), graph
        run('opt', '-passes=default<O2>,verify', linked, '-o', optimized)
        host = optimized
        if compiler == args.before:
            # The old finalizer duplicates producer parameters and crashes
            # DWARF codegen. Strip debug only for its host result oracle.
            host = work / (label + '-host.bc')
            run('opt', '-strip-debug', '-passes=verify', optimized, '-o', host)
        library = work / (label + '.so')
        run('clang', '-shared', '-fPIC', host, work / 'replacement.c', '-o', library)
        lib = ctypes.CDLL(str(library))
        lib.first.argtypes, lib.first.restype = [ctypes.c_long], ctypes.c_long
        values = [-101, -1, 0, 1, 7, 101]
        results = [lib.first(value) for value in values]
        calls = ctypes.c_ulong.in_dll(lib, 'imported_calls').value
        assert results == [expected] * len(values) and calls == 6, (label, results, calls)
        records.append(dict(variant=label, observed=results, source_upgrade_expected=0,
                            provider_calls=calls, host_only=True))
        (out / 'host-differentials.json').write_text(json.dumps(records, indent=2) + '\n')

    if args.before:
        check('before-source', ['--input', work / 'source.bc'], args.before, 1)
    check('after-source', ['--input', work / 'source.bc'], args.linker, 0)
    addresses, native = work / 'addresses.tsv', work / 'native.txt'
    names = ['imported', 'middle', 'first', 'root']
    addresses.write_text(''.join(name + '\t' + format(0x1000 + i * 0x1000, 'x') + '\n'
                                for i, name in enumerate(names)))
    native.write_text('\n'.join(names) + '\n')
    run(args.splitter.resolve(), '--input', work / 'source.bc', '--out', work / 'cut', '--count', '4',
        '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
    units = work / 'cut/functions.tsv'
    cached = {Path(row['unit']): Path(row['unit']).read_bytes()
              for row in csv.DictReader(units.open(), delimiter='\t')}
    inputs = ['--units', units, '--native-addresses', addresses, '--native-btf-functions', native]
    # U's native-cut importer already discards the inferred returned argument;
    # keep this as a nonregression control rather than claiming another bug.
    if args.before:
        check('before-cut', inputs, args.before, 0)
    check('after-cut', inputs, args.linker, 0)
    assert (work / 'source.bc').read_bytes() == frozen
    assert all(file.read_bytes() == content for file, content in cached.items())
    # Native-only imports retain their valid summaries. Link the original
    # implementation and require the original comparison result.
    manifest['components'].pop()
    contract.write_text(json.dumps(manifest))
    run(args.linker.resolve(), *common, '--input', work / 'source.bc', '--out', work / 'native.bc',
        '--graph', out / 'native-calls.tsv')
    run('opt', '-passes=default<O2>,verify', work / 'native.bc', '-o', work / 'native-host.bc')
    (work / 'identity.c').write_text('long imported(long x) { return x; }\n')
    run('clang', '-shared', '-fPIC', work / 'native-host.bc', work / 'identity.c', '-o', work / 'native.so')
    lib = ctypes.CDLL(str(work / 'native.so'))
    lib.first.argtypes, lib.first.restype = [ctypes.c_long], ctypes.c_long
    assert all(lib.first(value) == 1 for value in [-101, -1, 0, 1, 7, 101])
    comparisons = len(records) * 6 + 6
    print('LK_IMPORT_RETURNED_HOST_PASS ' + str(comparisons) +
          ' native/cut replacement and native-only comparisons', flush=True)
    # Exercise both producer representations before the linker has retained
    # parameter variables; the intrinsic and record paths must emit equal ELF.
    for mode, flags in [('intrinsics', []), ('records', ['-experimental-debuginfo-iterators'])]:
        artifact = work / (mode + '.bc')
        run('opt', *flags, '-load-pass-plugin=' + str(args.linker.resolve().parent / 'subprograms.so'),
            '-passes=ebpfos-component-subprograms,verify', work / 'source.bc', '-o', artifact)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', artifact,
            '-o', work / (mode + '.o'))
    assert (work / 'intrinsics.o').read_bytes() == (work / 'records.o').read_bytes()
    # Link the fixture provider only after optimization. This is an ordinary
    # in-program oracle, not installed L1 linking or native substitution.
    for label in ('after-source', 'after-cut'):
        final = work / (label + '-final.bc')
        run('llvm-link', work / (label + '-optimized.bc'), work / 'replacement.bc', '-o', final)
        run('opt', '-load-pass-plugin=' + str(args.linker.resolve().parent / 'subprograms.so'),
            '-passes=ebpfos-component-subprograms,verify', final, '-o', final)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', final, '-o', out / (label + '.o'))
        repeated = work / (label + '-repeated.bc')
        run('opt', '-load-pass-plugin=' + str(args.linker.resolve().parent / 'subprograms.so'),
            '-passes=ebpfos-component-subprograms,verify', final, '-o', repeated)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', repeated, '-o', work / (label + '-repeated.o'))
        assert (out / (label + '.o')).read_bytes() == (work / (label + '-repeated.o')).read_bytes()
        run(args.btf_versions.resolve(), '--btf', out / (label + '.o'),
            '--out', out / (label + '-btf.json'))
        emitted = json.loads((out / (label + '-btf.json')).read_text())['functions']
        assert all(emitted[name][0]['prototype'] == functions[name][0]['prototype']
                   for name in names), emitted
    shutil.copy2(out / 'after-cut.o', out / 'linked.o')
    (out / 'inventory.tsv').write_text('function\nroot\nfirst\nmiddle\nimported\n')
    (out / 'test-returns.tsv').write_text('root 0\n')
    (out / 'summary.json').write_text(json.dumps(dict(
        before_wrong_result=1 if args.before else None,
        after_expected_result=0, host_comparisons=comparisons,
        source_and_caches_unchanged=True, debug_representation_objects_equal=True,
        repeated_finalizer_object_equal=True, emitted_btf_prototypes_unchanged=True,
        programs_loaded=0, admitted_functions=0,
        per_call_cost_ns=None, composed_count=0, execution='not_run'), indent=2) + '\n')
    print('LK_IMPORT_RETURNED_HOST_PASS native/cut component replacement results corrected; provider calls retained; native-only result unchanged; caches unchanged; KVM unmeasured')


if __name__ == '__main__':
    main()
