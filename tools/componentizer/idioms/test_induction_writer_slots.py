#!/usr/bin/env python3
"""Original bounded loops clear/link only complete declared pointer slots."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct slots { void *p[4]; word count[4]; };
struct interleaved { void *p; word gap; void *q; word end; };
struct links { void *p[4][2]; };
struct tagged { void *p[4] __attribute__((btf_decl_tag("owner"))); };
struct qualified { void *const p[4]; };
void init(struct slots *p) { for(word i=0;i<4;i++){p->p[i]=&p->count[0];p->count[i]=0;} }
void moving_self(struct links *p) { for(word i=0;i<4;i++){p->p[i][0]=&p->p[i][0];p->p[i][1]=&p->p[i][0];} }
void masked_self(struct slots *p,word n) { p->p[n&3]=&p->p[(n+1)&3]; }
void dynamic_foreign(struct links *p,struct links *q) { for(word i=0;i<4;i++)p->p[i][0]=&q->p[i][0]; }
void target_one_past(struct slots *p,word n) { p->p[n&3]=&p->count[4]; }
void unaligned_target(struct slots *p,word n) { p->p[n&3]=(char *)p+(n&3); }
void unknown_target(struct slots *p,word n) { p->p[0]=&p->p[n]; }
void tagged_target(struct tagged *p,word n) { p->p[n&3]=&p->p[(n+1)&3]; }
void mixed_target(struct interleaved *p,word n) { p->p=(char *)p+8*(n&3); }
void countdown(struct slots *p) { for(word i=4;i;i--)p->p[i-1]=p; }
void clear(struct slots *p) { for(word i=0;i<4;i++)p->p[i]=0; }
void masked_clear(struct slots *p,word n) { p->p[n&3]=0; }
void guarded_clear(struct slots *p,word n) { if(n<4)p->p[n]=0; }
void numeric_loop(struct slots *p) { for(word i=0;i<4;i++)p->count[i]=i; }
void foreign_link(struct slots *p,struct slots *other) { for(word i=0;i<4;i++)p->p[i]=other; }
void escaped(struct slots *p,word n,void *other) { p->p[n&3]=other; }
void one_past(struct slots *p) { for(word i=0;i<5;i++)p->p[i]=p; }
void unknown(struct slots *p,word n) { p->p[n]=0; }
void negative(struct slots *p,long n) { if(n<4)p->p[n]=0; }
void byte_stride(struct slots *p,word n) { *(void **)((char *)p+(n&3))=0; }
void partial(struct slots *p,word n) { *(unsigned *)((char *)p+8*(n&3))=0; }
void interleaved(struct interleaved *p,word n) { *(void **)((char *)p+8*(n&3))=0; }
void owned(struct tagged *p) { for(word i=0;i<4;i++)p->p[i]=0; }
void immutable(struct qualified *p) { for(word i=0;i<4;i++)((void **)p)[i]=0; }
void readonly(const struct slots *p) { for(word i=0;i<4;i++)((void **)p)[i]=0; }
void nullable(struct slots *p) { if(p)for(word i=0;i<4;i++)p->p[i]=0; }
void walk(struct slots *p,word n) { void **q=p->p;do{*q=0;q++;}while(n--); }
void external_write(struct slots *p,word n) { *(word *)p->p[n&3]=1;p->count[0]=0; }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--driver',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv,env=None):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
        commands.append(dict(argv=argv,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode()
        return r.stdout+r.stderr
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-Xclang',
        '-disable-llvm-passes','-fno-delete-null-pointer-checks','-emit-llvm','-c',
        a.out/'source.c','-o',a.out/'raw.bc'])
    run('promote',['opt-18','-passes=sroa,mem2reg,verify',a.out/'raw.bc','-o',a.out/'source.bc'])
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
    run('unchanged',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
    for name in ('source','typed','twice'):
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('init','countdown','clear','masked_clear','guarded_clear','numeric_loop','moving_self','masked_self')
    excluded=('foreign_link','escaped','one_past','unknown','negative','byte_stride','partial',
        'interleaved','owned','immutable','readonly','nullable','walk','external_write',
        'dynamic_foreign','target_one_past','unaligned_target','unknown_target','tagged_target','mixed_target')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    observations={}
    for name,fields in [('init',8),('countdown',4),('clear',4),('numeric_loop',4),('moving_self',8)]:
        log=run(name,[a.driver.resolve(),'--input',a.out/'source.bc','--entry',name,
            '--memory-input','--observation-start','0','--out',a.out/(name+'.bc')])
        assert 'WRITER_OBSERVATIONS fields='+str(fields)+' ' in log,name
        observations[name]=fields
        for source,target in [('source',name+'-original'),(name,name+'-cloned')]:
            run(target,['llvm-extract-18','--func='+name,a.out/(source+'.bc'),'-o',a.out/(target+'.bc')])
        run(name+'-unchanged',['llvm-diff-18',a.out/(name+'-original.bc'),a.out/(name+'-cloned.bc')])
    summary=dict(contracts=len(accepted),exclusions=len(excluded),observations=observations,
        instructions_and_executable_bytes_unchanged=True,idempotent=True,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
