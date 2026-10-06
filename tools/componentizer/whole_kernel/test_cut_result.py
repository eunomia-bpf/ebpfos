#!/usr/bin/env python3
"""Check native aggregate-return cuts and typed result-frame semantics."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile

def run(*args, **kwargs):
    result = subprocess.run(list(map(str, args)), text=True,
                            capture_output=True, **kwargs)
    if result.returncode:
        print(result.stderr)
        result.check_returncode()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--abi-plugin', type=Path, required=True)
    parser.add_argument('--indirect-plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='cut-result-') as scratch:
        out = Path(scratch)
        source = out / 'source.c'
        source.write_text('''
struct result { unsigned long value; const unsigned long *pointer; };
static __attribute__((noinline)) struct result native(unsigned long x,
                                                     const unsigned long *p) {
    return (struct result){x + 7, p};
}
unsigned long root(unsigned long x, const unsigned long *p) {
    struct result result = native(x, p);
    return result.value ^ *result.pointer;
}
''')
        ir = out / 'source.bc'
        run('clang', '-O0', '-g', '-emit-llvm', '-c', source, '-o', ir)
        addresses, btf = out / 'addresses', out / 'btf-functions'
        addresses.write_text('native ffffffff81001000\n')
        btf.write_text('native\n')

        def cut(label, enabled):
            folder = out / label
            run(args.splitter.resolve(), '--input', ir, '--out', folder,
                '--count=1', '--cut-native-callees',
                '--native-addresses', addresses, '--native-btf-functions', btf,
                '--wide-abi-fallback=' + str(enabled).lower())
            row = next(csv.DictReader((folder / 'functions.tsv').open(), delimiter='\t'))
            return folder, row

        old, old_row = cut('old', False)
        new, new_row = cut('new', True)
        assert old_row['native_imports'] == '1'
        assert new_row['native_imports'] == '0'
        assert new_row['closure_defs'] == '2'
        assert 'native\tcompiled_abi_fallback' in (new / 'bindings.tsv').read_text()
        lowered = out / 'lowered.bc'
        run('opt', '-load-pass-plugin=' + str(args.abi_plugin.resolve()),
            '-load-pass-plugin=' + str(args.indirect_plugin.resolve()),
            '-passes=ebpfos-indirect-dispatch,ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify',
            new_row['unit'], '-o', lowered,
            env={**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(addresses)})
        # A legal BPF object must exist before any verifier claim is made.
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', lowered,
            '-o', out / 'bpf.o')
        run('llc', '-mtriple=x86_64', '-filetype=obj', lowered, '-o', out / 'lowered.o')
        (out / 'harness.c').write_text('''
#include <stdint.h>
#include <stdio.h>
extern unsigned long root(unsigned long, const unsigned long *);
int main(void) {
    uint64_t state = 0x9cef7490a43ULL;
    for (unsigned i = 0; i < 100000; ++i) {
        state ^= state << 13; state ^= state >> 7; state ^= state << 17;
        unsigned long value = ~state;
        if (root(state, &value) != ((state + 7) ^ value)) return 1;
    }
    puts("CUT_RESULT_PASS comparisons=100000 scalar+pointer aggregate (host diagnostic)");
}
''')
        run('clang', '-O2', out / 'harness.c', out / 'lowered.o', '-o', out / 'compare')
        print(run(out / 'compare').stdout, end='')
        # A declaration has no source to pack: fail the cut explicitly,
        # instead of manufacturing a private native ABI or result values.
        source.write_text('''
struct result { unsigned long value; const unsigned long *pointer; };
extern struct result native(unsigned long, const unsigned long *);
unsigned long root(unsigned long x, const unsigned long *p) {
    struct result result = native(x, p); return result.value ^ *result.pointer;
}
''')
        run('clang', '-O0', '-g', '-emit-llvm', '-c', source, '-o', ir)
        _, unavailable = cut('unavailable', True)
        assert unavailable['unit'] == ''
        assert unavailable['unavailable_native_imports'] == '1'
        print('CUT_RESULT_PASS native-import control and unavailable-body diagnostic')


if __name__ == '__main__':
    main()
