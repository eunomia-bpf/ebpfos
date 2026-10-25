#!/usr/bin/env python3
"""Within-record link stores preserve instructions and grant no external pointer authority."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct record { void *head; void *tail; word state; };
struct nested { struct record records[2]; };
struct padded { unsigned char byte; void *link; word state; };
struct owned { void *link __attribute__((btf_decl_tag("owner"))); word state; };
struct constant { void *const link; word state; };
union mixed { void *link; word bits; };
struct union_record { union mixed value; word state; };
__attribute__((noinline)) void head_link(struct record *p) { p->tail=&p->head; p->state=0; }
void volatile_link(struct record *p) { *(void *volatile *)&p->head=&p->head; p->tail=&p->head; }
void scalar_target(struct record *p) { p->head=&p->state; }
void nested_link(struct nested *p) { p->records[1].tail=&p->records[1].head; }
void conditional(struct record *p,word n) { if(n)p->head=&p->tail; }
void other_argument(struct record *p,struct record *q) { p->head=&q->state; }
void external(struct record *p,void *q) { p->head=q; }
void stack_escape(struct record *p) { word x=0;p->head=&x; }
void one_past(struct record *p) { p->head=p+1; }
void outside(struct record *p) { *((void **)p+3)=p; }
void padding_target(struct padded *p) { p->link=(char *)p+1; }
void partial_slot(struct record *p) { *(void **)((char *)p+4)=p; }
void tagged_slot(struct owned *p) { p->link=p; }
void const_slot(struct constant *p) { *(void **)p=p; }
void const_record(const struct record *p) { *(void **)p=(void *)p; }
void atomic_link(struct record *p) { (void)__atomic_exchange_n(&p->head,p,__ATOMIC_SEQ_CST); }
void integer_address(struct record *p,word n) { p->head=(void *)n; }
void union_slot(struct union_record *p) { p->value.link=p; }
void nullable(struct record *p) { if(p)p->head=&p->state; }
void dereference(struct record *p) { p->head=p; *(word *)(*(void *volatile *)&p->head)=1; }
void escape(struct record *p) { extern void consume(void *);p->head=p;consume(p->head); }
void release(struct record *p) { extern void release_ref(void *);p->head=p;release_ref(p); }
void source_only(struct record *p,void **q) { *q=p; }
void forwarded(struct record *p) { head_link(p); }
void forward_offset(struct record *p) { head_link((struct record *)((char *)p+8)); }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--memory-plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g',
        '-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    # The baseline source object supplies the matching BTF layouts/prototypes.
    # No generated memory contract is present in this image.
    run('source-memory',['opt-18','-load-pass-plugin='+str(a.memory_plugin.resolve()),
        '-passes=ebpfos-memory-loops,verify',a.out/'source.bc','-o',a.out/'source-memory.bc'])
    run('source-image',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
        a.out/'source-memory.bc','-o',a.out/'source.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'source.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
    run('unchanged-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
    for name in ('source','typed','twice'):
        # Equal ordinary LLVM memory lowering; no verifier claim here.
        run(name+'-memory',['opt-18','-load-pass-plugin='+str(a.memory_plugin.resolve()),
            '-passes=ebpfos-memory-loops,verify',a.out/(name+'.bc'),'-o',a.out/(name+'-memory.bc')])
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'-memory.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('head_link','volatile_link','scalar_target','nested_link','conditional','forwarded','padding_target','other_argument','external','union_slot')
    excluded=('stack_escape','one_past','outside','partial_slot','tagged_slot','const_slot','const_record','atomic_link','integer_address','nullable','dereference','escape','release','source_only','forward_offset')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    # The same source proof must work without a corresponding image record.
    source_env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    run('source-layout',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-btf-types,verify',a.out/'source.bc','-o',a.out/'source-layout.bc'],source_env)
    run('source-layout-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
        a.out/'source-layout.bc','-o',a.out/'source-layout.o'])
    source_types=btf_types(a.out/'source-layout.o')
    source_functions={t['name']:i for i,t in source_types.items() if t['kind']==12}
    source_tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in source_types.values() if t['kind']==17}
    for name in accepted:assert (source_functions[name],'arg:nonnull',0) in source_tags,name
    for name in excluded:assert (source_functions[name],'arg:nonnull',0) not in source_tags,name
    run('source-layout-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'source-layout.bc'])
    source_sections=sections((a.out/'source-layout.o').read_bytes())[1]
    assert all(data==source_sections[section][1] for section,(header,data) in before.items() if header[2]&4)
    summary=dict(contracts=len(accepted),exclusions=len(excluded),source_contracts=len(accepted),source_exclusions=len(excluded),
        instructions_and_executable_bytes_unchanged=True,idempotent=True,
        stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
