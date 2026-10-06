#!/usr/bin/env python3
"""A same-BTF component replacement need not return fresh allocation storage."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import shutil
import subprocess

SOURCE = '''
__attribute__((noinline,malloc)) long *imported(long *x) {
  return __builtin_malloc(sizeof(long));
}
__attribute__((noinline,malloc)) long *middle(long *x) { return imported(x); }
__attribute__((noinline)) long first(long x) {
  long storage = x;
  long *p = middle(&storage);
  *p = x + 11;
  return storage;
}
__attribute__((section("syscall"),used)) int root(void *ctx) { return first(7); }
const char lk_license[] __attribute__((section("license"),used)) = "GPL";
'''
REPLACEMENT = '''
volatile unsigned long imported_calls;
__attribute__((noinline,section(".text"))) long *imported(long *x) { ++imported_calls; return x; }
'''
NATIVE = '''
volatile unsigned long imported_calls;
long *imported(long *x) { ++imported_calls; return __builtin_malloc(sizeof(long)); }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'splitter', 'btf-versions', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr +
                    '\nEXIT ' + str(result.returncode))
        (out / 'commands.log').write_text('\n'.join(logs) + '\n')
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    for name, source in [('source', SOURCE), ('replacement', REPLACEMENT), ('native', NATIVE)]:
        (work / (name + '.c')).write_text(source)
        (out / (name + '.c')).write_text(source)
    run('clang', '-g', '-O0', '-Xclang', '-disable-O0-optnone', '-emit-llvm', '-c',
        work / 'source.c', '-o', work / 'raw.bc')
    run('opt', '-passes=function(mem2reg),verify', work / 'raw.bc', '-o', work / 'source.bc')
    run('clang', '-g', '-O1', '-c', work / 'source.c', '-o', work / 'image.o')
    run('pahole', '-J', work / 'image.o')
    run(args.btf_versions.resolve(), '--btf', work / 'image.o', '--out', work / 'types.json')
    functions = json.loads((work / 'types.json').read_text())['functions']
    interface = lambda name: dict(symbol=name, btf=functions[name])
    manifest = dict(components=[
        dict(id='caller', member_functions=['first', 'middle', 'root'],
             exports=[interface('first')], imports=[interface('imported')]),
        dict(id='callee', member_functions=['imported'], exports=[interface('imported')], imports=[])])
    contract = work / 'manifest.json'
    contract.write_text(json.dumps(manifest))
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    common = ['--manifest', contract, '--component', 'caller', '--entry', 'root']
    values = [-101, -1, 0, 1, 7, 101]
    frozen = (work / 'source.bc').read_bytes()
    reports = []

    def compare(label, artifact, provider, expected):
        library = work / (label + '.so')
        run('clang', '-shared', '-fPIC', artifact, provider, '-o', library)
        lib = ctypes.CDLL(str(library))
        lib.first.argtypes, lib.first.restype = [ctypes.c_long], ctypes.c_long
        actual = [lib.first(value) for value in values]
        calls = ctypes.c_ulong.in_dll(lib, 'imported_calls').value
        assert actual == expected and calls == len(values), (label, actual, calls)
        reports.append(dict(variant=label, values=values, actual=actual,
                            replacement_expected=[v + 11 for v in values],
                            calls=calls, host_only=True))
        (out / 'host-differentials.json').write_text(json.dumps(reports, indent=2) + '\n')

    def check(label, inputs, compiler, expected):
        linked, optimized = work / (label + '-linked.bc'), work / (label + '-optimized.bc')
        run(compiler.resolve(), *common, *inputs, '--out', linked, '--graph', out / (label + '-calls.tsv'))
        rows = list(csv.DictReader((out / (label + '-calls.tsv')).open(), delimiter='\t'))
        assert any(r['caller'] == 'middle' and r['callee'] == 'imported' and
                   r['kind'] == 'component_entry_pending' for r in rows), rows
        run('opt', '-passes=default<O2>,verify', linked, '-o', optimized)
        compare(label, optimized, work / 'replacement.c', expected)

    if args.before:
        check('before-source', ['--input', work / 'source.bc'], args.before, values)
    check('after-source', ['--input', work / 'source.bc'], args.linker, [v + 11 for v in values])
    addresses, native = work / 'addresses.tsv', work / 'native-functions.txt'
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
        check('before-cut', inputs, args.before, values)
    check('after-cut', inputs, args.linker, [v + 11 for v in values])
    # The original native allocator contract remains valid and unchanged.
    manifest['components'].pop()
    contract.write_text(json.dumps(manifest))
    run(args.linker.resolve(), *common, '--input', work / 'source.bc', '--out', work / 'native.bc',
        '--graph', out / 'native-calls.tsv')
    run('opt', '-passes=default<O2>,verify', work / 'native.bc', '-o', work / 'native-optimized.bc')
    compare('native-only', work / 'native-optimized.bc', work / 'native.c', values)
    assert (work / 'source.bc').read_bytes() == frozen
    assert all(file.read_bytes() == content for file, content in cached.items())
    run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'replacement.c', '-o', work / 'replacement.bc')
    # A late ordinary provider link is only a diagnostic: no L1 entry installed.
    for label in ('after-source', 'after-cut'):
        final = work / (label + '-final.bc')
        run('llvm-link', work / (label + '-optimized.bc'), work / 'replacement.bc', '-o', final)
        run('opt', '-load-pass-plugin=' + str(args.linker.resolve().parent / 'subprograms.so'),
            '-passes=ebpfos-component-subprograms,verify', final, '-o', final)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', final, '-o', out / (label + '.o'))
        run(args.btf_versions.resolve(), '--btf', out / (label + '.o'),
            '--out', out / (label + '-btf.json'))
        emitted = json.loads((out / (label + '-btf.json')).read_text())['functions']
        assert all(emitted[name][0]['prototype'] == functions[name][0]['prototype']
                   for name in names), emitted
    # The pending import boundary cannot be made static to hide pointer returns.
    # Its .text provider definition replaces the declaration's metadata, so
    # this control must honor the component contract on the incoming call.
    if args.before:
        accepted = run(args.before.resolve(), '--input', work / 'after-cut-final.bc',
                       '--caller-context-retry', 'imported', '--out', work / 'before-boundary-retry.bc')
        assert json.loads(accepted.stdout)['policy'] == 'static'
    refused = run(args.linker.resolve(), '--input', work / 'after-cut-final.bc',
                  '--caller-context-retry', 'imported', '--out', work / 'refused.bc', ok=False)
    assert refused.returncode and 'not an entry or import' in refused.stderr, refused.stderr
    # The ordinary wrapper remains eligible for caller-context verification.
    run(args.linker.resolve(), '--input', work / 'after-cut-final.bc',
        '--caller-context-retry', 'middle', '--out', work / 'middle-static.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'middle-static.bc',
        '-o', out / 'middle-static.o')
    shutil.copy2(out / 'after-cut.o', out / 'linked.o')
    (out / 'inventory.tsv').write_text('function\nroot\nfirst\nmiddle\nimported\n')
    (out / 'test-returns.tsv').write_text('root 18\n')
    (out / 'summary.json').write_text(json.dumps(dict(
        host_comparisons=len(reports) * len(values), source_and_caches_unchanged=True,
        btf_prototypes_unchanged=True, import_boundary_protected=True,
        programs_loaded=0, admitted_functions=0, per_call_cost_ns=None,
        composed_count=0, execution='not_run'), indent=2) + '\n')
    print('LK_IMPORT_NOALIAS_HOST_PASS ' + str(len(reports) * len(values)) +
          ' native/cut replacement and native-only comparisons; BTF/cache unchanged; '
          'import boundary protected; KVM unmeasured')


if __name__ == '__main__':
    main()
