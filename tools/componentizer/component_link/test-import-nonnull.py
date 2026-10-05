#!/usr/bin/env python3
"""Inferred native nonnull results must not survive component replacement."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import subprocess

SOURCE = '''
struct object { long value; };
struct object native_object = { 17 };
__attribute__((noinline)) struct object *imported(long x) { return &native_object; }
__attribute__((noinline)) struct object *middle(long x) { return imported(x); }
__attribute__((noinline)) long first(long x) { return middle(x) == 0; }
__attribute__((section("syscall"),used)) int root(void *ctx) { return first(7); }
const char lk_license[] __attribute__((section("license"),used)) = "GPL";
'''
REPLACEMENT = '''
struct object { long value; };
struct object replacement_object = { 31 };
volatile unsigned long imported_calls;
__attribute__((noinline)) struct object *imported(long x) {
    ++imported_calls;
    return (x & 1) ? (void *)0 : &replacement_object;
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
    logs, records = [], []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    for name, source in [('source', SOURCE), ('replacement', REPLACEMENT)]:
        (work / (name + '.c')).write_text(source)
        (out / (name + '.c')).write_text(source)
    run('clang', '-g', '-O0', '-Xclang', '-disable-O0-optnone', '-emit-llvm', '-c',
        work / 'source.c', '-o', work / 'raw.bc')
    # Infer native return summaries before simplifying the caller's NULL check.
    run('opt', '-passes=function(mem2reg),cgscc(function-attrs),verify',
        work / 'raw.bc', '-o', work / 'source.bc')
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
    original = (work / 'source.bc').read_bytes()
    values = [-101, -2, -1, 0, 1, 7, 8, 101]
    expected = [value & 1 for value in values]

    def check(label, inputs, compiler, observed):
        linked, optimized = work / (label + '-linked.bc'), work / (label + '-optimized.bc')
        run(compiler.resolve(), *common, *inputs, '--out', linked, '--graph', out / (label + '-calls.tsv'))
        graph = list(csv.DictReader((out / (label + '-calls.tsv')).open(), delimiter='\t'))
        assert any(row['caller'] == 'middle' and row['callee'] == 'imported' and
                   row['kind'] == 'component_entry_pending' for row in graph), graph
        run('opt', '-passes=default<O2>,verify', linked, '-o', optimized)
        library = work / (label + '.so')
        run('clang', '-shared', '-fPIC', optimized, work / 'replacement.c', '-o', library)
        lib = ctypes.CDLL(str(library))
        lib.first.argtypes, lib.first.restype = [ctypes.c_long], ctypes.c_long
        results = [lib.first(value) for value in values]
        calls = ctypes.c_ulong.in_dll(lib, 'imported_calls').value
        assert results == observed and calls == len(values), (label, results, calls)
        records.append(dict(variant=label, values=values, observed=results,
                            replacement_expected=expected, provider_calls=calls, host_only=True))
        (out / 'host-differentials.json').write_text(json.dumps(records, indent=2) + '\n')

    if args.before:
        check('before-source', ['--input', work / 'source.bc'], args.before, [0] * len(values))
    check('after-source', ['--input', work / 'source.bc'], args.linker, expected)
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
    if args.before:
        check('before-cut', inputs, args.before, [0] * len(values))
    check('after-cut', inputs, args.linker, expected)
    # A real leaf-only LLVM attribute inference preserves the caller's check,
    # but supplies dereferenceable/alignment summaries on the native provider.
    leaf = next(Path(row['unit']) for row in csv.DictReader(units.open(), delimiter='\t')
                if row['function'] == 'imported')
    run('opt', '-passes=attributor,verify', leaf, '-o', work / 'leaf.bc')
    run('llvm-link', '--override=' + str(work / 'leaf.bc'), work / 'source.bc',
        '-o', work / 'strong-source.bc')
    if args.before:
        check('before-strong', ['--input', work / 'strong-source.bc'], args.before, [0] * len(values))
    check('after-strong', ['--input', work / 'strong-source.bc'], args.linker, expected)
    manifest['components'].pop()
    contract.write_text(json.dumps(manifest))
    run(args.linker.resolve(), *common, '--input', work / 'source.bc', '--out', work / 'native.bc',
        '--graph', out / 'native-calls.tsv')
    run('opt', '-passes=default<O2>,verify', work / 'native.bc', '-o', work / 'native-host.bc')
    (work / 'identity.c').write_text('struct object { long value; };\n'
                                  'struct object identity_object = {17};\n'
                                  'struct object *imported(long x) { return &identity_object; }\n')
    run('clang', '-shared', '-fPIC', work / 'native-host.bc', work / 'identity.c', '-o', work / 'native.so')
    lib = ctypes.CDLL(str(work / 'native.so'))
    lib.first.argtypes, lib.first.restype = [ctypes.c_long], ctypes.c_long
    assert all(lib.first(value) == 0 for value in values)
    assert (work / 'source.bc').read_bytes() == original
    assert all(file.read_bytes() == content for file, content in cached.items())
    run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'replacement.c', '-o', work / 'replacement.bc')
    # Ordinary late provider link is an in-program result oracle, not L1 linking.
    run('llvm-link', work / 'after-cut-optimized.bc', work / 'replacement.bc', '-o', work / 'global.bc')
    run('opt', '-load-pass-plugin=' + str(args.linker.resolve().parent / 'subprograms.so'),
        '-passes=ebpfos-component-subprograms,verify', work / 'global.bc', '-o', work / 'global.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'global.bc', '-o', out / 'global.o')
    # Supply a linkage-only member retry. A pending import boundary must still
    # refuse that retry, even when the late diagnostic link supplies its body.
    run(args.linker.resolve(), '--input', work / 'global.bc', '--caller-context-retry', 'middle',
        '--out', work / 'middle-static.bc')
    refused = run(args.linker.resolve(), '--input', work / 'middle-static.bc',
                  '--caller-context-retry', 'imported', '--out', work / 'refused.bc', ok=False)
    assert refused.returncode and 'not an entry or import' in refused.stderr, refused.stderr
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'middle-static.bc',
        '-o', out / 'middle-static.o')
    for variant in ('global', 'middle-static'):
        run(args.btf_versions.resolve(), '--btf', out / (variant + '.o'),
            '--out', out / (variant + '-btf.json'))
        emitted = json.loads((out / (variant + '-btf.json')).read_text())['functions']
        assert all(emitted[name][0]['prototype'] == functions[name][0]['prototype']
                   for name in names), emitted
    (out / 'inventory.tsv').write_text('function\nroot\nfirst\nmiddle\nimported\n')
    (out / 'test-returns.tsv').write_text('root 1\n')
    (out / 'summary.json').write_text(json.dumps(dict(
        host_comparisons=(len(records) + 1) * len(values), before_observed=0 if args.before else None,
        replacement_result_preserved=True, source_and_caches_unchanged=True,
        emitted_btf_prototypes_unchanged=True, programs_loaded=0, admitted_functions=0,
        per_call_cost_ns=None, composed_count=0, execution='not_run'), indent=2) + '\n')
    print('LK_IMPORT_NONNULL_HOST_PASS replacement NULL checks preserved; calls retained; '
          'native/cut controls and BTF match; import boundary protected; stock KVM unmeasured; caches unchanged')


if __name__ == '__main__':
    main()
