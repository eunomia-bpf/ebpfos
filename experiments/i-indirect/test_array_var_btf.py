#!/usr/bin/env python3
"""Check genuine C array-element metadata and exact assembly allocation."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
CHECK = r'''
struct bpf_ebpfos_field_access;
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <string.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    struct btf *btf=btf__parse(argv[1],0);
    if (libbpf_get_error(btf)) return 1;
    int id=btf__find_by_name_kind(btf,argc>2 ? argv[2] : "assembly_pagewords",BTF_KIND_VAR);
    if (id<0) return 2;
    const struct btf_type *var=btf__type_by_id(btf,id);
    id=btf__resolve_type(btf,var->type);
    const struct btf_type *array=btf__type_by_id(btf,id);
    if (!btf_is_array(array) || btf_array(array)->nelems!=(argc>3 ? atoi(argv[3]) : 2)) return 3;
    id=btf__resolve_type(btf,btf_array(array)->type);
    const struct btf_type *record=btf__type_by_id(btf,id);
    if (!btf_is_struct(record) || record->size!=8 || btf_vlen(record)!=1) return 4;
    const struct btf_member *member=btf_members(record);
    if (strcmp(btf__name_by_offset(btf,member->name_off),"entry") || member->offset) return 5;
    if (btf__resolve_size(btf,member->type)!=8) return 6;
    btf__free(btf);
    return 0;
}
'''


class ArrayStorage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work.mkdir(parents=True, exist_ok=True)
        source = Path(__file__).with_name('native-var-array-fixture.c')
        subprocess.run(['clang', '-g', '-O2', '-flto', '-c', str(source),
                        '-o', str(cls.work / 'source.o')], check=True)
        subprocess.run(['clang', '-c', str(source.with_suffix('.S')),
                        '-o', str(cls.work / 'assembly.o')], check=True)
        env = {**os.environ, 'EBPFOS_NATIVE_VAR_DEBUG_PLUGIN': str(cls.native_plugin)}
        for name, linker in [('control', 'ld.lld'), ('debug', ROOT / 'scripts/lld-native-vars.sh')]:
            image = cls.work / name
            with (cls.work / (name + '-link.log')).open('w') as log:
                subprocess.run(['clang', '-no-pie', '--ld-path=' + str(linker), '-Wl,--save-temps',
                                str(cls.work / 'source.o'), str(cls.work / 'assembly.o'),
                                '-o', str(image)], env=env, check=True,
                               stdout=log, stderr=subprocess.STDOUT)
            subprocess.run([str(image)], check=True)
            subprocess.run(['llvm-objcopy', '--dump-section=.text=' + str(image) + '.text',
                            str(image)], check=True)
            with (cls.work / (name + '-btf.log')).open('w') as log:
                subprocess.run([str(cls.pahole), '--btf_features=var,global_var,encode_force',
                                '--btf_encode_detached=' + str(image) + '.btf', str(image)],
                               check=True, stdout=log, stderr=subprocess.STDOUT)
        (cls.work / 'check.c').write_text(CHECK)
        subprocess.run(['clang', '-I', str(ROOT / 'kernel/tools/lib'), str(cls.work / 'check.c'),
                        str(cls.libbpf), '-lelf', '-lz', '-lzstd', '-o', str(cls.work / 'check')],
                       check=True)

    def test_native_extent_and_genuine_members(self):
        output = subprocess.check_output([str(self.probe), str(self.work / 'debug.btf'), '--layout'], text=True)
        rows = {r['name']: r for r in csv.DictReader(output.splitlines(), delimiter='\t')}
        self.assertEqual(int(rows['assembly_pagewords']['type_size']), 16)
        self.assertEqual(int(rows['assembly_pagewords']['allocation_size']), 16)
        self.assertNotIn('assembly_short_words', rows)
        self.assertNotIn('assembly_pointer_array', rows)
        self.assertNotIn('assembly_fraction_words', rows)
        self.assertNotIn('assembly_zero_words', rows)
        self.assertEqual(int(rows['assembly_unsized_words']['type_size']),24)
        self.assertEqual(int(rows['assembly_unsized_words']['allocation_size']),24)
        subprocess.run([str(self.work / 'check'), str(self.work / 'debug.btf')], check=True)
        subprocess.run([str(self.work / 'check'), str(self.work / 'debug.btf'),
                        'assembly_unsized_words','3'], check=True)
        self.assertEqual((self.work / 'control.text').read_bytes(),
                         (self.work / 'debug.text').read_bytes())
        maps = [subprocess.check_output(['llvm-nm', '-n', '--print-size', str(self.work / n)])
                for n in ('control', 'debug')]
        self.assertEqual(*maps)

    def test_typed_import_keeps_source_array_element(self):
        symbols = self.work / 'symbols.tsv'
        output = subprocess.check_output(['llvm-nm', '--defined-only', str(self.work / 'debug')], text=True)
        symbols.write_text(''.join(p[2] + ' ' + p[0] + '\n'
            for line in output.splitlines() if len(p := line.split()) == 3 and
            p[2] in ('assembly_pagewords','assembly_unsized_words')))
        env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(symbols),
               'EBPFOS_ROUTE_BTF': str(self.work / 'control.btf'),
               'EBPFOS_ROUTE_RUNTIME_BTF': str(self.work / 'debug.btf')}
        fixed = self.work / 'import.bc'
        subprocess.run(['opt', '-load-pass-plugin=' + str(self.globals_plugin),
                        '-passes=ebpfos-native-globals,globaldce,verify',
                        str(self.work / 'control.0.5.precodegen.bc'), '-o', str(fixed)],
                       env=env, check=True)
        obj = self.work / 'import.o'
        subprocess.run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', str(fixed),
                        '-o', str(obj)], check=True)
        subprocess.run([str(self.work / 'check'), str(obj)], check=True)
        subprocess.run([str(self.work / 'check'), str(obj),'assembly_unsized_words','3'], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('native-plugin', 'globals-plugin', 'pahole', 'probe', 'libbpf', 'work'):
        parser.add_argument('--' + key, type=Path, required=True)
    for key, value in vars(parser.parse_args()).items():
        setattr(ArrayStorage, key, value.resolve())
    unittest.main(argv=['test_array_var_btf.py'])
