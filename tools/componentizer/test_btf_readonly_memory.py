#!/usr/bin/env python3
"""Read-only primitive contracts retain addresses and grant no pointer trust."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE = r'''
typedef unsigned long word;
enum choice { FIRST, SECOND };
struct record { word value; };
word read_void(const void *p) { return *(const word *)p; }
word read_char(const unsigned char *p, word n) { return p[n & 15]; }
word read_enum(const enum choice *p) { return *p; }
word compare_void(const void *p) { return p == 0; }
word read_record(const struct record *p) { return p->value; }
void write_void(const void *p, word n) { *(word *)p = n; }
const void *saved;
word escape_void(const void *p) { saved = p; return *(const word *)p; }
word returned_void(const void *p) { return (word)p; }
extern word external_read(const void *) __attribute__((pure));
word unknown_capture(const void *p) { return external_read(p); }
word tagged(const word __attribute__((btf_type_tag("user"))) *p) { return *p; }
word explicit_contract(const void *p __attribute__((btf_decl_tag("arg:ctx")))) { return p != 0; }
word other_contract(const void *p __attribute__((btf_decl_tag("guarded")))) { return p != 0; }
__attribute__((noinline)) word called_read(const void *p) { return *(const word *)p; }
word caller(const void *p) { return called_read(p); }
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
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

    (a.out / 'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks', '-target',
        'bpf', '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    run('before', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'source.bc', '-o', a.out / 'before.o'])
    env = {**os.environ, 'EBPFOS_TYPE_BTF': str((a.out / 'before.o').resolve())}
    lower = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-btf-call-types,verify']
    first = json.loads(run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'typed.bc'], env))
    second = json.loads(run('repeat', [*lower, a.out / 'typed.bc', '-o', a.out / 'twice.bc'], env))
    assert first['call_parameters'] == 7, first  # Six primitive inputs + native record.
    assert first['unused_pointer_operands'] == 0, first
    assert second['call_parameters'] == 0 and second['unused_pointer_operands'] == 0, second
    assert (a.out / 'typed.bc').read_bytes() == (a.out / 'twice.bc').read_bytes()
    run('unchanged-bodies', ['llvm-diff-18', a.out / 'source.bc', a.out / 'typed.bc'])
    run('after', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'typed.bc', '-o', a.out / 'after.o'])
    types = btf_types(a.out / 'after.o')
    functions = {t['name']: (i, types[t['target']]) for i, t in types.items() if t['kind'] == 12}
    tags = {(t['target'], t['name'], struct.unpack('<i', t['payload'])[0])
            for t in types.values() if t['kind'] == 17}
    for name in ('read_void', 'read_char', 'read_enum', 'compare_void', 'called_read', 'caller'):
        assert (functions[name][0], 'arg:untrusted', 0) in tags, name
    for name in ('write_void', 'escape_void', 'returned_void', 'unknown_capture', 'tagged', 'explicit_contract', 'other_contract'):
        assert (functions[name][0], 'arg:untrusted', 0) not in tags, name
    assert not any(t['name'] in ('arg:trusted', 'arg:nonnull') for t in types.values() if t['kind'] == 17)
    before = sections((a.out / 'before.o').read_bytes())[1]
    after = sections((a.out / 'after.o').read_bytes())[1]
    assert all(data == after[name][1] for name, (header, data) in before.items() if header[2] & 4)
    summary = dict(readonly_primitive_inputs=6, executable_bytes_unchanged=True,
        addresses_and_null_calls_preserved=True, writes_escapes_and_tags_excluded=True,
        no_trust_or_nonnull_granted=True, idempotent=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
