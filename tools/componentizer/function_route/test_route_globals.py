#!/usr/bin/env python3
"""Host ELF/BTF regressions for native-global imports; no guest load claim."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
struct object { unsigned long count; const char *name; };
struct object live __attribute__((section("__tracepoints"))) = {7, "live"};
unsigned long counter __attribute__((section(".data..native"))) = 11;
extern unsigned long assembler_word;
const unsigned long integer_table[4] = {3, 17, 29, 61};
const unsigned long escaping_table[4] = {7, 11, 13, 19};
const unsigned long *table_address(void) { return escaping_table; }
__attribute__((section("fentry/fixture"))) int entry(void *ctx) {
    return live.count + counter + assembler_word + integer_table[(unsigned long)ctx & 3];
}
char entry_license[] __attribute__((section("license"))) = "GPL";
'''
CHECK = r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <string.h>
int main(int argc, char **argv) {
    struct bpf_object *obj = bpf_object__open_file(argv[1], 0);
    if (libbpf_get_error(obj)) return 1;
    /* libbpf rewrites extern BTF while collecting relocations. Inspect the
       compiler's emitted BTF independently, before that normal mutation. */
    struct btf *btf = btf__parse(argv[1], 0);
    if (libbpf_get_error(btf)) return 5;
    const char *names[] = {"live", "counter", "assembler_word", "integer_table", "escaping_table"};
    for (int n=0; n<5; n++) {
        int id = btf__find_by_name_kind(btf,names[n],BTF_KIND_VAR);
        if (id<0) return 2;
        const struct btf_type *t=btf__type_by_id(btf,id);
        if (btf_var(t)->linkage != (n==3 ? BTF_VAR_GLOBAL_ALLOCATED : BTF_VAR_GLOBAL_EXTERN)) return 3;
        long size=btf__resolve_size(btf,t->type);
        if (size != (n>=3 ? 32 : n ? 8 : 16)) return 4;
    }
    btf__free(btf); bpf_object__close(obj); return 0;
}
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), text=True, capture_output=True, **kwargs)


class NativeGlobalsTest(unittest.TestCase):
    def test_live_definitions_and_missing_extern_metadata_open_as_typed_imports(self):
        with tempfile.TemporaryDirectory(prefix='route-globals-') as directory:
            work = Path(directory)
            (work / 'source.c').write_text(SOURCE)
            for args in [('-emit-llvm', '-o', work / 'source.bc'), ('-o', work / 'source.o')]:
                result = run('clang', '-O1', '-g', '-c', work / 'source.c', *args)
                self.assertEqual(result.returncode, 0, result.stderr)
            result = run('pahole', '-J', work / 'source.o')
            self.assertEqual(result.returncode, 0, result.stderr)
            (work / 'symbols.tsv').write_text('live 1000\ncounter 2000\nassembler_word 3000\ninteger_table 4000\nescaping_table 5000\n')
            env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(work / 'source.o'),
                   'EBPFOS_NATIVE_ADDRESSES': str(work / 'symbols.tsv')}
            plugin = Path(os.environ.get('ROUTE_PLUGIN_DIR', ROOT / '.build/i-indirect/loader-frozen'))
            result = run('opt', '-load-pass-plugin=' + str(plugin / 'route_globals.so'),
                         '-passes=ebpfos-native-globals,globaldce,verify', work / 'source.bc',
                         '-o', work / 'fixed.bc', env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                         work / 'fixed.bc', '-o', work / 'fixed.o')
            self.assertEqual(result.returncode, 0, result.stderr)
            (work / 'check.c').write_text(CHECK)
            result = run('clang', '-I', ROOT / 'kernel/tools/lib', work / 'check.c',
                         '-L', ROOT / '.build/libbpf-syscall-probe/build', '-lbpf',
                         '-Wl,-rpath,' + str(ROOT / '.build/libbpf-syscall-probe/build'),
                         '-o', work / 'check')
            self.assertEqual(result.returncode, 0, result.stderr)
            result = run(work / 'check', work / 'fixed.o')
            self.assertEqual(result.returncode, 0, result.stderr)
            # The original actually reproduces libbpf's observed failure.
            result = run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                         work / 'source.bc', '-o', work / 'original.o')
            self.assertEqual(result.returncode, 0, result.stderr)
            result = run(work / 'check', work / 'original.o')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('failed to find BTF for extern', result.stderr)


if __name__ == '__main__':
    unittest.main()
