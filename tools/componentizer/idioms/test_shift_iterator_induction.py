"""Check shifted recurrences past their width; host runs are compiler diagnostics."""

from pathlib import Path

import json,subprocess,sys

def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,text=True);(out/(label+'.log')).write_text(p.stdout+p.stderr);(out/(label+'-command.json')).write_text(json.dumps(args,indent=2));p.check_returncode();return p.stdout+p.stderr

source='''
typedef unsigned long word;
__attribute__((noinline)) word wide(word x){word sum=0;for(unsigned i=0;i<300;i++){sum+=x;x>>=1;}return sum;}
__attribute__((noinline)) word narrow(unsigned char x){word sum=0;for(unsigned i=0;i<513;i++){sum+=x;x>>=1;}return sum;}
__attribute__((noinline)) word stride(unsigned x){word sum=0;for(unsigned i=0;i<257;i++){sum+=x;x>>=3;}return sum;}
'''

outputs=[]


def main():
    global after, arm, before, inputs, name, out, text, tool
    before,after,out=map(Path,sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    (out/'source.c').write_text(source)
    run('compile',['clang-18','-target','bpf','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    for arm,tool in [('before',before),('after',after)]:
     text=run(arm,[tool,out/'source.bc',out/(arm+'.bc')])
     for name in ['wide','narrow','stride']:assert ('numeric_iterator_shift '+name+' ')in text if arm=='after'else ('numeric_iterator_shift '+name+' ')not in text,(arm,name,text)
    run('repeat',[after,out/'after.bc',out/'twice.bc'])
    run('idempotent',['llvm-diff-18',out/'after.bc',out/'twice.bc'])
    (out/'host.c').write_text('''
#include <stdint.h>
#include <stdio.h>
extern unsigned long wide(unsigned long),narrow(unsigned char),stride(unsigned);
struct iterator{int current,end;};
int bpf_iter_num_new(struct iterator*p,int a,int b){p->current=a-1;p->end=b;return 0;}
int*bpf_iter_num_next(struct iterator*p){if(p->current+1>=p->end)return 0;p->current++;return &p->current;}
void bpf_iter_num_destroy(struct iterator*p){p->current=p->end=0;}
int main(){uint64_t x=1;for(unsigned n=0;n<4096;n++){x^=x<<13;x^=x>>7;x^=x<<17;printf("%lu:%lu:%lu\\n",wide(x),narrow(n&255),stride(x));}}
''')
    for arm,inputs in [('original',[out/'source.c']),('after',[out/'after.bc'])]:
     run(arm+'-host-build',['clang-18','-O1','-fno-unroll-loops','-Wno-override-module','-target','x86_64-linux-gnu',*inputs,out/'host.c','-o',out/(arm+'.host')]);outputs.append(run(arm+'-host',[out/(arm+'.host')]))
    assert outputs[0]==outputs[1]
    (out/'summary.json').write_text(json.dumps(dict(source_cases=3,host_pairs=12288,idempotent=True,outputs_equal=True),indent=2))
    print('3 controls and 12288 host function pairs passed')
