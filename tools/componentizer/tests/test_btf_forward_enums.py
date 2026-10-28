#!/usr/bin/env python3
"""Incomplete enum metadata must use an unambiguous matching-image definition."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections

SOURCE = r'''
enum status;
enum wide_status;
enum unavailable;
struct callbacks {
    enum status (*small)(void);
    enum wide_status (*wide)(void);
    enum unavailable (*missing)(void);
};
struct object { struct callbacks callbacks; unsigned long value; };
struct object state = { .value = 123 };
unsigned long enum_read(unsigned long mask) { return state.value ^ mask; }
enum complete_status { SOURCE_VALUE = 17 };
enum complete_status complete_return(void) { return SOURCE_VALUE; }
'''

BUILDER = r'''
#include <bpf/btf.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    struct btf *btf = btf__new_empty();
    if (btf__add_int(btf, "long unsigned int", 8, 0) < 0) return 1;
    int small = btf__add_enum(btf, "status", 4);
    if (small < 0 || btf__add_enum_value(btf, "OK", 3) < 0 ||
        btf__add_enum_value(btf, "FAIL", -7) < 0) return 1;
    if (btf__add_enum64(btf, "wide_status", 8, false) < 0 ||
        btf__add_enum64_value(btf, "WIDE", 1ULL << 40) < 0) return 1;
    if (btf__add_enum(btf, "complete_status", 4) < 0 ||
        btf__add_enum_value(btf, "DIFFERENT_VALUE", 23) < 0) return 1;
    int mode = atoi(argv[2]);
    if (mode == 1 && (btf__add_enum(btf, "status", 4) < 0 ||
        btf__add_enum_value(btf, "OTHER", 99) < 0)) return 1;
    if (mode == 2 && btf__add_decl_tag(btf, "annotated", small, -1) < 0) return 1;
    __u32 size; const void *data = btf__raw_data(btf, &size);
    FILE *file = fopen(argv[1], "wb");
    if (!file || fwrite(data, 1, size, file) != size || fclose(file)) return 1;
    btf__free(btf); return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(name, argv, env=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True, env=env)
        (a.out / (name + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(argv=argv, returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    root = Path(__file__).resolve().parents[3]
    (a.out / 'source.c').write_text(SOURCE)
    (a.out / 'image.c').write_text(BUILDER)
    run('builder', ['clang-18', a.out / 'image.c', '-I', root / 'kernel/tools/lib',
        '-I', root / 'kernel/tools/include', '-l:libbpf.so.1', '-o', a.out / 'image'])
    run('source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
        '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    run('before', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'source.bc', '-o', a.out / 'before.o'])
    before = btf_types(a.out / 'before.o')
    before_enums = {t['name']: t for t in before.values() if t['kind'] in (6, 19)}
    assert before_enums['status']['target'] == before_enums['wide_status']['target'] == 0
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-btf-types,verify']
    for mode, expected in ((0, 2), (1, 1), (2, 1)):
        prefix = str(mode)
        run(prefix + '-image', [a.out / 'image', a.out / (prefix + '.btf'), mode])
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str((a.out / (prefix + '.btf')).resolve())}
        first = json.loads(run(prefix + '-lower', [*opt, a.out / 'source.bc',
            '-o', a.out / (prefix + '.bc')], env))
        assert first['forward_enums'] == expected, first
        second = json.loads(run(prefix + '-repeat', [*opt, a.out / (prefix + '.bc'),
            '-o', a.out / (prefix + '-twice.bc')], env))
        assert second['forward_enums'] == 0, second
        text = run(prefix + '-ir', ['llvm-dis-18', a.out / (prefix + '.bc'), '-o', '-'])
        twice = run(prefix + '-twice-ir', ['llvm-dis-18', a.out / (prefix + '-twice.bc'), '-o', '-'])
        assert text.splitlines()[1:] == twice.splitlines()[1:]
        run(prefix + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            a.out / (prefix + '.bc'), '-o', a.out / (prefix + '.o')])
        enums = {t['name']: t for t in btf_types(a.out / (prefix + '.o')).values()
                 if t['kind'] in (6, 19)}
        assert enums['wide_status']['kind'] == 19 and enums['wide_status']['target'] == 8
        assert enums['wide_status']['count'] == 1
        _, low, high = struct.unpack('<III', enums['wide_status']['payload'])
        assert low | high << 32 == 1 << 40
        assert enums['status']['target'] == (4 if mode == 0 else 0), enums
        if mode == 0:
            assert enums['status']['count'] == 2
            assert [value for _, value in struct.iter_unpack('<Ii', enums['status']['payload'])] == [3, -7]
        assert enums['unavailable'] == before_enums['unavailable']
        assert enums['complete_status'] == before_enums['complete_status']
        original = sections((a.out / 'before.o').read_bytes())[1]
        fixed = sections((a.out / (prefix + '.o')).read_bytes())[1]
        assert all(data == fixed[name][1] for name, (header, data) in original.items() if header[2] & 4)
    summary = dict(forward_enum_and_enum64_completed=True,
        ambiguous_annotated_absent_and_complete_enums_preserved=True,
        executable_bytes_unchanged=True, idempotent=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
