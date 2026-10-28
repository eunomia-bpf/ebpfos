from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Loaded address bits can fill full unowned slots without pointer authority."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
SOURCE=r'''
typedef unsigned long word;
struct source { char *begin; };
struct report { word type; char *begin, *end, *next; };
struct owned { char *begin __attribute__((btf_decl_tag("owner"))); };
struct type_owned { char __attribute__((btf_type_tag("owner"))) *begin; };
struct frozen { char *const begin; };
union overlap { char *begin; word integer; };
char *saved;
extern char **unknown_slot(void);
extern void consume(char *);
void copy_bits(const struct source *s,struct report *d) {
    d->begin=s->begin;d->end=s->begin+8;d->next=0;
}
word compared_bits(const struct source *s,struct report *d,char *candidate) {
    char *end=s->begin+16;
    if(candidate<s->begin || candidate>=end)return 0;
    d->type=1;d->begin=s->begin;d->end=end;d->next=0;return 1;
}
void volatile_bits(const volatile struct source *s,volatile struct report *d) { d->begin=s->begin; }
void incoming(char *p,struct report *d) { d->begin=p; }
void incoming_owned(char *p __attribute__((btf_decl_tag("owner"))),struct report *d) { d->begin=p; }
void incoming_type_owned(char __attribute__((btf_type_tag("owner"))) *p,struct report *d) { d->begin=p; }
void type_owned_bits(char *p,struct type_owned *d) { d->begin=p; }
word incoming_followed(char *p,struct report *d) { d->begin=p;return *p; }
char *incoming_returned(char *p,struct report *d) { d->begin=p;return p; }
void incoming_escaped(char *p,struct report *d) { d->begin=p;saved=p; }
void incoming_unknown(char *p,struct report *d) { d->begin=p;consume(p); }
void owned_bits(const struct source *s,struct owned *d) { d->begin=s->begin; }
void frozen_bits(const struct source *s,struct frozen *d) { *(char **)d=s->begin; }
void const_record(const struct source *s,const struct report *d) { ((struct report *)d)->begin=s->begin; }
void union_bits(const struct source *s,union overlap *d) { d->begin=s->begin; }
void partial_bits(const struct source *s,struct report *d) { *(char **)((char *)&d->begin+4)=s->begin; }
void optional_bits(const struct source *s,struct report *d) { if(d)d->begin=s->begin; }
word followed_bits(const struct source *s,struct report *d) { d->begin=s->begin;return *d->begin; }
void escaped_bits(const struct source *s,struct report *d) { char *bits=s->begin;saved=bits;d->begin=bits; }
void unknown_bits(const struct source *s,struct report *d) { char *bits=s->begin;consume(bits);d->begin=bits; }
void unknown_dest(const struct source *s) { *unknown_slot()=s->begin; }
char *returned_bits(const struct source *s,struct report *d) { char *bits=s->begin;d->begin=bits;return bits; }
struct slots { char *item[4]; };
struct owned_slots { char *item[4] __attribute__((btf_decl_tag("owner"))); };
struct frozen_slots { char *const item[4]; };
union mixed_slots { char *item[4]; word scalar[4]; };
void indexed_bits(const struct slots *s,struct slots *d,word n) {
    if(n<4)d->item[n]=s->item[n];
}
void indexed_volatile_bits(const volatile struct slots *s,volatile struct slots *d,word n) {
    if(n<4)d->item[n]=s->item[n];
}
void loop_bits(const struct slots *s,struct slots *d) {
    for(word i=0;i<4;++i)d->item[i]=s->item[i];
}
void unbounded_slots(const struct slots *s,struct slots *d,word n) { d->item[n]=s->item[n]; }
void partial_slots(const struct slots *s,struct slots *d,word n) {
    if(n<3)*(char **)((char *)&d->item[n]+4)=s->item[n];
}
void owned_sequence(const struct slots *s,struct owned_slots *d,word n) {
    if(n<4)d->item[n]=s->item[n];
}
void const_sequence(const struct slots *s,struct frozen_slots *d,word n) {
    if(n<4)((char **)d->item)[n]=s->item[n];
}
void mixed_sequence(const struct slots *s,union mixed_slots *d,word n) {
    if(n<4)d->item[n]=s->item[n];
}
word followed_sequence(const struct slots *s,struct slots *d,word n) {
    if(n>=4)return 0;char *p=s->item[n];d->item[n]=p;return *p;
}
void escaped_sequence(const struct slots *s,struct slots *d,word n) {
    if(n<4){char *p=s->item[n];d->item[n]=p;consume(p);}
}
'''

def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    common=['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks']
    run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run('image',[*common,'-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
                   a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
        run(after+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(after+'.bc'),'-o',a.out/(after+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('copy_bits','compared_bits','volatile_bits','incoming','returned_bits',
              'indexed_bits','indexed_volatile_bits','loop_bits','followed_bits','followed_sequence')
    excluded=('incoming_owned','incoming_type_owned','type_owned_bits','incoming_followed','incoming_returned','incoming_escaped','incoming_unknown','owned_bits','frozen_bits','const_record','union_bits','partial_bits',
              'optional_bits','escaped_bits','unknown_bits',
              'unbounded_slots','partial_slots','owned_sequence','const_sequence',
              'mixed_sequence','escaped_sequence')
    for name in accepted:assert (functions[name],'arg:nonnull',1) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',1) not in tags,name
    ir=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
    assert 'load volatile i64' in ir and 'store volatile ptr' in ir
    for name in ('followed_bits','followed_sequence'):
        body=ir.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert 'call i64 @__ebpfos_read_' in body and 'store ptr' in body,name
        assert 'load ptr,' not in body,name
    for line in ir.splitlines():
        if line.startswith('define ') and any('@'+name+'(' in line for name in accepted):
            assert 'nonnull' not in line and 'dereferenceable' not in line,line
    assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
    # Atomic pointer copies keep their original operations and do not gain
    # ordinary byte-memory writer requirements. LLVM-only: codegen is separate.
    (a.out/'atomic.c').write_text(SOURCE+r'''
void atomic_source(const struct source *s,struct report *d) { d->begin=__atomic_load_n(&s->begin,__ATOMIC_RELAXED); }
void atomic_dest(const struct source *s,struct report *d) { __atomic_store_n(&d->begin,s->begin,__ATOMIC_RELAXED); }
''')
    run('atomic-source',[*common,'-emit-llvm','-c',a.out/'atomic.c','-o',a.out/'atomic.bc'])
    run('atomic-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
                        a.out/'atomic.bc','-o',a.out/'atomic-typed.bc'],env)
    atom=run('atomic-ir',['llvm-dis-18',a.out/'atomic-typed.bc','-o','-'])
    original_atom=run('atomic-original-ir',['llvm-dis-18',a.out/'atomic.bc','-o','-'])
    operations=[line.strip().split(', !')[0] for line in original_atom.splitlines() if ' atomic ' in line]
    assert len(operations)==2
    assert operations==[line.strip().split(', !')[0] for line in atom.splitlines() if ' atomic ' in line]
    # The required ABI is retained as a custom descriptor before read lowering.
    for name in ('atomic_source','atomic_dest'):
        line=next(line for line in atom.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
        assert 'ebpfos.record.writer.extent' not in line,line
    summary=dict(output_contracts=len(accepted),excluded_output_views=len(excluded),excluded_atomic_copies=2,
                 volatile_operations_retained=True,idempotent=True,llvm_nonnull_added=False,
                 stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
