from tests.compiler.ir import assert_same_ir
from tests.compiler.btf import storage_size
#!/usr/bin/env python3
"""Primitive memory contracts retain source operations and caller obligations."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections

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
void write_word(word *p, word n) { *p=n; }
void write_half(unsigned short *p, word n) { *p=n; }
void write_enum(enum choice *p, enum choice n) { *p=n; }
void write_volatile(volatile word *p, word n) { *p=n; }
word read_write_word(word *p, word n) { word old=*p; *p=old+n; return old; }
void write_byte_view(unsigned int *p, word n) { ((unsigned char *)p)[1]=n; }
void write_bool(_Bool *p, word n) { *p=n; }
void null_sensitive(word *p, word n) { if(p)*p=n; }
void conditional_output(word *p, word n) { if(n)*p=n; }
void oversized(unsigned int *p, word n) { *(word *)p=n; }
void const_write(const word *p, word n) { *(word *)p=n; }
void atomic_write(word *p, word n) { __atomic_fetch_add(p,n,__ATOMIC_RELAXED); }
unsigned int atomic_compare(unsigned int *p, unsigned int expected, unsigned int n) {
    __atomic_compare_exchange_n(p,&expected,n,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);
    return expected;
}
void atomic_null_sensitive(word *p, word n) { if(p)__atomic_fetch_add(p,n,__ATOMIC_RELAXED); }
void atomic_oversized(unsigned int *p, word n) { __atomic_fetch_add((word *)p,n,__ATOMIC_RELAXED); }
void atomic_const(const word *p, word n) { __atomic_fetch_add((word *)p,n,__ATOMIC_RELAXED); }
void atomic_tagged(word __attribute__((btf_type_tag("user"))) *p, word n) { __atomic_fetch_add(p,n,__ATOMIC_RELAXED); }
void tagged_write(word __attribute__((btf_type_tag("user"))) *p, word n) { *p=n; }
void declared_write(word *p __attribute__((btf_decl_tag("arg:ctx"))), word n) { *p=n; }
extern void unknown_write(word *);
void forwarded_write(word *p, word n) { *p=n; unknown_write(p); }
__attribute__((noinline)) void output_leaf(word *p, word n) { if(n&1)*p=n; }
__attribute__((noinline)) void output_forward(word *p, word n) { output_leaf(p,n); }
void output_nested(word *p, word n) { output_forward(p,n); }
__attribute__((noinline)) void guarded_leaf(word *p, word n) { if(p)*p=n; }
void guarded_forward(word *p, word n) { guarded_leaf(p,n); }
void const_forward(const word *p, word n) { output_leaf((word *)p,n); }
void oversized_forward(unsigned int *p, word n) { output_leaf((word *)p,n); }
void offset_forward(word *p, word n) { output_leaf(p+1,n); }
void tagged_forward(word __attribute__((btf_type_tag("user"))) *p, word n) { output_leaf(p,n); }
__attribute__((noinline)) void encoded_leaf(word *p, word n) { *(word *)((word)p&~7UL)=n; }
void encoded_forward(word *p, word n) { encoded_leaf(p,n); }
__attribute__((noinline)) word required_read(const word *p __attribute__((btf_decl_tag("arg:nonnull")))) {
    return *(const volatile word *)p;
}
__attribute__((noinline)) word required_read_forward(const word *p) { return required_read(p); }
word required_read_outer(const word *p) { return required_read_forward(p); }
word required_read_offset(const word *p) { return required_read(p+1); }
word required_read_optional(const word *p) { return p ? required_read(p) : 9; }
word wide_read(const word *p) { return p[0]+p[1]; }
__attribute__((noinline)) word mandatory_reader(const word *p) {
    return *(const volatile word *)p;
}
__attribute__((noinline)) word mandatory_forward(const word *p) { return mandatory_reader(p); }
word mandatory_outer(const word *p) { return mandatory_forward(p); }
word mandatory_optional(const word *p, word take) { return take ? mandatory_reader(p) : 9; }
word mandatory_nullable(const word *p) { return p ? mandatory_reader(p) : 9; }
const struct record image_record={7};
__attribute__((noinline)) word image_record_reader(const struct record *p) {
    return *(const volatile word *)&p->value;
}
__attribute__((noinline)) word image_record_outer(const struct record *p) {
    return image_record_reader(p);
}
word image_record_start(void) { return image_record_outer(&image_record); }
struct pointer_record { const word *p; };
__attribute__((noinline)) word image_pointer_reader(const struct pointer_record *p
    __attribute__((btf_decl_tag("arg:nonnull")))) {
    return *(const volatile word *)p->p;
}
__attribute__((noinline)) word image_address_only(const struct record *p) { return p!=0; }
word image_address_start(void) { return image_address_only(&image_record); }
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--component-plugin', type=Path)
    p.add_argument('--unit-extractor', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(name, argv, env=None, rejection=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True, env=env)
        (a.out / (name + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(argv=argv, returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if rejection is None:
            r.check_returncode()
        else:
            assert r.returncode != 0 and rejection in r.stderr, r.stderr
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
    # Per-function BTF and body assertions below define the contract; totals can grow.
    assert first['unused_pointer_operands'] == 0, first
    assert second['call_parameters'] == 0 and second['unused_pointer_operands'] == 0, second
    assert assert_same_ir(a.out / 'typed.bc', a.out / 'twice.bc') is None
    run('unchanged-bodies', ['llvm-diff-18', a.out / 'source.bc', a.out / 'typed.bc'])
    run('after', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'typed.bc', '-o', a.out / 'after.o'])
    types = btf_types(a.out / 'after.o')
    functions = {t['name']: (i, types[t['target']]) for i, t in types.items() if t['kind'] == 12}
    tags = {(t['target'], t['name'], struct.unpack('<i', t['payload'])[0])
            for t in types.values() if t['kind'] == 17}
    for name in ('read_void', 'read_char', 'read_enum', 'compare_void', 'called_read', 'caller', 'read_record'):
        assert any((functions[name][0], role, 0) in tags for role in ('arg:untrusted', 'arg:nonnull')), name
    for name in ('write_void', 'escape_void', 'returned_void', 'unknown_capture', 'tagged', 'explicit_contract', 'other_contract'):
        assert (functions[name][0], 'arg:untrusted', 0) not in tags, name
    readers=('required_read','required_read_forward','required_read_outer',
             'mandatory_reader','mandatory_forward','mandatory_outer','read_enum','read_record',
             'image_record_reader','image_record_outer','wide_read','required_read_offset','read_char')
    for name in readers:
        assert (functions[name][0],'arg:readonly',0) in tags,name
        assert (functions[name][0],'arg:nonnull',0) in tags,name
        assert (functions[name][0],'arg:untrusted',0) not in tags,name
    # Both a two-word read and a forwarded read at the second word require
    # sixteen bytes from the original argument, including its prefix.
    for name in ('wide_read','required_read_offset'):
        pointer=types[struct.unpack_from('<II',functions[name][1]['payload'])[1]]
        assert storage_size(types,pointer['target'])==16,(name,pointer)
    for name in ('required_read_optional',
                 'mandatory_optional','mandatory_nullable'):
        assert (functions[name][0],'arg:readonly',0) not in tags,name
    # The original byte mask proves the complete sixteen-byte reader ABI.
    pointer=types[struct.unpack_from('<II',functions['read_char'][1]['payload'])[1]]
    assert storage_size(types,pointer['target'])==16
    outputs=('atomic_const','forwarded_write','const_write','write_word','write_half','write_enum','write_volatile','read_write_word',
             'write_byte_view','write_bool','conditional_output','atomic_write','atomic_compare',
             'output_leaf','output_forward','output_nested','oversized','atomic_oversized')
    for name in outputs:
        assert (functions[name][0], 'arg:nonnull', 0) in tags, name
        assert (functions[name][0], 'arg:untrusted', 0) not in tags, name
        pointer = types[struct.unpack_from('<II', functions[name][1]['payload'])[1]]
        assert pointer['kind'] == 2, name
        pointee = types[pointer['target']]
        while pointee['kind'] in (8, 9, 10, 11):
            pointee = types[pointee['target']]
        if name in ('oversized','atomic_oversized'):
            # The existing scalar-buffer rule requires eight actual bytes.
            assert pointee['kind']==3 and struct.unpack('<III',pointee['payload'])[2]==8, name
            continue
        assert storage_size(types, pointer['target']) == dict(write_half=2, write_enum=4,
            write_byte_view=4, write_bool=1, atomic_compare=4).get(name, 8), name
    source_ir=run('source-ir', ['llvm-dis-18',a.out/'source.bc','-o','-'])
    definitions=re.findall(r'^define[^\n]*\{\n.*?^}',source_ir,re.M|re.S)
    reversed_definitions=iter(reversed(definitions))
    (a.out/'reversed.ll').write_text(re.sub(r'^define[^\n]*\{\n.*?^}',
        lambda _:next(reversed_definitions),source_ir,flags=re.M|re.S))
    reordered=json.loads(run('reversed-types', [*lower,a.out/'reversed.ll','-o',a.out/'reversed.bc'],env))
    assert reordered['unused_pointer_operands']==0, reordered
    run('reordered-bodies', ['llvm-diff-18', a.out/'typed.bc', a.out/'reversed.bc'])
    run('reversed-object', ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
        a.out/'reversed.bc','-o',a.out/'reversed.o'])
    reversed_types=btf_types(a.out/'reversed.o')
    reversed_functions={t['name']:i for i,t in reversed_types.items() if t['kind']==12}
    reversed_tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0])
        for t in reversed_types.values() if t['kind']==17}
    # Mutation totals can depend on discovery order. The emitted contracts
    # and instruction bodies must be independent of function order.
    def named_contracts(function_ids, contracts):
        names={identity:name for name,identity in function_ids.items()}
        return {(names[target],tag,index) for target,tag,index in contracts if target in names}
    assert named_contracts({name:row[0] for name,row in functions.items()},tags)==named_contracts(reversed_functions,reversed_tags)
    assert all((reversed_functions[name],'arg:nonnull',0) in reversed_tags for name in outputs)
    assert all((reversed_functions[name],'arg:readonly',0) in reversed_tags for name in readers)
    for name in outputs:
        original_pointer=types[struct.unpack_from('<II',functions[name][1]['payload'])[1]]
        reversed_proto=reversed_types[reversed_types[reversed_functions[name]]['target']]
        reversed_pointer=reversed_types[struct.unpack_from('<II',reversed_proto['payload'])[1]]
        assert storage_size(types,original_pointer['target'])==storage_size(reversed_types,reversed_pointer['target']),name
    for name in ('null_sensitive',
                 'atomic_null_sensitive','atomic_tagged',
                 'tagged_write','declared_write','guarded_leaf','guarded_forward',
                 'const_forward','oversized_forward','offset_forward','tagged_forward',
                 'encoded_leaf','encoded_forward'):
        assert (functions[name][0], 'arg:nonnull', 0) not in tags, name
    assert not any(t['name']=='arg:trusted' for t in types.values() if t['kind'] == 17)
    if a.unit_extractor:
        run('prepare', [a.unit_extractor.resolve(),'--input',a.out/'source.bc',
            '--out',a.out/'prepared','--prepare'])
        run('extract', [a.unit_extractor.resolve(),'--input',a.out/'prepared/linked.bc',
            '--out',a.out/'units'])
        import csv
        units={row['function']:row['id'] for row in csv.DictReader(
            (a.out/'units/functions-0.tsv').open(),delimiter='\t')}
        for name in ('output_leaf','output_forward','output_nested'):
            unit=a.out/'units'/(units[name]+'.bc')
            text=run(name+'-unit-ir',['llvm-dis-18',unit,'-o','-'])
            assert len(re.findall(r'^define ',text,re.M))==1, name
            assert '"ebpfos.scalar.writer.extent"="8"' in text, name
            optimized=a.out/(name+'-optimized.bc')
            run(name+'-unit-optimize', ['opt-18','-passes=default<O2>,verify',unit,'-o',optimized])
            run(name+'-unit-types', [*lower,optimized,'-o',a.out/(name+'-unit.bc')],env)
            run(name+'-unit-object', ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
                a.out/(name+'-unit.bc'),'-o',a.out/(name+'-unit.o')])
            unit_types=btf_types(a.out/(name+'-unit.o'))
            root=next(i for i,t in unit_types.items() if t['kind']==12 and t['name']==name)
            assert any(t['kind']==17 and t['target']==root and t['name']=='arg:nonnull'
                and struct.unpack('<i',t['payload'])[0]==0 for t in unit_types.values()),name
    ir=run('typed-ir', ['llvm-dis-18',a.out/'typed.bc','-o','-'])
    assert 'ptr nonnull' not in ir
    before = sections((a.out / 'before.o').read_bytes())[1]
    after = sections((a.out / 'after.o').read_bytes())[1]
    assert all(data == after[name][1] for name, (header, data) in before.items() if header[2] & 4)
    # Production whole-image caller facts, with no hand-written parameter tag,
    # also describe complete scalar records. They do not grant pointer fields
    # or give an address-only interface a memory extent.
    run('closed-image', ['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-closed-image-nonnull,ebpfos-btf-call-types,verify',
        a.out/'source.bc','-o',a.out/'image.bc'],env)
    run('closed-image-bodies',['llvm-diff-18',a.out/'source.bc',a.out/'image.bc'])
    run('closed-image-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
        a.out/'image.bc','-o',a.out/'image.o'])
    image_types=btf_types(a.out/'image.o')
    image_functions={t['name']:i for i,t in image_types.items() if t['kind']==12}
    image_tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0])
        for t in image_types.values() if t['kind']==17}
    for name in ('image_record_reader','image_record_outer'):
        for tag in ('arg:nonnull','arg:readonly'):
            assert (image_functions[name],tag,0) in image_tags,(name,tag)
    for name in ('image_pointer_reader','image_address_only'):
        assert (image_functions[name],'arg:readonly',0) not in image_tags,name
    assert all(data==sections((a.out/'image.o').read_bytes())[1][name][1]
        for name,(header,data) in before.items() if header[2]&4)
    if a.component_plugin:
        # Separate source units retain the actual call: LLVM specialization
        # could otherwise move its store into a new body before the ABI check.
        # The inactive case is source-valid but outside this compiled ABI.
        for variant, body, value in (
                ('always', '*p=n;', 'n'),
                ('atomic', '__atomic_fetch_add(p,n,__ATOMIC_RELAXED);', 'n'),
                ('inactive', 'if(n)*p=n;', '0'),
                ('forward-inactive', 'writer_inner(p,n);', '0')):
            control=a.out / variant
            control.mkdir(exist_ok=True)
            for name, source in dict(
                    writer=('__attribute__((noinline)) void writer_inner(unsigned long *p,unsigned long n){if(n)*p=n;}\n'
                            if variant=='forward-inactive' else '')+
                           '__attribute__((noinline)) void writer(unsigned long *p,unsigned long n){'+body+'}\n',
                    caller='extern void writer(unsigned long *,unsigned long); void caller(unsigned long n){writer((void*)0,'+value+');}\n').items():
                (control / (name + '.c')).write_text(source)
                run(variant+'-'+name, ['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks',
                    '-target', 'bpf', '-emit-llvm', '-c', control / (name + '.c'),
                    '-o', control / (name + '.bc')])
            run(variant+'-link', ['llvm-link-18', control / 'writer.bc', control / 'caller.bc',
                '-o', control / 'null.bc'])
            run(variant+'-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                control / 'null.bc', '-o', control / 'null.o'])
            null_env = {**os.environ, 'EBPFOS_TYPE_BTF': str((control / 'null.o').resolve())}
            run(variant+'-types', [*lower, control / 'null.bc', '-o', control / 'null-typed.bc'], null_env)
            run(variant+'-call-refused', ['opt-18',
                '-load-pass-plugin=' + str(a.component_plugin.resolve()),
                '-passes=ebpfos-component-subprograms,verify', '-disable-output',
                control / 'null-typed.bc'], rejection='caller must statically prove a non-null object')
    summary = dict(readonly_primitive_inputs=6, executable_bytes_unchanged=True,
        addresses_and_null_calls_preserved=True, source_tagged_inputs_keep_their_contracts=True,
        writable_scalar_outputs=len(outputs), conditional_stores_preserved=True,
        closed_writer_calls_preserved=True, mismatched_and_offset_callees_excluded=True,
        module_order_independent=True,
        atomic_operations_and_ordering_preserved=True,
        null_sensitive_outputs_excluded=True, no_IR_nonnull_inference=True,
        source_pointees_and_widths_retained=True, idempotent=True, stock_admission_claim=False)
    summary['active_and_inactive_null_calls_refused'] = bool(a.component_plugin)
    summary['required_ABI_survives_one_body_extraction'] = bool(a.unit_extractor)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
