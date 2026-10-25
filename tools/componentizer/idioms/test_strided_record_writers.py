#!/usr/bin/env python3
"""Bounded strided writes cover real element spans, never intervening pointers."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct cell { void *link; word a,b; };
struct bank { struct cell v[4]; };
struct owned_cell { void *link __attribute__((btf_decl_tag("owner"))); word a,b; };
struct owned_bank { struct owned_cell v[4]; };
struct frozen_cell { void *link; const word a; word b; };
struct frozen_bank { struct frozen_cell v[4]; };
union choice { void *link; word bits; };
struct choices { union choice v[4]; };
void loop(struct bank *p) { for(word i=0;i<4;i++)p->v[i].a=i; }
void descending(struct bank *p) { for(word i=4;i;i--)p->v[i-1].b=i; }
void masked(struct bank *p,word n) { p->v[n&3].a=n; }
void guarded(struct bank *p,word n) { if(n<4)p->v[n].b=n; }
void volatile_write(volatile struct bank *p,word n) { p->v[n&3].a=n; }
void atomic_numeric(struct bank *p,word n) { (void)__atomic_fetch_xor(&p->v[n&3].a,n,__ATOMIC_SEQ_CST); }
void scalar_pair(struct bank *p,word n) { __builtin_memset(&p->v[n&3].a,0,16); }
void whole_element(struct bank *p,word n) { __builtin_memset(&p->v[n&3],0,24); }
void clear_loop(struct bank *p) { for(word i=0;i<4;i++)__builtin_memset(&p->v[i],0,24); }
void union_element(struct choices *p,word n) { __builtin_memset(&p->v[n&3],0,8); }
void untouched_owned_gap(struct owned_bank *p,word n) { p->v[n&3].a=n; }
void joined(struct bank *p,word n) { word *q=n&4 ? &p->v[n&3].a : &p->v[(n+1)&3].a; *q=n; }
void unknown(struct bank *p,word n) { p->v[n].a=n; }
void signed_negative(struct bank *p,long n) { if(n<4)p->v[n].a=n; }
void outside(struct bank *p) { for(word i=0;i<5;i++)p->v[i].a=i; }
void crosses_pointer(struct bank *p,word n) { __builtin_memset(&p->v[n&3].b,1,16); }
void partial_pointer(struct bank *p,word n) { __builtin_memset(&p->v[n&3].link,0,4); }
void nonzero_pointer(struct bank *p,word n) { __builtin_memset(&p->v[n&3],1,24); }
void owned_clear(struct owned_bank *p,word n) { __builtin_memset(&p->v[n&3],0,24); }
void frozen_clear(struct frozen_bank *p,word n) { __builtin_memset(&p->v[n&3],0,24); }
void frozen_scalar(struct frozen_bank *p,word n) { *(word *)&p->v[n&3].a=n; }
void const_record(const struct bank *p,word n) { ((struct bank *)p)->v[n&3].a=n; }
void partial_union(struct choices *p,word n) { __builtin_memset(&p->v[n&3],0,4); }
void unbounded_clear(struct bank *p,word n) { __builtin_memset(&p->v[n],0,24); }
void dynamic_size(struct bank *p,word n) { __builtin_memset(&p->v[n&3],0,n); }
void nullable(struct bank *p,word n) { if(p)p->v[n&3].a=n; }
void mixed_choice(struct bank *p,word n) { void *q=n&4 ? (void *)&p->v[n&3].a : (void *)&p->v[n&3].link; *(word *)q=n; }
void foreign_choice(struct bank *p,struct bank *q,word n) { (n&4 ? p : q)->v[n&3].a=n; }
'''

def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--memory-plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv,env=None):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
        commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-Xclang','-disable-llvm-passes',
        '-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'raw.bc'])
    run('promote',['opt-18','-passes=sroa,mem2reg,verify',a.out/'raw.bc','-o',a.out/'source.bc'])
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
            a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
    run('unchanged-ir',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
    for name in ('source','typed','twice'):
        run(name+'-memory',['opt-18','-load-pass-plugin='+str(a.memory_plugin.resolve()),
            '-passes=ebpfos-memory-loops,verify',a.out/(name+'.bc'),'-o',a.out/(name+'-memory.bc')])
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'-memory.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('loop','descending','masked','guarded','volatile_write','atomic_numeric','scalar_pair',
        'whole_element','clear_loop','union_element','untouched_owned_gap','joined')
    excluded=('unknown','signed_negative','outside','crosses_pointer','partial_pointer','nonzero_pointer',
        'owned_clear','frozen_clear','frozen_scalar','const_record','partial_union','unbounded_clear',
        'dynamic_size','nullable','mixed_choice','foreign_choice')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    summary=dict(contracts=len(accepted),exclusions=len(excluded),original_ir_and_executable_bytes_unchanged=True,
        atomic_ordering_and_volatile_operations_retained=True,idempotent=True,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
