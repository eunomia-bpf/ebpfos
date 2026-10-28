from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Zero-extent argument contracts must exclude observed pointer values."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections

SOURCE = r'''
typedef unsigned long word;
__attribute__((noinline)) word ignored(const void *p, word n) { return n * 17 + 3; }
word forwarded(const void *p, word n) { return ignored(p, n); }
word primitive(const unsigned char *p, word n) { return n ^ 123; }
word comparison(const void *p) { return p == 0; }
word address(const void *p) { return (word)p; }
word read_value(const void *p) { return *(const word *)p; }
void *saved;
word capture(void *p) { saved = p; return 9; }
__attribute__((nonnull(1))) word required(const void *p, word n) { return n + 11; }
word floating(const double *p, word n) { return n + 13; }
word tagged(void __attribute__((btf_type_tag("user"))) *p, word n) { return n; }
word explicit_contract(void *p __attribute__((btf_decl_tag("arg:ctx"))), word n) { return n; }
word other_contract(void *p __attribute__((btf_decl_tag("guarded"))), word n) { return n; }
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

    (a.out / 'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-O2', '-g', '-target', 'bpf',
        '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    run('before', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out / 'source.bc',
        '-o', a.out / 'before.o'])
    env = {**os.environ, 'EBPFOS_TYPE_BTF': str((a.out / 'before.o').resolve())}
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-btf-call-types,verify']
    first = json.loads(run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'typed.bc'], env))
    second = json.loads(run('repeat', [*opt, a.out / 'typed.bc', '-o', a.out / 'twice.bc'], env))
    # Per-function BTF and body assertions below define the contract; totals can grow.
    assert second['call_parameters'] == 0, second
    assert assert_same_ir(a.out / 'typed.bc', a.out / 'twice.bc') is None
    run('after', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out / 'typed.bc',
        '-o', a.out / 'after.o'])
    types = btf_types(a.out / 'after.o')
    functions = {i: t['name'] for i, t in types.items() if t['kind'] == 12}
    tags = {(functions[t['target']], t['name'], struct.unpack('<i', t['payload'])[0])
            for t in types.values() if t['kind'] == 17 and t['target'] in functions}
    for name in ('ignored', 'forwarded', 'primitive', 'comparison', 'required'):
        assert (name, 'arg:untrusted', 0) in tags, (name, tags)
    for name in ('address', 'read_value', 'capture', 'floating', 'tagged', 'explicit_contract', 'other_contract'):
        assert (name, 'arg:untrusted', 0) not in tags, (name, tags)
    assert ('read_value', 'arg:nonnull', 0) in tags
    assert ('explicit_contract', 'arg:ctx', 0) in tags
    before = sections((a.out / 'before.o').read_bytes())[1]
    after = sections((a.out / 'after.o').read_bytes())[1]
    def function_bytes(label, object_path, contents):
        symbols = run(label, ['llvm-readelf-18', '--symbols', '--wide', object_path])
        result = {}
        for line in symbols.splitlines():
            fields = line.split()
            if len(fields) != 8 or fields[3] != 'FUNC':
                continue
            offset, size = int(fields[1], 16), int(fields[2])
            result[fields[7]] = contents['.text'][1][offset:offset+size]
        return result
    original = function_bytes('before-symbols', a.out / 'before.o', before)
    lowered = function_bytes('after-symbols', a.out / 'after.o', after)
    assert original.keys() == lowered.keys()
    for name, code in original.items():
        if name != 'forwarded':
            assert code == lowered[name], name
    assert first['unused_pointer_operands'] == 1, first
    assert second['unused_pointer_operands'] == 0, second
    summary = dict(zero_extent_arguments=3, leaf_executable_bytes_unchanged=True,
        unobserved_forwarded_operand_is_null=True,
        observed_values_excluded=True, explicit_contracts_preserved=True,
        idempotent=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
