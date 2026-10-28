"""Complete traversals and early exits across the callback grouping boundary."""

import argparse,json,re,subprocess

from pathlib import Path

commands=[]

def run(label,args):
 q=subprocess.run(list(map(str,args)),capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=list(map(str,args)),rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert not q.returncode,(label,q.stderr);return q.stdout+q.stderr

summary=dict(inputs=516,host_comparisons=1032,group_boundary=8388610,nonnull_entries_retained=2,errors=0)


def main():
    global a, arm, host, log, name, original, output, p, plugin, text
    p=argparse.ArgumentParser()
    for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(r"""
typedef unsigned long long word;
struct state {word stop,reads,prefix,sum;};
__attribute__((noinline)) word read_stop(volatile struct state *s) {return s->stop;}
__attribute__((noinline)) word walk(volatile struct state *s,word n) {
 if(!s)return 7;s->prefix++;
 for(word i=0;i<n;++i) {s->reads++;s->sum+=i;if(read_stop(s)==i)return i;}
 return n;
}
__attribute__((noinline,nonnull(1))) word required(volatile struct state *s,word n) {
 for(word i=0;i<n;++i) {s->reads++;if(read_stop(s)==i)return i;}
 return n;
}
""")
    run('source',['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    (a.out/'host.c').write_text(r"""
#include <stdio.h>
#include <stdint.h>
struct state {unsigned long long stop,reads,prefix,sum;};
extern unsigned long long walk(volatile struct state *,unsigned long long),required(volatile struct state *,unsigned long long);
unsigned long long host_bpf_loop(unsigned n,unsigned long long (*callback)(unsigned,void *),void *ctx,unsigned long long flags) {
 if(flags || n>8388608)return -7;
 for(unsigned i=0;i<n;++i)if(callback(i,ctx))return i+1;
 return n;
}
struct iterator {int current,end;};
int bpf_iter_num_new(struct iterator *p,int start,int end){p->current=start;p->end=end;return 0;}
int *bpf_iter_num_next(struct iterator *p){if(p->current>=p->end)return 0;p->current++;return &p->current;}
void bpf_iter_num_destroy(struct iterator *p){(void)p;}
int main(void) {
 for(unsigned i=0;i<258;++i) {
  unsigned long long n=i==257?8388610:i<8?(unsigned long long[]){0,1,2,8191,8192,8193,16385,UINT64_MAX}[i]:(i&1)?UINT64_MAX:i*31%1025;
  unsigned long long stop=i==257?UINT64_MAX:(i&1)?i%129:n+1;
  struct state s={stop,i*13,i*17,~(unsigned long long)i};
  unsigned long long v=walk(&s,n);printf("%u:%llu:%llu:%llu:%llu:%llu\n",i,(unsigned long long)v,(unsigned long long)s.stop,(unsigned long long)s.reads,(unsigned long long)s.prefix,(unsigned long long)s.sum);
  if(i<257) {s=(struct state){stop,i*23,i*7,~(unsigned long long)i};v=required(&s,n);printf("r%u:%llu:%llu:%llu\n",i,(unsigned long long)v,(unsigned long long)s.reads,(unsigned long long)s.prefix);}
 }
 printf("null:%llu\n",(unsigned long long)walk(0,UINT64_MAX));
 return 0;
}
""")
    run('original-host',['clang-18','-O2',a.out/'source.bc',a.out/'host.c','-o',a.out/'original'])
    original=run('original-execute',[a.out/'original'])
    for arm,plugin in [('before',a.before),('after',a.after)]:
     log=run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-source-loop-iterators,ebpfos-bounded-loop-callbacks,verify','-S',a.out/'source.bc','-o',a.out/(arm+'.ll')])
     text=(a.out/(arm+'.ll')).read_text()
     if arm=='before':assert 'bounded_loop_callback walk ' in log and '.bounded.group2' in text
     else:
      assert 'finite_memory_loop_iterator walk ' in log and '.bounded.group' not in text
      assert 'finite_memory_loop_iterator required ' in log
     # Nonnull is an actual source precondition, retained on the original entry.
     assert re.search(r'^define .*@required\(ptr [^\n]*nonnull',text,re.M),arm
     host=text.replace('inttoptr (i64 181 to ptr)','@host_bpf_loop')+'\ndeclare i64 @host_bpf_loop(i32,ptr,ptr,i64)\n'
     (a.out/(arm+'-host.ll')).write_text(host)
     run(arm+'-host',['clang-18','-O2',a.out/(arm+'-host.ll'),a.out/'host.c','-o',a.out/arm])
     output=run(arm+'-execute',[a.out/arm]);assert output==original,arm
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
