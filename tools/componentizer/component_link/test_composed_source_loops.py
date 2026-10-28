"""Composed finite loops retain results, early exits and volatile effects."""

import argparse,json,re,subprocess

from pathlib import Path

commands=[]

def run(label,argv):
 q=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 (a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=list(map(str,argv)),rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2))
 assert q.returncode==0,(label,q.stderr);return q.stdout+q.stderr

texts={}

outputs={}

summary=dict(host_matches=1026,selected_bodies=2,unchanged_bodies=2,idempotent=1)


def main():
    global a, arm, body, linker, log, n, name, outputs, p, text, texts
    p=argparse.ArgumentParser()
    for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'helper.c').write_text('''
__attribute__((noinline)) unsigned helper(volatile unsigned *state,unsigned n) {
 unsigned sum=0;for(unsigned i=0;i<n;i++){*state+=i^n;sum+=i;}return sum;
}
''')
    (a.out/'caller.c').write_text('''
extern unsigned helper(volatile unsigned *,unsigned);
unsigned composed(volatile unsigned *state,unsigned n,unsigned stop) {
 unsigned sum=helper(state,n);for(unsigned i=0;i<n;i++) {*state+=i;if(i==stop)return sum+i;}return sum+n;
}
unsigned short_loop(volatile unsigned *state,unsigned n) {unsigned sum=helper(state,n);for(unsigned i=0;i<16;i++)*state+=i;return sum;}
unsigned unproved(volatile unsigned *state,unsigned n) {unsigned sum=helper(state,n);while(*state)(*state)++;return sum;}
''')
    for name in ['helper','caller']:
     run(name,['clang-18','-O2','-g','-fno-unroll-loops','-target','bpf','-emit-llvm','-c',a.out/(name+'.c'),'-o',a.out/(name+'.bc')])
    for name in ['composed','short_loop','unproved']:
     run('extract-'+name,['llvm-extract-18','--func='+name,a.out/'caller.bc','-o',a.out/(name+'.bc')])
    (a.out/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+n+'.bc\n' for n in ['helper','composed','short_loop','unproved']))
    (a.out/'members').write_text('helper\ncomposed\nshort_loop\nunproved\n')
    (a.out/'host.c').write_text('''#include <stdio.h>
#include <stdint.h>
extern unsigned composed(volatile unsigned *,unsigned,unsigned),short_loop(volatile unsigned *,unsigned);
struct iterator {int current,end;};
int bpf_iter_num_new(struct iterator *p,int start,int end){p->current=start;p->end=end;return 0;}
int *bpf_iter_num_next(struct iterator *p){if(p->current>=p->end)return 0;p->current++;return &p->current;}
void bpf_iter_num_destroy(struct iterator *p) {(void)p;}
int main(void) {volatile unsigned effects;for(unsigned i=0;i<513;i++) {unsigned n=i<8?(unsigned[]){0,1,2,15,8191,8192,8193,16385}[i]:i*31%1025;
 effects=i*0x9e3779b9U;unsigned v=composed(&effects,n,(i&1)?i%67:n+1);printf("%u:%u:%u\\n",i,v,effects);
 effects=i*17;v=short_loop(&effects,i%113);printf("s%u:%u:%u\\n",i,v,effects);}return 0;}
''')
    for arm,linker in [('before',a.before),('after',a.after)]:
     log=run(arm,[linker.resolve(),'--compiled-units','--units',a.out/'units.tsv','--members',a.out/'members','--entry','composed','--entry','short_loop','--entry','unproved','--out',a.out/(arm+'.bc'),'--graph',a.out/(arm+'.tsv')])
     text=run(arm+'-ir',['llvm-dis-18',a.out/(arm+'.bc'),'-o','-']);texts[arm]=text
     assert ('finite_memory_loop_iterator composed ' in log)==(arm=='after')
     assert ('finite_memory_loop_iterator helper ' in log)==(arm=='after')
     assert 'finite_memory_loop_iterator short_loop ' not in log and 'finite_memory_loop_iterator unproved ' not in log
     run(arm+'-host',['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',a.out/(arm+'.bc'),a.out/'host.c','-o',a.out/arm])
     outputs[arm]=run(arm+'-execute',[a.out/arm])
    assert outputs['before']==outputs['after'] and len(outputs['after'].splitlines())==1026
    body=lambda text,name:re.search(r'^define [^\n]*@'+name+r'\(.*?^}',text,re.M|re.S).group(0)
    for name in ['short_loop','unproved']:
     assert re.sub(r'!\d+','!md',body(texts['before'],name))==re.sub(r'!\d+','!md',body(texts['after'],name)),name
    for name in ['helper','composed','short_loop','unproved']:
     run('again-extract-'+name,['llvm-extract-18','--func='+name,a.out/'after.bc','-o',a.out/('again-'+name+'.bc')])
    (a.out/'again.tsv').write_text('function\tunit\n'+''.join(n+'\tagain-'+n+'.bc\n' for n in ['helper','composed','short_loop','unproved']))
    log=run('again',[a.after.resolve(),'--compiled-units','--units',a.out/'again.tsv','--members',a.out/'members','--entry','composed','--entry','short_loop','--entry','unproved','--out',a.out/'again.bc','--graph',a.out/'again-graph.tsv'])
    assert 'finite_memory_loop_iterator ' not in log
    (a.out/'summary.json').write_text(json.dumps(summary))
    print(summary)
