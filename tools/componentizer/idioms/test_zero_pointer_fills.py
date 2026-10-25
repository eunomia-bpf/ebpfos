#!/usr/bin/env python3
"""Zero fills erase full pointer slots without creating pointer authority."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct record { void *pointer; word state; };
struct slots { void *array[2]; void (*callback)(void); const char *name; };
struct nested { struct record records[2]; };
struct padded { void *pointer; unsigned char flag; word state; };
struct owned { void *pointer __attribute__((btf_decl_tag("owner"))); word state; };
struct constant_slot { void *const pointer; word state; };
union mixed { void *pointer; word bits; };
struct union_record { union mixed value; word state; };
struct type_owned { char __attribute__((btf_type_tag("owner"))) *pointer; word state; };
union wide_mixed { void *pointer; word words[2]; };
struct prefix { word kind; union wide_mixed value; word tail; };
struct union_array { word kind; union wide_mixed values[3]; word tail; };
struct owned_prefix { void *owned __attribute__((btf_decl_tag("owner"))); union wide_mixed value; };
struct const_prefix { word kind; const union wide_mixed value; };
void clear(struct record *p) { __builtin_memset(p,0,sizeof(*p)); }
void conditional(struct record *p,unsigned n) { if(n)__builtin_memset(p,0,sizeof(*p)); }
void slot_array(struct slots *p) { __builtin_memset(p,0,sizeof(*p)); }
void nested_clear(struct nested *p) { __builtin_memset(p,0,sizeof(*p)); }
void pointer_portion(struct record *p) { __builtin_memset(&p->pointer,0,sizeof(p->pointer)); }
void nonzero(struct record *p) { __builtin_memset(p,1,sizeof(*p)); }
void dynamic(struct record *p,word n) { __builtin_memset(p,0,n); }
void partial(struct record *p) { __builtin_memset(p,0,4); }
void crossed(struct slots *p) { __builtin_memset((char *)p+4,0,8); }
void padding(struct padded *p) { __builtin_memset(p,0,sizeof(*p)); }
void owned_fields(struct owned *p) { __builtin_memset(p,0,sizeof(*p)); }
void tagged_null(struct owned *p) { p->pointer=0; }
void const_fields(const struct record *p) { __builtin_memset((void *)p,0,sizeof(*p)); }
void const_slot(struct constant_slot *p) { __builtin_memset(p,0,sizeof(*p)); }
void const_null(struct constant_slot *p) { *(void **)p=0; }
void pointer_union(struct union_record *p) { __builtin_memset(p,0,sizeof(*p)); }
void union_part(struct union_record *p) { __builtin_memset(p,0,8); }
void prefix_clear(struct prefix *p) { __builtin_memset(p,0,24); }
void subobject_clear(struct prefix *p) { __builtin_memset(&p->value,0,sizeof(p->value)); }
void array_subobjects(struct union_array *p) { __builtin_memset(&p->values[1],0,32); }
void unrelated_owner(struct owned_prefix *p) { __builtin_memset(&p->value,0,sizeof(p->value)); }
void partial_union(struct prefix *p) { __builtin_memset(&p->value,0,8); }
void crossed_union(struct prefix *p) { __builtin_memset((char *)&p->value+8,0,16); }
void prefix_owned(struct owned_prefix *p) { __builtin_memset(p,0,sizeof(*p)); }
void prefix_const(struct const_prefix *p) { __builtin_memset((void *)&p->value,0,sizeof(p->value)); }
void type_owned_clear(struct type_owned *p) { __builtin_memset(p,0,sizeof(*p)); }
void pointer_copy(struct record *p,const struct record *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void outside(struct record *p) { __builtin_memset(&p->state,0,16); }
void nullable(struct record *p) { if(p)__builtin_memset(p,0,sizeof(*p)); }
void empty(struct record *p) { __builtin_memset(p,0,0); }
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
        # Dynamic-length refusal still contains a source memory intrinsic.
        # Expand it equally for object inspection; no verifier claim here.
        run(name+'-memory',['opt-18','-load-pass-plugin='+str(a.memory_plugin.resolve()),
            '-passes=ebpfos-memory-loops,verify',a.out/(name+'.bc'),'-o',a.out/(name+'-memory.bc')])
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'-memory.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('clear','conditional','slot_array','nested_clear','pointer_portion','padding','pointer_union','pointer_copy',
              'prefix_clear','subobject_clear','array_subobjects','unrelated_owner','union_part','partial_union','crossed_union')
    excluded=('nonzero','dynamic','partial','crossed','owned_fields','tagged_null','const_fields',
              'const_slot','const_null','type_owned_clear','outside','nullable','empty',
              'prefix_owned','prefix_const')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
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
