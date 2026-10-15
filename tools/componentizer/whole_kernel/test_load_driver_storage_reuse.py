#!/usr/bin/env python3
"""Compatible kernel inputs may alias unless the source requires disjointness."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess

SOURCE = r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
struct holder { word prefix; struct node child; };
#ifdef IMAGE
#ifdef EMBEDDED
struct holder pool = { .prefix=1 };
#else
struct node pool = { .value=1 };
#ifdef DISTINCT
struct node other = { .value=2 };
#endif
#endif
#endif
__attribute__((noinline)) void pair(struct node *a,struct node *b) { ++a->value; b->value+=2; }
__attribute__((noinline)) void triple(struct node *a,struct node *b,struct node *c) { ++a->value; b->value+=2; c->value+=3; }
__attribute__((noinline)) word readers(struct node *a,struct node *b) { return a->value+b->value; }
__attribute__((noinline)) word constants(const struct node *a,const struct node *b) { return a->value+2*b->value; }
__attribute__((noinline)) void outputs(struct node *a,struct node *b) { a->value=3; b->value=4; }
__attribute__((noinline)) void separate_left(struct node *restrict a,struct node *b) { ++a->value; b->value+=5; }
__attribute__((noinline)) void separate_right(struct node *a,struct node *restrict b) { ++a->value; b->value+=6; }
'''


def main():
    parser=argparse.ArgumentParser(__doc__)
    for name in ('before','after','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv,env=None):
        argv=list(map(str,argv));p=subprocess.run(argv,env=env,capture_output=True)
        (a.out/(label+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr))
        commands.append(dict(label=label,argv=argv,rc=p.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        p.check_returncode();return p.stdout.decode()
    source=a.out/'source.c';source.write_text(SOURCE)
    run('source',['clang-18','-O2','-g','-target','bpf','-emit-llvm','-c',source,'-o',a.out/'source.bc'])
    images={}
    for label,flags in [('single',[]),('embedded',['-DEMBEDDED']),('distinct',['-DDISTINCT'])]:
        image=a.out/(label+'.o');run(label+'-image',['clang-18','-O2','-g','-DIMAGE',*flags,'-target','bpf','-c',source,'-o',image]);images[label]=image
    cases=[('pair','pair','single',2,True),('triple','triple','single',3,True),
           ('readers','readers','single',2,True),('constants','constants','single',2,True),
           ('outputs','outputs','single',2,True),('embedded','pair','embedded',2,True),
           ('distinct-first','pair','distinct',2,False),
           ('noalias-left','separate_left','single',1,False),
           ('noalias-right','separate_right','single',1,False)]
    # A real source definition keeps its ownership; same-name kernel storage
    # may not replace it, even if two formals have matching record types.
    run('owned-source',['clang-18','-O2','-g','-DIMAGE','-target','bpf','-emit-llvm','-c',source,'-o',a.out/'owned.bc'])
    cases.append(('owned-source','pair','single',0,False));summary=[]
    for label,entry,image_name,count,changed in cases:
        outputs={};logs={};env=dict(os.environ,EBPFOS_TYPE_BTF=str(images[image_name].resolve()))
        unit=a.out/('owned.bc'if label=='owned-source'else 'source.bc')
        for arm,driver in [('before',a.before),('after',a.after)]:
            out=a.out/(label+'-'+arm+'.bc');outputs[arm]=out
            logs[arm]=run(label+'-'+arm,[driver,'--input',unit,'--entry',entry,'--btf',images[image_name],'--out',out],env)
            run(label+'-'+arm+'-verify',['opt-18','-passes=verify',out,'-disable-output'])
        before=[line.split('\t')for line in logs['before'].splitlines()if line.startswith('native_storage_input\t')]
        after=[line.split('\t')for line in logs['after'].splitlines()if line.startswith('native_storage_input\t')]
        assert len(after)==count,(label,logs)
        run(label+'-body',['llvm-diff-18',outputs['before'],outputs['after'],entry])
        if changed:
            assert len(before)==1,(label,logs)
            assert len({row[2]for row in after})==1,(label,after)
        else:
            assert len(before)==count,(label,logs)
            run(label+'-identical',['llvm-diff-18',outputs['before'],outputs['after']])
        if label=='distinct-first':assert len({row[2]for row in after})==2
        summary.append(dict(case=label,function=entry,before_native_inputs=len(before),after_native_inputs=len(after),original_body_equal=True,caller_changed=changed,executed_original=False))
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))


if __name__=='__main__':
    main()
