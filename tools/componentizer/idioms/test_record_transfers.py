#!/usr/bin/env python3
"""Fixed scalar record transfers retain instructions and source byte extents."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct record { unsigned words[8]; };
struct pointer_record { void *p; word words[3]; };
struct padded { unsigned char first; word rest[3]; };
struct owned { word first __attribute__((btf_decl_tag("owner"))); word rest[3]; };
union mixed { void *pointer; word bits; };
struct mixed_record { union mixed value; word state; };
struct other_layout { word words[4]; };
struct type_owned { char __attribute__((btf_type_tag("owner"))) *pointer; word state; };
struct const_member { const word state; void *pointer; };
struct embedded { word prefix; struct pointer_record child; word tail; };
struct embedded_array { word prefix; struct pointer_record children[3]; };
struct embedded_owned { struct pointer_record child __attribute__((btf_decl_tag("owner"))); };
struct embedded_const { const struct pointer_record child; };
union embedded_overlap { struct pointer_record child; word words[4]; };
struct embedded_union { union embedded_overlap value; };
struct embedded_indirect { struct pointer_record *child; };
void copy(struct record *p,const struct record *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void conditional(struct record *p,const struct record *q,unsigned n) { if(n)__builtin_memcpy(p,q,sizeof(*p)); }
void portion(struct record *p,const struct record *q) { __builtin_memcpy(&p->words[2],&q->words[1],16); }
void overlap_up(struct record *p) { __builtin_memmove(&p->words[2],p,24); }
void overlap_down(struct record *p) { __builtin_memmove(p,&p->words[2],24); }
void copy_then_write(struct record *p,struct record *q) { __builtin_memcpy(p,q,32); q->words[0]=1; }
void dynamic(struct record *p,const struct record *q,word n) { __builtin_memcpy(p,q,n); }
void pointer_bits(struct pointer_record *p,const struct pointer_record *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void union_bits(struct mixed_record *p,const struct mixed_record *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void move_bits(struct pointer_record *p,const struct pointer_record *q) { __builtin_memmove(p,q,sizeof(*p)); }
void partial_pointer_bits(struct pointer_record *p,const struct pointer_record *q) { __builtin_memcpy(p,q,16); }
void union_portion(struct mixed_record *p,const struct mixed_record *q) { __builtin_memcpy(p,q,8); }
void embedded_bits(struct embedded *p,const struct embedded *q) { __builtin_memcpy(&p->child,&q->child,sizeof(p->child)); }
void embedded_array_bits(struct embedded_array *p,const struct embedded_array *q) { __builtin_memcpy(&p->children[1],&q->children[2],sizeof(p->children[1])); }
void embedded_move_bits(struct embedded_array *p) { __builtin_memmove(&p->children[1],&p->children[0],sizeof(p->children[1])); }
void embedded_whole_child(struct embedded *p,const struct pointer_record *q) { __builtin_memcpy(&p->child,q,sizeof(p->child)); }
void embedded_owned_bits(struct embedded_owned *p,const struct embedded_owned *q) { __builtin_memcpy(&p->child,&q->child,sizeof(p->child)); }
void embedded_const_bits(struct embedded_const *p,const struct embedded_const *q) { __builtin_memcpy((void *)&p->child,&q->child,sizeof(p->child)); }
void embedded_union_bits(struct embedded_union *p,const struct embedded *q) { __builtin_memcpy(&p->value.child,&q->child,sizeof(q->child)); }
void embedded_indirect_bits(struct embedded_indirect *p,const struct embedded *q) { __builtin_memcpy(p->child,&q->child,sizeof(q->child)); }
void embedded_partial_bits(struct embedded *p,const struct embedded *q) { __builtin_memcpy(&p->child,&q->child,sizeof(p->child)-1); }
void embedded_outside_bits(struct embedded_array *p,const struct embedded_array *q) { __builtin_memcpy(&p->children[3],&q->children[1],sizeof(p->children[1])); }
void embedded_interior_bits(struct embedded *p,const struct embedded *q) { __builtin_memcpy((char *)&p->child+1,&q->child,sizeof(q->child)); }
void embedded_foreign_bits(struct embedded *p,const struct other_layout *q) { __builtin_memcpy(&p->child,q,sizeof(p->child)); }
void embedded_nullable_reader(struct embedded *p,const struct embedded *q) { if(q)__builtin_memcpy(&p->child,&q->child,sizeof(p->child)); }
const struct embedded *saved_reader;
void embedded_escaped_reader(struct embedded *p,const struct embedded *q) { saved_reader=q;__builtin_memcpy(&p->child,&q->child,sizeof(p->child)); }
void mismatched_bits(struct pointer_record *p,const struct other_layout *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void owned_pointer_bits(struct type_owned *p,const struct type_owned *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void immutable_member_bits(struct const_member *p,const struct const_member *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void pointer_source(struct pointer_record *p) { __builtin_memmove(p->words,&p->p,sizeof(p->p)); }
void padding(struct padded *p,const struct padded *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void padding_source(struct padded *p) { __builtin_memmove(p->rest,(char *)p+1,4); }
void owned_fields(struct owned *p,const struct owned *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void const_fields(const struct record *p,const struct record *q) { __builtin_memcpy((void *)p,q,sizeof(*p)); }
void outside(struct record *p,const struct record *q) { __builtin_memcpy(&p->words[4],q,32); }
void nullable(struct record *p,const struct record *q) { if(p)__builtin_memcpy(p,q,sizeof(*p)); }
void empty(struct record *p,const struct record *q) { __builtin_memcpy(p,q,0); }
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
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
    run('unchanged-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
    for name in ('source','typed','twice'):
        # Dynamic-length refusal still contains a source memory intrinsic.
        # Expand it equally for object inspection; no verifier claim here.
        run(name+'-memory',['opt-18','-load-pass-plugin='+str(a.memory_plugin.resolve()),
            '-passes=ebpfos-memory-loops,verify',a.out/(name+'.bc'),'-o',a.out/(name+'-memory.bc')])
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'-memory.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('copy','conditional','portion','overlap_up','overlap_down','copy_then_write','padding','padding_source',
        'pointer_bits','union_bits','move_bits','embedded_bits','embedded_array_bits',
        'embedded_move_bits','embedded_whole_child','embedded_nullable_reader','embedded_escaped_reader')
    excluded=('dynamic','pointer_source','owned_fields','const_fields','outside','nullable','empty',
        'partial_pointer_bits','union_portion','mismatched_bits','owned_pointer_bits','immutable_member_bits',
        'embedded_owned_bits','embedded_const_bits','embedded_union_bits','embedded_indirect_bits',
        'embedded_partial_bits','embedded_outside_bits','embedded_interior_bits','embedded_foreign_bits')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    for name in ('portion','embedded_nullable_reader','embedded_escaped_reader'):
        assert (functions[name],'arg:nonnull',1) not in tags,name
    for name in ('copy','conditional','padding','pointer_bits','union_bits','move_bits',
                 'embedded_bits','embedded_array_bits','embedded_whole_child'):
        assert (functions[name],'arg:nonnull',1) in tags,name
    assert (functions['copy_then_write'],'arg:nonnull',1) in tags
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    summary=dict(contracts=len(accepted),exclusions=len(excluded),
        instructions_and_executable_bytes_unchanged=True,idempotent=True,
        stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
