from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Loaded addresses remain untrusted across explicit read-only BPF calls."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
from tools.componentizer.tests.test_abi_frame_types import btf_types

SOURCE = r'''
typedef unsigned long word;
struct node { const struct node *next; word value; unsigned char byte; unsigned short half; unsigned int integer; };
struct __attribute__((packed)) packed { char pad; const word *next; };
struct __attribute__((btf_decl_tag("owner"))) annotated { const word *next; };
word chain(const struct node *p) { return p->next->value; }
word guarded(const struct node *p) { return p && p->next ? p->next->value : 9; }
word volatile_chain(const struct node *p) { return *(const volatile word *)&p->next->value; }
word volatile_pointer_chain(const struct node *p) {
    const struct node *next=*(const struct node * const volatile *)&p->next;
    return next->value;
}
word barrier_chain(const struct node *p) {
    __asm__ volatile("" : : : "memory");
    const struct node *next=*(const struct node * const volatile *)&p->next;
    word result=next->value;
    __asm__ volatile("" : : : "memory");
    return result;
}
word widths(const struct node *p) { const struct node *q=p->next; return q->byte + q->half + q->integer; }
word unaligned(const struct packed *p) { return *p->next; }
word void_chain(const void *p) { return ((const struct node *)p)->next->value; }
word volatile_void_chain(const void *p) {
    const struct node *q=*(const struct node * const volatile *)p;
    return *(const volatile word *)&q->value;
}
word indirect_chain(const struct node *const *p) { return (*p)->value; }
word array_chain(const struct node *const (*p)[2], word n) { return (*p)[n & 1]->value; }
word array_read(const word (*p)[2], word n) { return (*p)[n & 1]; }
word indirect_tagged(const struct node __attribute__((btf_type_tag("user"))) *const *p) { return (*p)->value; }
word indirect_write(struct node **p, word n) { (*p)->value=n; return n; }
const struct node *indirect_escape(const struct node *const *p) { return *p; }
const struct node *address_result(const struct node *p) { return p->next; }
word encoded(const struct node *p) { return (word)p->next; }
word boxed_mask(const struct node *p) { return ((word)p->next >> 5) & 0x1ffff; }
int boxed_trunc(const struct node *p) { return (int)(long)p->next; }
word volatile_box(const struct node *p) { return (word)*(const struct node * const volatile *)&p->next; }
word boxed_count(const struct node *p) { return __builtin_popcountl((word)p->next); }
word numeric_choice(const struct node *p) { return ((word)p->next & 1) ? p->value : 37; }
word reinterpreted(const struct node *p) { return ((const struct node *)((word)p->next & ~7UL))->value; }
struct encoded_word { word bits; };
word integer_masked(const struct encoded_word *p) {
    word bits=p->bits;
    if((bits&7)!=3 || bits==3)return bits&7;
    return *(const word *)(bits&~7UL);
}
word integer_subtract(const struct encoded_word *p) {
    word bits=p->bits;
    if(!(bits&1) || bits==1)return bits&1;
    return *(const word *)(bits-1);
}
word integer_choice(const struct encoded_word *p) {
    word bits=p->bits;
    word address=(bits&1) ? bits-1 : bits;
    return *(const word *)address;
}
word volatile_integer(const struct encoded_word *p) {
    word bits=*(const volatile word *)&p->bits;
    return *(const volatile word *)(bits&~7UL);
}
word integer_offset(const struct encoded_word *p, word bytes) {
    return *(const word *)(p->bits+bytes);
}
word integer_narrow(const struct encoded_word *p) {
    return *(const word *)(word)(unsigned int)p->bits;
}
word high_mask(const struct encoded_word *p) {
    return *(const word *)(p->bits&0x0000ffffffffffffUL);
}
word boolean_address(const struct node *p, _Bool mode) {
    _Bool bit=(word)p->next & 1;
    _Bool choice=bit ? bit : mode;
    return *(const word *)(word)choice;
}
word boxed_selection(const struct node *p, const void *other) {
    const void *choice=((word)p->next&1) ? (const void *)0 : other;
    return choice!=0;
}
void integer_write(const struct encoded_word *p, word n) {
    *(word *)(p->bits&~7UL)=n;
}
word saved_bits;
word integer_escape(const struct encoded_word *p) {
    word bits=p->bits;
    word result=*(const word *)(bits&~7UL);
    saved_bits=bits;
    return result;
}
word store_bits(const struct node *p) { return saved_bits=(word)p->next; }
extern word unknown_bits(word);
word unknown_bits_call(const struct node *p) { return unknown_bits((word)p->next); }
word assembly_bits(const struct node *p) { word v=(word)p->next; __asm__("" : "+r"(v)); return v; }
word offset_read(const struct node *p, word bytes) { return *(const word *)((word)p->next + bytes); }
word subtract_read(const struct node *p, word bytes) { return *(const word *)((word)p->next - bytes); }
word volatile_offset(const struct node *p, word bytes) { return *(const volatile word *)((word)p->next + bytes); }
word offset_merge(const struct node *p, word bytes, int choose) {
    word address=(word)p->next; address=choose ? address+bytes : address-bytes;
    return *(const word *)address;
}
volatile word address_stride;
word offset_loop(const struct node *p, word count) {
    word address=(word)p->next; count &= 7;
    while(count--)address+=address_stride;
    return *(const word *)address;
}
word narrowed_address(const struct node *p, word bytes) {
    return *(const word *)((word)(unsigned int)(word)p->next + bytes);
}
word narrowed_intermediate(const struct node *p, unsigned int delta) {
    unsigned int narrow=(unsigned int)(word)p->next + delta;
    return *(const word *)(word)narrow;
}
void offset_write(const struct node *p, word bytes, word value) {
    *(word *)((word)p->next+bytes)=value;
}
word atomic_read(const struct node *p) { return __atomic_load_n(&p->next->value, __ATOMIC_RELAXED); }
void write_chain(const struct node *p, word v) { ((struct node *)p->next)->value=v; }
const struct node *saved;
word escape(const struct node *p) { saved=p->next; return p->next->value; }
word tagged(const struct node __attribute__((btf_type_tag("user"))) *p) { return p->next->value; }
word declared(const struct node *p __attribute__((btf_decl_tag("arg:ctx")))) { return p->next->value; }
word record_tag(const struct annotated *p) { return *p->next; }
extern word unknown(const struct node *) __attribute__((pure));
word unknown_call(const struct node *p) { return unknown(p->next); }
const struct node *global_root;
const struct node *volatile ordered_root;
const word *word_root;
word global_chain(void) { return global_root->next->value; }
word global_volatile_chain(void) {
    const struct node *p=ordered_root;
    __asm__ volatile("" : : : "memory");
    return *(const volatile word *)&p->next->value;
}
word global_word(word n) { return word_root[n & 15]; }
void global_write(word n) { ((struct node *)global_root->next)->value=n; }
void global_escape(void) { saved=global_root->next; }
word global_unknown(void) { return unknown(global_root->next); }
const struct node *atomic_root;
word global_atomic(void) {
    const struct node *p=__atomic_load_n(&atomic_root, __ATOMIC_RELAXED);
    return p->next->value;
}
const struct node __attribute__((btf_type_tag("user"))) *tagged_root;
word global_tagged(void) { return tagged_root->next->value; }
const struct annotated *annotated_root;
word global_annotated(void) { return *annotated_root->next; }
word integer_root;
volatile word ordered_integer_root;
long signed_integer_root;
word global_integer_chain(void) { return ((const struct node *)integer_root)->next->value; }
word global_integer_mask(void) { return *(const word *)(integer_root&~7UL); }
word global_integer_offset(word n) { return *(const unsigned char *)(integer_root+(n&7)); }
word global_signed_integer(void) { return *(const unsigned short *)(word)signed_integer_root; }
word global_ordered_integer(void) {
    word address=ordered_integer_root;
    __asm__ volatile("" : : : "memory");
    return *(const volatile unsigned int *)address;
}
void global_integer_write(word n) { *(word *)integer_root=n; }
word global_integer_escape(void) { saved_bits=integer_root;return *(const word *)integer_root; }
word global_integer_unknown(void) {
    word address=integer_root;word value=*(const word *)address;
    return unknown_bits(address)^value;
}
word global_integer_atomic(void) { return __atomic_load_n((const word *)integer_root,__ATOMIC_RELAXED); }
unsigned narrow_integer_root;
word global_narrow_integer(void) { return *(const word *)(word)narrow_integer_root; }
word global_narrow_intermediate(unsigned n) {
    unsigned address=(unsigned)integer_root+n;return *(const word *)(word)address;
}
typedef word annotated_word __attribute__((btf_decl_tag("owner")));
annotated_word annotated_integer_root;
word global_annotated_integer(void) { return *(const word *)annotated_integer_root; }
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, text=True, capture_output=True, env=env)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(argv=argv, returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    (a.out / 'source.c').write_text(SOURCE)
    (a.out / 'image.c').write_text('unsigned long unrelated(unsigned long v) { return v; }\n')
    run('image', ['clang-18', '-target', 'bpf', '-O2', '-g', '-c', a.out / 'image.c', '-o', a.out / 'image.o'])
    compile_source = ['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks', '-emit-llvm', '-c']
    run('source', [*compile_source, '-target', 'bpf', a.out / 'source.c', '-o', a.out / 'source.bc'])
    lower = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-btf-read-chains,verify']
    first = json.loads(run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'chains.bc']))
    repeat = json.loads(run('repeat', [*lower, a.out / 'chains.bc', '-o', a.out / 'repeat.bc']))
    # The per-function load/call checks below cover the emitted chains.
    assert repeat['read_chain_loads'] == 0, repeat
    assert assert_same_ir(a.out / 'chains.bc', a.out / 'repeat.bc') is None
    ir = run('chains-ir', ['llvm-dis-18', a.out / 'chains.bc', '-o', '-'])
    bodies = {m[0]: m[1] for m in re.findall(r'^define[^\n]*@([^ (]+)[^\n]*\{\n(.*?)^}', ir, re.M | re.S)}
    lowered = ('chain', 'guarded', 'volatile_chain', 'volatile_pointer_chain',
               'barrier_chain', 'widths', 'unaligned', 'void_chain',
               'volatile_void_chain', 'indirect_chain', 'array_chain', 'array_read',
               'encoded', 'boxed_mask', 'boxed_trunc', 'volatile_box',
               'boxed_count', 'numeric_choice', 'offset_read', 'subtract_read',
               'volatile_offset', 'offset_merge', 'offset_loop', 'reinterpreted',
               'integer_masked', 'integer_subtract', 'integer_choice', 'volatile_integer', 'integer_offset',
               'boxed_selection', 'address_result', 'indirect_escape', 'high_mask',
               'integer_narrow', 'narrowed_address')
    # Clang turns the simple unsigned casts above into full-width masks.
    # The addition in narrowed_intermediate retains a real 32-bit address step.
    for name in lowered:
        assert '@__ebpfos_read_' in bodies[name], name
        if name=='offset_loop':
            assert len(re.findall(r'\bload\b', bodies[name]))==1, name
        else:
            assert not re.search(r'\bload\b', bodies[name]), name
    for name in ('store_bits', 'unknown_bits_call',
                 'assembly_bits', 'offset_write', 'narrowed_intermediate',
                 'integer_write',
                 'atomic_read', 'write_chain', 'escape',
                 'tagged', 'declared', 'record_tag', 'unknown_call',
                 'global_write', 'global_escape', 'global_unknown',
                 'global_tagged', 'global_annotated', 'indirect_tagged',
                 'indirect_write', 'global_integer_write',
                 'global_integer_atomic', 'global_narrow_integer',
                 'global_narrow_intermediate', 'global_annotated_integer'):
        assert '@__ebpfos_read_' not in bodies[name], name
    assert '@__ebpfos_read_' in bodies['global_atomic']
    assert 'load atomic' in bodies['global_atomic']
    # Loaded integer bits may have independent numeric consumers. Only their
    # closed decoded read is outlined; the original cell read, escape store
    # and unknown call remain observable and supply no pointer authority.
    for name in ('integer_escape', 'global_integer_escape', 'global_integer_unknown'):
        assert bodies[name].count('call i64 @__ebpfos_read_') == 1, name
        assert len(re.findall(r'\bload i64\b', bodies[name])) == 1, name
        if name == 'global_integer_unknown':
            assert '@unknown_bits(' in bodies[name], name
        else:
            assert 'store i64' in bodies[name] and '@saved_bits' in bodies[name], name
    # The pointer field supplies only a numeric Boolean observation. Its
    # separately reconstructed Boolean address keeps the original raw read.
    assert bodies['boolean_address'].count('call i64 @__ebpfos_read_') == 1
    assert len(re.findall(r'\bload\b', bodies['boolean_address'])) == 1
    globals_lowered = ('global_chain', 'global_volatile_chain', 'global_word',
                      'global_integer_chain', 'global_integer_mask', 'global_integer_offset',
                      'global_signed_integer', 'global_ordered_integer')
    for name in globals_lowered:
        assert '@__ebpfos_read_' in bodies[name], name
        assert len(re.findall(r'\bload\b', bodies[name])) == 1, name  # The global cell stays.
    assert 'load volatile ptr, ptr @ordered_root' in bodies['global_volatile_chain']
    assert bodies['global_volatile_chain'].count('asm sideeffect') == 1
    assert 'load volatile i64, ptr @ordered_integer_root' in bodies['global_ordered_integer']
    assert bodies['global_ordered_integer'].count('asm sideeffect') == 1
    assert 'load volatile i64, ptr' in bodies['__ebpfos_read_64_a8_volatile']
    assert re.search(r'load i64, ptr .*align 1', bodies['__ebpfos_read_64_a1'])
    for bits in (8, 16, 32):
        assert any(re.search(r'load i' + str(bits) + r', ptr', body) for name, body in bodies.items()
                   if name.startswith('__ebpfos_read_'))
    assert all('inttoptr i64' in bodies[name] for name in lowered if name != 'array_read')
    assert 'phi i64' in bodies['offset_loop']
    assert 'load volatile i64, ptr @address_stride' in bodies['offset_loop']
    assert bodies['barrier_chain'].count('asm sideeffect') == 2

    # Some optimized whole-image loads have no source location. Introducing a
    # call there still requires a valid location in the enclosing debug scope.
    source_ir = run('source-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    for name in ('volatile_pointer_chain', 'barrier_chain'):
        definition = re.search(r'^define[^\n]*@' + name + r'\([^\n]+', source_ir, re.M)[0]
        assert 'readonly' not in definition, definition
    (a.out / 'no-load-locations.ll').write_text('\n'.join(
        re.sub(r', !dbg !\d+', '', line) if re.search(r'\bload\b', line) else line
        for line in source_ir.splitlines()) + '\n')
    missing = json.loads(run('missing-locations', [*lower, a.out / 'no-load-locations.ll',
        '-o', a.out / 'located.bc']))
    assert missing['read_chain_loads'] == first['read_chain_loads']
    # A global pointer without a source declaration is not a typed read root.
    (a.out / 'no-global-descriptions.ll').write_text('\n'.join(
        re.sub(r', !dbg !\d+', '', line) if line.startswith('@') else line
        for line in source_ir.splitlines()) + '\n')
    untyped = json.loads(run('missing-global-descriptions', [*lower,
        a.out / 'no-global-descriptions.ll', '-o', a.out / 'untyped.bc']))
    # Per-function primitive and pointer-chain checks follow below.
    untyped_ir = run('untyped-ir', ['llvm-dis-18', a.out / 'untyped.bc', '-o', '-'])
    untyped_bodies = {m[0]: m[1] for m in re.findall(
        r'^define[^\n]*@([^ (]+)[^\n]*\{\n(.*?)^}', untyped_ir, re.M | re.S)}
    for name in ('global_integer_escape', 'global_integer_unknown'):
        assert '@__ebpfos_read_' not in untyped_bodies[name], name

    env = {**os.environ, 'EBPFOS_TYPE_BTF': str((a.out / 'image.o').resolve())}
    run('contracts', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-btf-call-types,verify', a.out / 'chains.bc', '-o', a.out / 'typed.bc'], env)
    typed = run('typed-ir', ['llvm-dis-18', a.out / 'typed.bc', '-o', '-'])
    # void roots already have their physical source signature. Erased record,
    # indirect and array pointees retain their original linking descriptions.
    for name in (*[n for n in lowered if 'void' not in n], 'array_read'):
        assert re.search(r'^define[^\n]*@' + name + r'\([^\n]*!ebpfos.source.value-abi', typed, re.M), name
    # Atomic-read exclusion is an IR check; that unchanged negative control
    # uses an opcode the BPF backend does not implement.
    run('emitted-controls', ['opt-18', '-passes=internalize,globaldce',
        '-internalize-public-api-list=' + ','.join((*lowered, *globals_lowered, 'array_read',
            *[name for name in bodies if name.startswith('__ebpfos_read_')])),
        a.out / 'typed.bc', '-o', a.out / 'emitted.bc'])
    run('object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'emitted.bc', '-o', a.out / 'program.o'])
    types = btf_types(a.out / 'program.o')
    functions = {t['name']: (i, t, types[t['target']]) for i, t in types.items() if t['kind'] == 12}
    tags = {(t['target'], t['name'], struct.unpack('<i', t['payload'])[0])
            for t in types.values() if t['kind'] == 17}
    for name in (*lowered, 'array_read', *[name for name in bodies if name.startswith('__ebpfos_read_')]):
        index, function, proto = functions[name]
        assert function['count'] == 1, (name, function)
        assert (index, 'arg:untrusted', 0) in tags, name
        _, param = struct.unpack('<II', proto['payload'][:8])
        assert types[param]['kind'] == 2, name
        pointee = types[param]['target']
        while pointee and types[pointee]['kind'] in (8, 9, 10, 11):
            pointee = types[pointee]['target']
        assert pointee == 0, name
        if name.startswith('__ebpfos_read_'):
            assert types[proto['target']]['kind'] == 1 and types[proto['target']]['target'] == 8
    assert not any(t['name'] in ('arg:trusted', 'arg:nonnull') for t in types.values() if t['kind'] == 17)

    # Generated reads from different units must merge through the ordinary
    # LLVM linker and keep their independent argument contracts.
    (a.out / 'other.c').write_text(SOURCE.split('word chain(')[0] +
        'word other_chain(const struct node *p) { return p->next->value; }\n')
    run('other-source', [*compile_source, '-target', 'bpf', a.out / 'other.c', '-o', a.out / 'other.bc'])
    run('other-lower', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-btf-types,verify', a.out / 'other.bc', '-o', a.out / 'other-typed.bc'], env)
    run('link', ['llvm-link-18', a.out / 'emitted.bc', a.out / 'other-typed.bc', '-o', a.out / 'linked.bc'])
    linked = run('linked-ir', ['llvm-dis-18', a.out / 'linked.bc', '-o', '-'])
    assert len(re.findall(r'^define[^\n]*@__ebpfos_read_64_a8\(', linked, re.M)) == 1
    run('linked-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'linked.bc', '-o', a.out / 'linked.o'])
    linked_types = btf_types(a.out / 'linked.o')
    helper_ids = [i for i, t in linked_types.items() if t['kind'] == 12 and t['name'] == '__ebpfos_read_64_a8']
    assert len(helper_ids) == 1
    assert any(t['kind'] == 17 and t['name'] == 'arg:untrusted' and t['target'] == helper_ids[0]
               for t in linked_types.values())

    # The rule is BPF-specific: native Linux retains its source loads.
    run('native-source', [*compile_source, a.out / 'source.c', '-o', a.out / 'native.bc'])
    native = json.loads(run('native-lower', [*lower, a.out / 'native.bc', '-o', a.out / 'native-after.bc']))
    assert native['read_chain_loads'] == 0
    run('native-unchanged', ['llvm-diff-18', a.out / 'native.bc', a.out / 'native-after.bc'])
    # Pointer bits may compute an ordinary integer index into the same closed
    # read graph. Follow the indexed address too; neither an unrelated tagged
    # base nor a write can obtain permission from the numeric observation.
    (a.out/'indices.c').write_text(r'''
typedef unsigned long word;
struct item { const struct item *next; volatile word value; };
word self_index(const struct item *p) { return p[((word)p>>4)&3].value; }
word reverse_index(const struct item *p) { return p[-(long)(((word)p>>4)&3)].value; }
word narrow_index(const struct item *p,unsigned n) {
    unsigned i=(unsigned)(word)p+n;return p[(i>>4)&3].value;
}
word loaded_index(const struct item *p) {
    const struct item *q=p->next;return q[((word)q>>4)&3].value;
}
__attribute__((noinline)) word index_leaf(const struct item *p) { return self_index(p); }
word forward_index(const struct item *p) { return index_leaf(p)^p->value; }
void index_write(const struct item *p,word n) { ((struct item *)p)[((word)p>>4)&3].value=n; }
word index_atomic(const struct item *p) {
    return __atomic_load_n(&p[((word)p>>4)&3].value,__ATOMIC_RELAXED);
}
word unrelated_index(const struct item *p,const struct item __attribute__((btf_type_tag("owner"))) *q) {
    return q[((word)p>>4)&3].value;
}
extern word unknown_index(const struct item *);
word index_unknown(const struct item *p) { return unknown_index(&p[((word)p>>4)&3]); }
const struct item *saved_index;
word index_escape(const struct item *p) { saved_index=&p[((word)p>>4)&3];return p->value; }
''')
    run('indices-source',[*compile_source,'-target','bpf',a.out/'indices.c','-o',a.out/'indices.bc'])
    run('indices-lower',[*lower,a.out/'indices.bc','-o',a.out/'indices-checked.bc'])
    index_ir=run('indices-ir',['llvm-dis-18',a.out/'indices-checked.bc','-o','-'])
    index_bodies=dict(re.findall(r'^define[^\n]*@([^ (]+)[^\n]*\{\n(.*?)^}',index_ir,re.M|re.S))
    for name in ('self_index','reverse_index','narrow_index','loaded_index','index_leaf','forward_index'):
        assert '@__ebpfos_read_' in index_bodies[name] and not re.search(r'\bload\b',index_bodies[name]),name
    for name in ('index_write','index_atomic','unrelated_index','index_unknown','index_escape'):
        assert '@__ebpfos_read_' not in index_bodies[name],name
    assert 'lshr i32' in index_bodies['narrow_index'] and 'trunc i64' in index_bodies['narrow_index']
    run('indices-repeat',[*lower,a.out/'indices-checked.bc','-o',a.out/'indices-repeat.bc'])
    assert assert_same_ir(a.out/'indices-checked.bc', a.out/'indices-repeat.bc') is None
    # Actual integer source arguments retain their scalar ABI, including
    # signed/unsigned widening and real narrow integer arithmetic. This must
    # never rescue a narrowed pointer, an annotated word or an unknown escape.
    (a.out/'integer-inputs.c').write_text(r'''
typedef unsigned long word;
typedef word owned_word __attribute__((btf_decl_tag("owner")));
word integer_input(word address) { return *(const word *)address; }
word integer_offset_input(word address,unsigned offset) { return *(const unsigned short *)(address+offset); }
word integer_register(unsigned reg) {
    __asm__ volatile("" : : : "memory");
    word result=*(const volatile unsigned *)(0xffffffffff5fd000UL+(word)reg);
    __asm__ volatile("" : : : "memory");return result;
}
word signed_integer_input(long address,int offset) { return *(const unsigned char *)(address+(long)offset); }
word narrow_integer_input(unsigned address,unsigned offset) { return *(const unsigned *)(word)(address+offset); }
void integer_input_write(word address,word value) { *(word *)address=value; }
word integer_input_atomic(word address) { return __atomic_load_n((const word *)address,__ATOMIC_RELAXED); }
extern word unknown_integer(word);
word integer_input_unknown(word address) { word v=*(const word *)address;return v^unknown_integer(address); }
word saved_integer_input;
word integer_input_escape(word address) { saved_integer_input=address;return *(const word *)address; }
word annotated_integer_input(owned_word address) { return *(const word *)address; }
word declared_integer_input(word address __attribute__((btf_decl_tag("owner")))) { return *(const word *)address; }
word pointer_narrow_input(const void *p,unsigned offset) {
    unsigned address=(unsigned)(word)p+offset;return *(const word *)(word)address;
}
word loaded_narrow_input(const word *p,unsigned offset) {
    unsigned address=(unsigned)*p+offset;return *(const word *)(word)address;
}
word annotated_mixed_input(owned_word address,word offset) { return *(const word *)(address+offset); }
word escaping_mixed_input(word address,unsigned offset) {
    word v=*(const word *)(address+offset);return v^unknown_integer(address);
}
''')
    run('integer-inputs-source',[*compile_source,'-target','bpf',a.out/'integer-inputs.c','-o',a.out/'integer-inputs.bc'])
    run('integer-inputs-lower',[*lower,a.out/'integer-inputs.bc','-o',a.out/'integer-inputs-checked.bc'])
    integer_ir=run('integer-inputs-ir',['llvm-dis-18',a.out/'integer-inputs-checked.bc','-o','-'])
    integer_bodies=dict(re.findall(r'^define[^\n]*@([^ (]+)[^\n]*\{\n(.*?)^}',integer_ir,re.M|re.S))
    integer_names=('integer_input','integer_offset_input','integer_register','signed_integer_input','narrow_integer_input')
    for name in integer_names:
        assert '@__ebpfos_read_' in integer_bodies[name] and not re.search(r'\bload\b',integer_bodies[name]),name
    for name in ('integer_input_write','integer_input_atomic','integer_input_unknown','integer_input_escape',
                 'annotated_integer_input','declared_integer_input','pointer_narrow_input','loaded_narrow_input',
                 'annotated_mixed_input','escaping_mixed_input'):
        assert '@__ebpfos_read_' not in integer_bodies[name],name
    assert 'add i32' in integer_bodies['narrow_integer_input']
    assert 'sext i32' in integer_bodies['signed_integer_input']
    assert integer_bodies['integer_register'].count('asm sideeffect')==2
    run('integer-inputs-repeat',[*lower,a.out/'integer-inputs-checked.bc','-o',a.out/'integer-inputs-repeat.bc'])
    assert assert_same_ir(a.out/'integer-inputs-checked.bc', a.out/'integer-inputs-repeat.bc') is None
    original_integer_ir=run('integer-inputs-original-ir',['llvm-dis-18',a.out/'integer-inputs.bc','-o','-'])
    # The argument-word lowering has synthetic integer debug types. Its
    # physical words retain their own logical pointer/read obligations.
    marked=re.sub(r'(@integer_input\(i64)([^,\n)]*)',r'\1 "ebpfos.address.word"\2',original_integer_ir)
    assert marked!=original_integer_ir
    (a.out/'integer-inputs-word-abi.ll').write_text(marked)
    run('integer-inputs-word-abi-lower',[*lower,a.out/'integer-inputs-word-abi.ll','-o',a.out/'integer-inputs-word-abi.bc'])
    marked_ir=run('integer-inputs-word-abi-ir',['llvm-dis-18',a.out/'integer-inputs-word-abi.bc','-o','-'])
    marked_body=re.search(r'^define[^\n]*@integer_input\([^\n]*\{\n(.*?)^}',marked_ir,re.M|re.S)[1]
    assert '@__ebpfos_read_' not in marked_body
    run('integer-inputs-emit',['opt-18','-passes=internalize,globaldce',
        '-internalize-public-api-list='+','.join(integer_names),a.out/'integer-inputs-checked.bc','-o',a.out/'integer-inputs-emitted.bc'])
    run('integer-inputs-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'integer-inputs-emitted.bc','-o',a.out/'integer-inputs.o'])
    integer_types=btf_types(a.out/'integer-inputs.o')
    for t in integer_types.values():
        if t['kind']==12 and t['name'] in integer_names:
            proto=integer_types[t['target']];_,param=struct.unpack('<II',proto['payload'][:8])
            while integer_types[param]['kind'] in (8,9,10,11):param=integer_types[param]['target']
            assert integer_types[param]['kind']==1,t
    summary = dict(loads_outlined=first['read_chain_loads'], widths=[8, 16, 32, 64],
        source_integer_address_inputs=True, scalar_integer_input_abi_unchanged=True,
        integer_origins_exclude_pointer_conversions_loaded_words_and_annotations=True,
        volatile_and_alignment_preserved=True, barriers_preserved=True,
        no_readonly_attribute_required=True, global_untrusted_void_contracts=True,
        source_global_cell_loads_retained=True, global_descendant_reads_outlined=True,
        global_integer_address_words=True, signed_words_and_volatile_observations_preserved=True,
        global_integer_writes_atomics_narrow_and_annotated_words_excluded=True,
        decoded_integer_reads_preserve_numeric_stores_and_unknown_calls=True,
        decoded_global_integer_reads_require_source_descriptions=True,
        void_indirect_and_array_source_inputs=True, inner_type_tags_retained=True,
        numeric_pointer_field_conversions=True, integer_casts_masks_and_intrinsics=True,
        full_width_read_only_address_offsets_and_joins=True,
        low_tag_masks_and_integer_storage_decoders=True,
        boolean_discriminators_preserve_address_choices=True,
        source_full_width_masks_retained=True,
        actual_nonword_intermediates_excluded=True,
        numeric_indices_follow_same_read_graph=True, narrow_integer_indices_preserved=True,
        indexed_writes_atomic_reads_unknowns_escapes_and_unrelated_tagged_bases_excluded=True,
        stores_and_unknown_calls_excluded=True,
        writes_atomic_reads_escapes_and_annotations_excluded=True,
        source_signatures_retained=True, odr_reads_merged=True, idempotent=True, native_unchanged=True,
        stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
