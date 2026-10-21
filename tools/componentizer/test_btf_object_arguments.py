#!/usr/bin/env python3
"""BTF object calls preserve pointers and require verified caller contracts."""
import argparse
import json
import os
import re
import struct
from pathlib import Path
import subprocess
from test_abi_frame_types import btf_types

SOURCE = r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
struct leaf { word value; };
struct branch { struct leaf *child; };
word leaf_read(const struct leaf *p) { return p->value; }
void scalar_record_write(struct leaf *p,word value) { p->value=value; }
__attribute__((btf_decl_tag("context_acquire:lock")))
void context_acquire_write(struct node *p,word value) { p->value=value; }
__attribute__((btf_decl_tag("context_release:lock")))
void context_release_write(struct node *p,word value) { p->value=value; }
__attribute__((btf_decl_tag("context_try_acquire:1:lock")))
void context_try_write(struct node *p,word value) { p->value=value; }
__attribute__((btf_decl_tag("context_release:lock"),btf_decl_tag("unknown_contract")))
void context_unknown_write(struct node *p,word value) { p->value=value; }
__attribute__((btf_decl_tag("context_release:lock")))
void context_parameter_write(struct node *p __attribute__((btf_decl_tag("arg:untrusted"))),word value) { p->value=value; }
word unused(const struct node *p, word n) { return n + 7; }
word nested(const struct branch *p) { return p->child->value; }
word read_output(const struct branch *p,word *output) {
 if(!p || !p->child) { *output=7; return 3; }
 *output=p->child->value;
 return *output;
}
__attribute__((noinline)) word chain(const struct node *p) { return p->next->value; }
word checked(const struct node *p) { return p && p->next ? p->next->value : 9; }
void write(struct node *p,word v) { if(p)p->value=v; }
#define REQUIRED __attribute__((btf_decl_tag("arg:nonnull")))
void required_object(struct node *p REQUIRED,struct node *q __attribute__((btf_decl_tag("arg:trusted")))) { p->next=q; }
void required_optional_access(struct node *p REQUIRED,word v) { if(v)p->value=v; }
void required_publication(struct node *p REQUIRED,struct node *target) { target->next=p; }
__attribute__((nonnull(1))) void required(struct node *p,word v) { p->value=v; }
word caller(const struct node *p) { return chain(p); }
const struct node *follow(const struct node *p) { return p->next; }
extern struct node *produce(void);
word produced(const struct node *p) { struct node *q=produce(); return p->value+(q!=0); }
word produced_dynamic(const struct node *p,word n) { struct node *q=produce(); return p[n].value+(q!=0); }
word produced_bits(const struct node *p) { struct node *q=produce(); return (word)p+(q!=0); }
word stack_reload(const struct node *p) { const struct node *volatile saved=p; return saved->next->value; }
word explicit(struct node *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p->value; }
word user(struct node __attribute__((btf_type_tag("user"))) *p) { return p->value; }
union overlay { struct node *p; word bits; };
word union_read(union overlay *p) { return p->bits; }
struct node___other { word value; };
word flavour(struct node___other *p) { return p->value; }
'''

def main():
    p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--packet-plugin',type=Path)
    p.add_argument('--units',type=Path)
    p.add_argument('--null-plugin',type=Path)
    p.add_argument('--trap-btf',type=Path)
    p.add_argument('--bindings-plugin',type=Path)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    commands=[]
    def run(label,argv,env=None):
        r=subprocess.run(list(map(str,argv)),text=True,capture_output=True,env=env)
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        commands.append(dict(label=label,argv=list(map(str,argv)),rc=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2))
        r.check_returncode();return r.stdout
    def tags(path):
        kinds=btf_types(path);names={i:t['name'] for i,t in kinds.items() if t['kind']==12}
        return {(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0]) for t in kinds.values() if t['kind']==17}
    def lower(label,source,native,pack=False):
        (a.out/(label+'.c')).write_text(source)
        run(label+'-cc',['clang-18','-O2','-g','-target','bpf','-emit-llvm','-c',a.out/(label+'.c'),'-o',a.out/(label+'.bc')])
        before=run(label+'-before',['llvm-dis-18',a.out/(label+'.bc'),'-o','-'])
        env={**os.environ,'EBPFOS_TYPE_BTF':str(native.resolve())}
        cmd=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-object-types,verify']
        result=json.loads(run(label+'-lower',[*cmd,a.out/(label+'.bc'),'-o',a.out/(label+'.typed.bc')],env))
        physical=a.out/(label+'.typed.bc')
        if pack:
            run(label+'-pack',['opt-18','-load-pass-plugin='+str(a.packet_plugin.resolve()),
                '-passes=ebpfos-scalar-arg-packets,verify',physical,'-o',a.out/(label+'.packed.bc')])
            physical=a.out/(label+'.packed.bc')
        run(label+'-llc',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',physical,'-o',a.out/(label+'.o')])
        after=run(label+'-after',['llvm-dis-18',a.out/(label+'.typed.bc'),'-o','-'])
        return result,tags(a.out/(label+'.o')),before,after
    # BTF intentionally contains no same-name flavour in the positive arm.
    positive=SOURCE[:SOURCE.index('struct node___other')]
    (a.out/'native.c').write_text(positive)
    run('native',['clang-18','-O2','-g','-target','bpf','-c',a.out/'native.c','-o',a.out/'native.o'])
    result,found,before,after=lower('positive',positive,a.out/'native.o')
    for name,annotation in [('context_acquire_write','context_acquire:lock'),
                            ('context_release_write','context_release:lock'),
                            ('context_try_write','context_try_acquire:1:lock')]:
        assert (name,'arg:nonnull',0) in found,name
        assert (name,'arg:trusted',0) not in found,name
        assert (name,annotation,-1) in found,name
    assert ('context_unknown_write','arg:nonnull',0) in found
    assert ('context_parameter_write','arg:nonnull',0) not in found
    assert ('context_unknown_write','unknown_contract',-1) in found
    assert ('context_parameter_write','arg:untrusted',0) in found
    def parameter_record(path,name,index=0):
        kinds=btf_types(path)
        function=next(t for t in kinds.values() if t['kind']==12 and t['name']==name)
        proto=kinds[function['target']]
        ident=struct.unpack_from('<II',proto['payload'],index*8)[1]
        assert kinds[ident]['kind']==2,(name,kinds[ident])
        return kinds[kinds[ident]['target']]
    # A writer's existing checked role keeps the original record, even when
    # its body cannot satisfy that role. Never erase it into writable bytes.
    record=parameter_record(a.out/'positive.o','context_parameter_write')
    assert record['kind']==4 and record['name']=='node',record
    for n in ('chain','checked','caller','nested','leaf_read','read_output','follow','produced'):
        assert (n,'arg:untrusted',0) in found,n
        assert 'ebpfos.typed.object' in next(line for line in after.splitlines() if line.startswith('define ') and '@'+n+'(' in line),n
    assert ('explicit','arg:untrusted',0) in found
    for n in ('required',):
        assert (n,'arg:trusted',0) not in found,n
        definition=next(line for line in after.splitlines() if line.startswith('define ') and '@'+n+'(' in line)
        assert 'ebpfos.typed.object' not in definition,n
    assert ('write','arg:trusted',0) in found
    assert ('write','arg:nullable',0) in found
    assert ('required','arg:nonnull',0) in found
    for n in ('required_object','required_optional_access','required_publication'):
        assert (n,'arg:trusted',0) in found,n
        assert (n,'arg:nonnull',0) not in found,n
        assert (n,'arg:nullable',0) not in found,n
        assert parameter_record(a.out/'positive.o',n)['name']=='node',n
    for n in ('unused','user','union_read','explicit','stack_reload','scalar_record_write','produced_dynamic','produced_bits'):
        definition=next(line for line in after.splitlines() if line.startswith('define ') and '@'+n+'(' in line)
        assert 'ebpfos.typed.object' not in definition,n
    assert any(t['kind']==18 and t['name']=='user' for t in btf_types(a.out/'positive.o').values())
    def body(text,name):
        start=text.index('@'+name+'(');start=text.index('{',start);end=text.index('\n}',start)
        attributes=dict(re.findall(r'^attributes #(\d+) = \{(.*?)\}$',text,re.M))
        return [' '.join(re.sub(r'#(\d+)',lambda m:'{'+attributes[m[1]]+'}',line.split(', !dbg')[0]).split()) for line in text[start:end].splitlines()[1:] if 'llvm.dbg.' not in line]
    for n in ('context_acquire_write','context_release_write','context_try_write',
              'context_unknown_write','context_parameter_write'):
        assert body(before,n)==body(after,n),n
    for n in ('chain','checked','write','required','caller','nested','leaf_read','read_output','follow','produced'):assert body(before,n)==body(after,n),n
    for n in ('required_object','required_optional_access','required_publication'):
        assert body(before,n)==body(after,n),n
    assert 'call i64 @__ebpfos_read_' not in '\n'.join(body(after,'chain'))
    # The early stage must retain these same checked nominal interfaces before
    # read outlining hides the original field loads. Native record writers
    # impose checked typed-input requirements, without granting store authority.
    env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve())}
    early=json.loads(run('early-objects',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-btf-native-object-arguments,verify',a.out/'positive.bc',
        '-o',a.out/'early.bc'],env))
    assert early['native_object_arguments']>=6,early
    run('early-reads',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-btf-read-chains,verify',a.out/'early.bc',
        '-o',a.out/'early-reads.bc'],env)
    early_ir=run('early-ir',['llvm-dis-18',a.out/'early-reads.bc','-o','-'])
    for n in ('chain','checked','caller','nested','leaf_read','read_output','follow','produced'):
        assert body(before,n)==body(early_ir,n),n
    for n in ('write','required'):
        definition=next(line for line in early_ir.splitlines()
            if line.startswith('define ') and '@'+n+'(' in line)
        assert ('ebpfos.typed.object' in definition)==(n=='write'),n
        assert body(before,n)==body(early_ir,n),n
    for n in ('stack_reload','user','union_read','produced_dynamic','produced_bits'):
        definition=next(line for line in early_ir.splitlines()
            if line.startswith('define ') and '@'+n+'(' in line)
        assert 'ebpfos.typed.object' not in definition,n
    # A nominal writer imposes an independently checked caller interface.
    # Indexed offsets and loaded pointers used as addresses still need their
    # nominal input checks. A numeric returned representation can instead
    # retain complete memory bounds; it supplies no result pointee authority.
    writers = r'''typedef unsigned long word;
struct node { struct node *next; word value; };
struct leaf { word value; };
extern struct node *allocate_node(void);
extern void observe_node(struct node *);
void indexed_writer(struct node *p,unsigned index,word value) { p[index].value=value; }
struct node *returning_writer(struct node *p,word value) { p->value=value; return p->next; }
void loaded_indexed_writer(struct node *p,unsigned index,word value) { p->next[index].value=value; }
void allocated_writer(struct node *p,word value) {
 struct node *other=allocate_node(); observe_node(other); p->value=value;
}
word allocated_reader(const struct node *p) {
 struct node *other=allocate_node(); observe_node(other); return p->value;
}
void scalar_indexed_writer(struct leaf *p,unsigned index,word value) { p[index].value=value; }
'''
    (a.out/'writer-native.c').write_text(writers)
    run('writer-native',['clang-18','-O2','-g','-target','bpf','-c',
        a.out/'writer-native.c','-o',a.out/'writer-native.o'])
    _,writer_tags,writer_before,writer_after=lower('writer-inputs',writers,a.out/'writer-native.o')
    for name in ('indexed_writer','loaded_indexed_writer'):
        assert (name,'arg:trusted',0) in writer_tags,name
        assert body(writer_before,name)==body(writer_after,name),name
    assert ('returning_writer','arg:nonnull',0) in writer_tags
    assert ('returning_writer','arg:trusted',0) not in writer_tags
    assert body(writer_before,'returning_writer')==body(writer_after,'returning_writer')
    assert ('allocated_writer','arg:nonnull',0) in writer_tags
    assert ('allocated_writer','arg:trusted',0) not in writer_tags
    assert body(writer_before,'allocated_writer')==body(writer_after,'allocated_writer')
    assert ('allocated_reader','arg:untrusted',0) in writer_tags
    assert body(writer_before,'allocated_reader')==body(writer_after,'allocated_reader')
    for name in ('scalar_indexed_writer',):
        definition=next(line for line in writer_after.splitlines()
            if line.startswith('define ') and '@'+name+'(' in line)
        assert 'ebpfos.typed.object' not in definition,name
    # Scalar-only buffers and mismatching source layouts retain their previous
    # contracts, even when the use walk sees an indexed write.
    mismatch=writers.replace('word value;', 'unsigned value; unsigned padding;')
    _,bad_writer_tags,_,_=lower('writer-layout-mismatch',mismatch,a.out/'writer-native.o')
    for name in ('indexed_writer','loaded_indexed_writer','allocated_writer','returning_writer'):
        assert (name,'arg:trusted',0) not in bad_writer_tags,name
    second=json.loads(run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-object-types,verify',a.out/'positive.typed.bc','-o',a.out/'repeat.bc'],{**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve())}))
    assert second['typed_object_parameters']==0,second
    assert (a.out/'positive.typed.bc').read_bytes()==(a.out/'repeat.bc').read_bytes()
    # Same total extent, different member widths: no object contract.
    bad=positive.replace('word value;','unsigned value; unsigned padding;')
    wrong,_,_,_=lower('layout-mismatch',bad,a.out/'native.o');assert wrong['typed_object_parameters']==0,wrong
    nested=positive.replace('struct leaf { word value; };','struct leaf { unsigned value; unsigned padding; };')
    wrong_nested,_,_,_=lower('nested-layout-mismatch',nested,a.out/'native.o')
    assert wrong_nested['typed_object_parameters']==10,wrong_nested
    (a.out/'flavour.c').write_text(SOURCE)
    run('flavour-native',['clang-18','-O2','-g','-target','bpf','-c',a.out/'flavour.c','-o',a.out/'flavour-native.o'])
    ambiguous,_,_,_=lower('ambiguous',positive,a.out/'flavour-native.o');assert ambiguous['typed_object_parameters']==3,ambiguous
    # The new function has no native prototype, but retains exact source
    # parameters and the complete existing kernel object layout.
    fresh=positive.replace('word read_output(', 'word new_read_output(').replace('void write(', 'void new_write(')
    _,fresh_tags,_,fresh_ir=lower('new-interface',fresh,a.out/'native.o')
    assert ('new_read_output','arg:untrusted',0) in fresh_tags
    assert 'ebpfos.typed.object' in next(line for line in fresh_ir.splitlines() if '@new_read_output(' in line and line.startswith('define '))
    assert 'ebpfos.typed.object' not in next(line for line in fresh_ir.splitlines() if '@new_write(' in line and line.startswith('define '))
    bad_fresh=fresh.replace('word value;', 'unsigned value; unsigned padding;')
    _,_,_,bad_fresh_ir=lower('new-interface-layout-mismatch',bad_fresh,a.out/'native.o')
    assert 'ebpfos.typed.object' not in next(line for line in bad_fresh_ir.splitlines() if '@new_read_output(' in line and line.startswith('define '))
    if a.packet_plugin:
        run('writer-role-pack',['opt-18','-load-pass-plugin='+str(a.packet_plugin.resolve()),
            '-passes=ebpfos-scalar-arg-packets,verify',a.out/'positive.typed.bc',
            '-o',a.out/'writer-role.packed.bc'])
        run('writer-role-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/'writer-role.packed.bc','-o',a.out/'writer-role.o'])
        writer_names={'write','required','context_parameter_write','context_acquire_write',
                      'context_release_write','context_try_write','context_unknown_write'}
        assert {tag for tag in tags(a.out/'writer-role.o') if tag[0] in writer_names}=={
            tag for tag in found if tag[0] in writer_names}
        for name in ('write','required','context_parameter_write'):
            assert parameter_record(a.out/'writer-role.o',name)==parameter_record(a.out/'positive.o',name),name
        # The object pass runs before packet lowering in the actual pipeline.
        # Five ignored record pointers must not pin six inputs to BPF registers.
        wide=positive+'''\nword unused_wide(const struct node *a,const struct node *b,
            const struct node *c,const struct node *d,const struct node *e,unsigned n)
            { return (word)n * 31 + 7; }\n'''
        _,_,_,typed=lower('wide-unused',wide,a.out/'native.o',pack=True)
        definition=next(line for line in typed.splitlines() if line.startswith('define ') and '@unused_wide(' in line)
        assert 'ebpfos.typed.object' not in definition,definition
        packed=run('wide-packed-ir',['llvm-dis-18',a.out/'wide-unused.packed.bc','-o','-'])
        definition=next(line for line in packed.splitlines() if line.startswith('define ') and '@unused_wide(' in line)
        assert definition.count('ptr ')==1 and definition.count(',')==4,definition
        assert 'ebpfos.source.value-abi' in definition,definition
    proof_controls=0
    if a.units and a.null_plugin:
        proof_source="""typedef unsigned long word;
struct node {struct node *next;word value;};
__attribute__((noinline)) void proven(struct node *p) {p->value++;}
void unknown(struct node *p) {p->value++;}
void guarded(struct node *p) {if(p)p->value++;}
void caller(struct node *p) {if(p)proven(p);}
"""
        source=a.out/'proof.c';source.write_text(proof_source)
        run('proof-cc',['clang-18','-target','bpf','-O2','-g','-fno-delete-null-pointer-checks',
            '-emit-llvm','-c',source,'-o',a.out/'proof.bc'])
        run('proof-image',['clang-18','-target','bpf','-O2','-g','-c',source,'-o',a.out/'proof.o'])
        run('proof-prepare',[a.units.resolve(),'--prepare','--input',a.out/'proof.bc','--out',a.out/'proof-prepared'])
        prepared=a.out/'proof-prepared/linked.bc'
        ir=run('proof-source',['llvm-dis-18',prepared,'-o','-'])
        definition=next(l for l in ir.splitlines()if l.startswith('define ')and '@proven('in l)
        assert 'ebpfos.inferred.nonnull'in definition,definition
        env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'proof.o').resolve())}
        run('proof-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-native-object-arguments,verify',prepared,'-o',a.out/'proof-typed.bc'],env)
        run('proof-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'proof-typed.bc','-o',a.out/'proof-typed.o'])
        found_proof=tags(a.out/'proof-typed.o')
        assert ('proven','arg:nonnull',0)in found_proof
        assert ('proven','arg:nullable',0)not in found_proof
        assert ('unknown','arg:nonnull',0)in found_proof
        assert ('guarded','arg:trusted',0)in found_proof
        assert ('guarded','arg:nullable',0)in found_proof
        null_env={**env,'EBPFOS_TYPE_BTF':str(a.trap_btf.resolve())}if a.trap_btf else env
        null_input=a.out/'proof-typed.bc'
        if a.bindings_plugin:
            run('proof-bindings',['opt-18','-load-pass-plugin='+str(a.bindings_plugin.resolve()),
                '-passes=ebpfos-koperation-bindings,verify',null_input,'-o',a.out/'proof-bound.bc'],null_env)
            null_input=a.out/'proof-bound.bc'
        check=json.loads(run('proof-null',['opt-18','-load-pass-plugin='+str(a.null_plugin.resolve()),
            '-passes=ebpfos-checked-null-uses,verify',null_input,'-o',a.out/'proof-checked.bc'],null_env))
        checks={row['function']:row['inserted_checks']for row in check['functions']}
        assert checks['proven']==0 and checks['guarded']==0 and checks['unknown']==0,checks
        proof_controls=3
    print(json.dumps(dict(controls=43+proof_controls,typed_parameters=result['typed_object_parameters'],source_bodies_unchanged=19,
                         unused_inputs_untagged=True,wide_packet_checked=bool(a.packet_plugin))))

if __name__=='__main__':main()
