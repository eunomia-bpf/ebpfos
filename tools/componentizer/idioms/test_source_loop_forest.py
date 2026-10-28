"""Independent proved loops keep effects and do not acquire repeated iterators."""

import argparse,json,re,subprocess

from pathlib import Path

commands=[]

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=argv,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert not q.returncode,(label,q.stderr[-2500:]);return q.stdout+q.stderr

source='''#define N __attribute__((noinline))
N unsigned leaf(volatile unsigned *s,unsigned n){n&=65535;for(unsigned i=0;i<n;++i)*s+=i;return *s;}
N unsigned disjoint(volatile unsigned *s,unsigned n){n&=16383;for(unsigned i=0;i<n;++i)*s+=i;for(unsigned j=0;j<n;++j)*s^=j;return *s;}
N unsigned nested(volatile unsigned *s,unsigned n){n&=16383;for(unsigned i=0;i<3;++i)for(unsigned j=0;j<n;++j)*s+=i+j;return *s;}
N unsigned short_loop(volatile unsigned *s,unsigned n){for(unsigned i=0;i<16;++i)*s+=i+n;return *s;}
N unsigned unproved(volatile unsigned *s,unsigned n){while(*s)(*s)++;return n;}
'''

names=['leaf','disjoint','nested','short_loop','unproved']

texts={}

outputs={}

summary=dict(source_functions=5,selected_loops=4,selected_functions=3,unchanged_functions=2,host_diagnostic_matches=45,idempotent=True,volatile_stores_preserved=6)


def main():
    global a, arm, cmd, linker, log, n, outputs, p, selected, texts
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['before','after','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(source)
    run('compile',['clang-18','-O2','-g','-fno-unroll-loops','-target','bpf','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    for n in names:run('extract-'+n,['llvm-extract-18','--func='+n,a.out/'source.bc','-o',a.out/(n+'.bc')])
    (a.out/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+n+'.bc\n'for n in names))
    (a.out/'members').write_text('\n'.join(names)+'\n')
    (a.out/'host.c').write_text('''#include <stdio.h>
extern unsigned leaf(volatile unsigned *,unsigned),disjoint(volatile unsigned *,unsigned),nested(volatile unsigned *,unsigned),short_loop(volatile unsigned *,unsigned),unproved(volatile unsigned *,unsigned);
struct iterator {int current,end;};
int bpf_iter_num_new(struct iterator *p,int start,int end){p->current=start;p->end=end;return 0;}
int *bpf_iter_num_next(struct iterator *p){if(p->current>=p->end)return 0;++p->current;return &p->current;}
void bpf_iter_num_destroy(struct iterator *p){(void)p;}
int main(void){unsigned sizes[]={0,1,15,16,8191,8192,8193,16383,65535};unsigned (*functions[])(volatile unsigned *,unsigned)={leaf,disjoint,nested,short_loop,unproved};for(unsigned f=0;f<5;++f)for(unsigned i=0;i<9;++i){volatile unsigned s=f==4?0:i*12345;unsigned v=functions[f](&s,sizes[i]);printf("%u:%u:%u:%u\\n",f,i,v,s);}return 0;}
''')
    for arm,linker in [('before',a.before),('after',a.after)]:
     cmd=[linker.resolve(),'--compiled-units','--units',a.out/'units.tsv','--members',a.out/'members','--out',a.out/(arm+'.bc'),'--graph',a.out/(arm+'.tsv')]
     for n in names:cmd+=['--entry',n]
     log=run(arm,cmd);selected=re.findall(r'^finite_memory_loop_iterator (\w+) ',log,re.M);assert sorted(selected)==(['disjoint','disjoint','leaf','nested']if arm=='after'else[]),(arm,selected)
     texts[arm]=run(arm+'-ir',['llvm-dis-18',a.out/(arm+'.bc'),'-o','-'])
     run(arm+'-host',['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',a.out/(arm+'.bc'),a.out/'host.c','-o',a.out/arm]);outputs[arm]=run(arm+'-execute',[a.out/arm])
    assert outputs['before']==outputs['after']and len(outputs['after'].splitlines())==45
    for n in ['short_loop','unproved']:run('unchanged-'+n,['llvm-diff-18',a.out/'before.bc',a.out/'after.bc',n])
    for arm in ['before','after']:
     assert len(re.findall(r'store volatile i32',texts[arm]))==6
    for n in names:run('again-extract-'+n,['llvm-extract-18','--func='+n,a.out/'after.bc','-o',a.out/('again-'+n+'.bc')])
    (a.out/'again.tsv').write_text('function\tunit\n'+''.join(n+'\tagain-'+n+'.bc\n'for n in names))
    cmd=[a.after.resolve(),'--compiled-units','--units',a.out/'again.tsv','--members',a.out/'members','--out',a.out/'again.bc','--graph',a.out/'again.tsv.out']
    for n in names:cmd+=['--entry',n]
    assert 'finite_memory_loop_iterator 'not in run('again',cmd)
    run('idempotent',['llvm-diff-18',a.out/'after.bc',a.out/'again.bc'])
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
