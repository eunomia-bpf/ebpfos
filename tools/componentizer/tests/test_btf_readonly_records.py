from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Scalar field reads use generic memory without inventing native identity."""
import argparse
import json
import os
import re
from pathlib import Path
import struct
import subprocess
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections

SOURCE = r'''
typedef unsigned long word;
struct record { word value; const word *nested; unsigned flag:7; int signed_flag:9; };
struct member { word value; };
word view_before(const struct member *p) { return *(const word *)((const char *)p - 8); }
word view_after(const struct member *p) { return *(const word *)((const char *)p + 8); }
word view_inside(const struct member *p) { return p->value; }
void write_view(struct member *p, word n) { *(word *)((char *)p - 8)=n; }
word escape_view(const struct member *p) { return (word)((const char *)p - 8); }
word declared_view(const struct member *p __attribute__((btf_decl_tag("arg:ctx")))) { return *(const word *)((const char *)p - 8); }
struct __attribute__((btf_decl_tag("owner"))) declared_record { word value; };
union choice { word value; unsigned char bytes[8]; };
struct opaque;
word address_guard(const struct opaque *p) {
    if(!p || ((word)p&7) || (word)p >= (word)-4095L)return 17;
    return *(const volatile word *)&((const struct record *)p)->value;
}
extern int memcmp(const void *,const void *,word);
word described_forward(const struct record *p,const struct record *q,word n) { return memcmp(p,q,n)==0; }
word read_record(const struct record *p) { return p ? p->value + p->signed_flag : 9; }
word read_union(const union choice *p) { return p ? p->value : 17; }
__attribute__((noinline)) word read_leaf(const struct record *p) { return p->value; }
word read_forward(const struct record *p) { return read_leaf(p); }
word read_volatile_record(const struct record *p) { return *(const volatile word *)&p->value; }
word read_volatile_primitive(const volatile word *p) { return *p; }
__attribute__((noinline)) word volatile_leaf(const struct record *p) { return *(const volatile word *)&p->value; }
word volatile_forward(const struct record *p) { return volatile_leaf(p); }
word read_nested(const struct record *p) { return *p->nested; }
word read_volatile_nested(const struct record *p) { return *(const volatile word *)p->nested; }
void write_record(const struct record *p, word v) { ((struct record *)p)->value = v; }
word volatile_rmw(volatile word *p) { return (*p)++; }
word atomic_rmw(struct record *p) { return __atomic_fetch_add(&p->value, 1, __ATOMIC_SEQ_CST); }
const struct record *saved;
word escape_record(const struct record *p) { saved = p; return p->value; }
word encode_record(const struct record *p) { return (word)p; }
word tagged(const struct record __attribute__((btf_type_tag("user"))) *p) { return p->value; }
word explicit_contract(const struct record *p __attribute__((btf_decl_tag("arg:ctx")))) { return p->value; }
word record_contract(const struct declared_record *p) { return p->value; }
extern word unknown(const struct record *) __attribute__((pure));
word unknown_forward(const struct record *p) { return unknown(p); }
extern _Bool backend_compare(unsigned,word,word)
    __asm__("llvm.bpf.compare.i64.i64");
word backend_numeric_read(const struct record *p,word limit) {
    word count=((word)p&7)+limit;
    if(backend_compare(34,count,1))return *(const volatile word *)&p->value;
    return p->value+1;
}
word backend_numeric_escape(const struct record *p,word limit) {
    saved=p;
    if(backend_compare(34,((word)p&7)+limit,1))return p->value;
    return 9;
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
        r = subprocess.run(argv, text=True, capture_output=True, env=env)
        (a.out / (name + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(argv=argv, returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    (a.out / 'source.c').write_text(SOURCE)
    (a.out / 'image.c').write_text('''typedef unsigned long word;
struct member { word value; };
word view_before(const struct member *p) { return p->value; }
word view_after(const struct member *p) { return p->value; }
word view_inside(const struct member *p) { return p->value; }
void write_view(struct member *p, word n) { p->value=n; }
word escape_view(const struct member *p) { return (word)p; }
word declared_view(const struct member *p) { return p->value; }
''')
    run('image', ['clang-18', '-O2', '-g', '-target', 'bpf', '-c',
        a.out / 'image.c', '-o', a.out / 'image.o'])
    run('source', ['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks',
        '-target', 'bpf', '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    run('before', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'source.bc', '-o', a.out / 'before.o'])
    env = {**os.environ, 'EBPFOS_TYPE_BTF': str((a.out / 'image.o').resolve())}
    lower = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-btf-call-types,verify']
    first = json.loads(run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'typed.bc'], env))
    second = json.loads(run('repeat', [*lower, a.out / 'typed.bc', '-o', a.out / 'twice.bc'], env))
    # Per-function BTF and body assertions below define the contract; totals can grow.
    assert second['call_parameters'] == 0 and second['unused_pointer_operands'] == 0, second
    assert assert_same_ir(a.out / 'typed.bc', a.out / 'twice.bc') is None
    run('unchanged-bodies', ['llvm-diff-18', a.out / 'source.bc', a.out / 'typed.bc'])
    ir = run('typed-ir', ['llvm-dis-18', a.out / 'typed.bc', '-o', '-'])
    assert ir.count('!ebpfos.source.value-abi') >= 13
    assert 'ptrtoint' in ir and 'and i64' in ir
    run('after', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'typed.bc', '-o', a.out / 'after.o'])
    types = btf_types(a.out / 'after.o')
    functions = {t['name']: (i, types[t['target']]) for i, t in types.items() if t['kind'] == 12}
    tags = {(t['target'], t['name'], struct.unpack('<i', t['payload'])[0])
            for t in types.values() if t['kind'] == 17}
    for name in ('read_record', 'read_union', 'read_leaf', 'read_forward',
                 'read_volatile_record', 'volatile_leaf', 'volatile_forward',
                 'view_before', 'view_after', 'view_inside', 'address_guard', 'described_forward', 'backend_numeric_read'):
        assert any((functions[name][0], role, 0) in tags for role in ('arg:untrusted', 'arg:nonnull')), name
        proto = functions[name][1]
        _, parameter = struct.unpack('<II', proto['payload'][:8])
        assert types[parameter]['kind'] == 2, name
        if name == 'view_inside':
            # A matching native record with a fixed, required scalar read now
            # keeps its read-only contract. The out-of-record controls above
            # still erase identity and gain no record access authority.
            assert (functions[name][0], 'arg:nonnull', 0) in tags
            assert (functions[name][0], 'arg:readonly', 0) in tags
            target = types[parameter]['target']
            while types[target]['kind'] in (8, 9, 10, 11):
                target = types[target]['target']
            assert types[target]['kind'] == 4 and types[target]['name'] == 'member'
        else:
            assert types[parameter]['target'] == 0, name
    for offset in (0,8):
        _, parameter=struct.unpack_from('<II',functions['described_forward'][1]['payload'],offset)
        assert types[parameter]['kind']==2 and types[parameter]['target']==0
    assert (functions['described_forward'][0],'arg:untrusted',1) in tags
    assert (functions['read_volatile_primitive'][0], 'arg:nonnull', 0) in tags
    # Erased out-of-record views still retain their source identity for
    # linking. The bounded view keeps its ordinary record description.
    assert re.search(r'^define[^\n]*@view_before\([^\n]*!ebpfos.source.value-abi', ir, re.M)
    for name in ('write_view', 'escape_view', 'declared_view'):
        _, parameter = struct.unpack('<II', functions[name][1]['payload'][:8])
        target = types[parameter]['target']
        while types[target]['kind'] in (8, 9, 10, 11):
            target = types[target]['target']
        assert types[target]['kind'] == 4 and types[target]['name'] == 'member', name
    for name in ('read_nested', 'read_volatile_nested', 'write_record', 'volatile_rmw',
                 'atomic_rmw', 'escape_record', 'encode_record',
                 'tagged', 'explicit_contract', 'record_contract', 'unknown_forward', 'backend_numeric_escape'):
        assert (functions[name][0], 'arg:untrusted', 0) not in tags, name
    assert (functions['volatile_rmw'][0], 'arg:nonnull', 0) in tags  # Existing writable-scalar rule.
    assert (functions['atomic_rmw'][0], 'arg:nonnull', 0) in tags  # Complete source scalar field, without native identity.
    assert not any(t['name']=='arg:trusted' for t in types.values() if t['kind']==17)
    before = sections((a.out / 'before.o').read_bytes())[1]
    after = sections((a.out / 'after.o').read_bytes())[1]
    assert all(data == after[name][1] for name, (header, data) in before.items() if header[2] & 4)

    # The full pipeline also checks literal address choices through global
    # readers. Native member bounds alone cannot represent these views.
    run('full-types', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-btf-types,verify', a.out / 'source.bc', '-o', a.out / 'full.bc'], env)
    full_ir = run('full-ir', ['llvm-dis-18', a.out / 'full.bc', '-o', '-'])
    bodies = dict(re.findall(r'^define[^\n]*@([^ (]+)[^\n]*\{\n(.*?)^}', full_ir, re.M | re.S))
    for name in ('view_before', 'view_after', 'view_inside'):
        assert '@__ebpfos_read_' not in bodies[name] and re.search(r'\bload\b', bodies[name]), name
    for name in ('write_view', 'escape_view', 'declared_view'):
        assert '@__ebpfos_read_' not in bodies[name], name

    # Exercise logical source contracts after physical pointee erasure.
    (a.out / 'wrong.c').write_text(SOURCE.replace('word value;', 'word other;').replace('->value', '->other'))
    run('wrong-source', ['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks',
        '-target', 'bpf', '-emit-llvm', '-c', a.out / 'wrong.c', '-o', a.out / 'wrong.bc'])
    header = Path(__file__).resolve().parents[1] / 'component_link/unit_types.h'
    (a.out / 'check.cpp').write_text('#include "llvm/BinaryFormat/Dwarf.h"\n#include "llvm/IR/Module.h"\n#include "' + str(header) + '"\n' + r'''
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
  LLVMContext context; SMDiagnostic error;
  auto before=parseIRFile(argv[1],error,context), after=parseIRFile(argv[2],error,context), wrong=parseIRFile(argv[3],error,context);
  if (!before || !after || !wrong)return 1;
  for (auto name:{"read_record","read_union","read_leaf","read_forward",
                  "read_volatile_record","volatile_leaf","volatile_forward", "view_before", "view_after", "view_inside", "described_forward"}) {
    if (!component_link::sameUnitSourceTypes(*before->getFunction(name),*after->getFunction(name)))return 2;
    if (component_link::sameUnitSourceTypes(*wrong->getFunction(name),*after->getFunction(name)))return 3;
  }
  if (!component_link::sameUnitSourceTypes(*before->getFunction("address_guard"),*after->getFunction("address_guard")))return 4;
  return 0;
}
''')
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
        '--libs', 'core', 'irreader'], text=True).split()
    run('build-check', ['clang++-18', *flags, '-std=c++17', a.out / 'check.cpp', '-o', a.out / 'check'])
    run('source-contracts', [a.out.resolve() / 'check', a.out / 'source.bc', a.out / 'typed.bc', a.out / 'wrong.bc'])
    summary = dict(numeric_address_guards_preserved=True, backend_integer_comparisons_preserved=True, readonly_nocapture_callee_contracts=True, readonly_scalar_record_inputs=12, readonly_volatile_primitive_inputs=1,
        executable_bytes_unchanged=True, volatile_instructions_preserved=True,
        source_signatures_retained=True, pointer_loads_writes_escapes_and_tags_excluded=True,
        incompatible_source_layout_rejected=True,
        readonly_inputs_gain_no_native_identity_trust_extent_or_nonnull=True, idempotent=True,
        incompatible_native_member_views_erased=2, closed_native_member_uses_untrusted_readers=True,
        stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
