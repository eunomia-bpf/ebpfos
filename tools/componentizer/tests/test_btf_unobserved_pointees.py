from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Zero-extent pointer descriptions retain values and source contracts."""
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
typedef word (*callback)(word);
struct incomplete;
struct record { word value; };
union overlay { word value; unsigned char bytes[8]; };
word ignored_callback(callback p, word n) { return n * 17 + 3; }
word ignored_incomplete(struct incomplete *p, word n) { return n ^ 123; }
word ignored_record(struct record *p, word n) { return n + 11; }
word ignored_union(union overlay *p, word n) { return n - 13; }
word called_callback(callback p, word n) { return p(n); }
word compared_callback(callback p) { return p == 0; }
word equal_callbacks(callback p, callback q) { return p != q; }
word encoded_callback(callback p, word n) { return (word)p ^ n; }
callback saved;
word captured_callback(callback p) { saved = p; return 9; }
word compared_incomplete(struct incomplete *p) { return p == 0; }
word equal_incomplete(struct incomplete *p, struct incomplete *q) { return p == q; }
word ordered_incomplete(struct incomplete *p, struct incomplete *q) { return p < q; }
word read_record(struct record *p) { return p->value; }
__attribute__((nonnull(1))) word required(struct incomplete *p, word n) { return n; }
word tagged(struct record __attribute__((btf_type_tag("user"))) *p, word n) { return n; }
word explicit_contract(callback p __attribute__((btf_decl_tag("arg:ctx"))), word n) { return n; }
word other_contract(callback p __attribute__((btf_decl_tag("guarded"))), word n) { return n; }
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
    run('source', ['clang-18', '-O2', '-g', '-target', 'bpf', '-emit-llvm', '-c',
        a.out / 'source.c', '-o', a.out / 'source.bc'])
    run('before', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'source.bc', '-o', a.out / 'before.o'])
    env = {**os.environ, 'EBPFOS_TYPE_BTF': str((a.out / 'before.o').resolve())}
    lower = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-btf-call-types,verify']
    first = json.loads(run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'typed.bc'], env))
    second = json.loads(run('repeat', [*lower, a.out / 'typed.bc', '-o', a.out / 'twice.bc'], env))
    assert first['call_parameters'] == 11, first  # Ten erased pointers, plus read_record.
    assert second['call_parameters'] == 0, second
    assert assert_same_ir(a.out / 'typed.bc', a.out / 'twice.bc') is None
    run('after', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'typed.bc', '-o', a.out / 'after.o'])
    types = btf_types(a.out / 'after.o')
    functions = {t['name']: (i, types[t['target']]) for i, t in types.items() if t['kind'] == 12}
    tags = {(t['target'], t['name'], struct.unpack('<i', t['payload'])[0])
        for t in types.values() if t['kind'] == 17}
    positives = ('ignored_callback', 'ignored_incomplete', 'ignored_record', 'ignored_union',
                 'compared_callback', 'compared_incomplete', 'equal_callbacks', 'equal_incomplete')
    for name in positives:
        fid, proto = functions[name]
        count = 2 if name.startswith('equal_') else 1
        for index in range(count):
            parameter = struct.unpack_from('<II', proto['payload'], index * 8)[1]
            assert types[parameter]['kind'] == 2 and types[parameter]['target'] == 0, (name, types[parameter])
            assert (fid, 'arg:untrusted', index) in tags
    for name in ('called_callback', 'captured_callback', 'encoded_callback', 'ordered_incomplete',
                 'required', 'tagged', 'explicit_contract', 'other_contract'):
        assert (functions[name][0], 'arg:untrusted', 0) not in tags, name
    # The observed fixed scalar reader now keeps a native read-only contract.
    # None of the ignored/compared pointer controls gains that authority.
    reader = functions['read_record'][0]
    assert (reader, 'arg:nonnull', 0) in tags
    assert (reader, 'arg:readonly', 0) in tags
    assert not any(role == 'arg:trusted' or
                   (role == 'arg:nonnull' and (target, index) != (reader, 0))
                   for target, role, index in tags)
    before = sections((a.out / 'before.o').read_bytes())[1]
    after = sections((a.out / 'after.o').read_bytes())[1]
    assert all(data == after[name][1] for name, (header, data) in before.items() if header[2] & 4)

    # Exercise the actual component-link source comparison across the erased
    # ABI, including a same-size record with an incompatible field name.
    (a.out / 'wrong.c').write_text(SOURCE.replace('word value;', 'word other;').replace('p->value', 'p->other'))
    run('wrong-source', ['clang-18', '-O2', '-g', '-target', 'bpf', '-emit-llvm', '-c',
        a.out / 'wrong.c', '-o', a.out / 'wrong.bc'])
    header = Path(__file__).resolve().parents[1] / 'component_link/unit_types.h'
    (a.out / 'check.cpp').write_text('#include "llvm/BinaryFormat/Dwarf.h"\n#include "llvm/IR/Module.h"\n#include "' + str(header) + '"\n' + r'''
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
  LLVMContext context; SMDiagnostic error;
  auto before=parseIRFile(argv[1],error,context), after=parseIRFile(argv[2],error,context), wrong=parseIRFile(argv[3],error,context);
  if (!before || !after || !wrong)return 1;
  for (auto name:{"ignored_callback","ignored_incomplete","ignored_record","ignored_union",
                  "compared_callback","compared_incomplete","equal_callbacks","equal_incomplete"})
    if (!component_link::sameUnitSourceTypes(*before->getFunction(name),*after->getFunction(name)))return 2;
  if (component_link::sameUnitSourceTypes(*wrong->getFunction("ignored_record"),*after->getFunction("ignored_record")))return 3;
  return 0;
}
''')
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
        '--libs', 'core', 'irreader'], text=True).split()
    run('build-check', ['clang++-18', *flags, '-std=c++17', a.out / 'check.cpp', '-o', a.out / 'check'])
    run('source-contracts', [a.out.resolve() / 'check', a.out / 'source.bc', a.out / 'typed.bc', a.out / 'wrong.bc'])
    summary = dict(zero_extent_pointees=10, executable_bytes_unchanged=True,
        equality_values_preserved=True, other_observed_pointers_and_contracts_excluded=True,
        source_signatures_preserved=True,
        incompatible_source_layout_rejected=True, idempotent=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
