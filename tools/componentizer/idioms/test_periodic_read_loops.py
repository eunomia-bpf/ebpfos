"""Full modular periods and refusal counterexamples for source read bounds."""

import argparse,re,subprocess

from pathlib import Path

SOURCE=r'''#include <stdint.h>
__attribute__((noinline)) uint64_t odd_scan(const uint64_t *p,uint16_t start,uint16_t n){
 uint16_t i=start;while((uint16_t)(i<<2)<n){if(p[i])return i;i+=3;}return i;
}
__attribute__((noinline)) uint64_t volatile_scan(const volatile uint64_t *p,uint16_t start,uint16_t n){
 uint16_t i=start;while((uint16_t)(i<<2)<n){if(p[i])return i;i+=3;}return i;
}
__attribute__((noinline)) uint64_t atomic_scan(const _Atomic uint64_t *p,uint16_t start,uint16_t n){
 uint16_t i=start;while((uint16_t)(i<<2)<n){if(p[i])return i;i+=3;}return i;
}
__attribute__((noinline)) uint64_t clock_scan(const uint64_t *p,uint16_t start,uint16_t n){
 uint16_t i=start;while((uint16_t)(i<<2)<n){if(p[i]==__builtin_readcyclecounter())return i;i+=3;}return i;
}
extern void observe(uint64_t);
__attribute__((noinline)) uint64_t observable_scan(const uint64_t *p,uint16_t start,uint16_t n){
 uint16_t i=start;while((uint16_t)(i<<2)<n){observe(i);if(p[i])return i;i+=3;}return i;
}
__attribute__((noinline)) uint64_t writer_scan(uint64_t *p,uint16_t start,uint16_t n){
 uint16_t i=start;while((uint16_t)(i<<2)<n){if(p[i])return i;p[i]=7;i+=3;}return i;
}
'''

CONTROL=r'''#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern uint64_t odd_scan(const uint64_t *,uint16_t,uint16_t),before_scan(const uint64_t *,uint16_t,uint16_t);
uint64_t host_bpf_loop(unsigned n,uint64_t (*cb)(unsigned,void*),void *p,uint64_t flags){
 if(flags || n>8388608)return -7;for(unsigned i=0;i<n;++i)if(cb(i,p))return i+1;return n;
}
static uint64_t words[65536];
int main(void){unsigned cases=0;const unsigned visits[]={1,2,63,8192,32768,65535,65536};
 for(unsigned i=0;i<7;++i)for(unsigned start=0;start<9;++start){
  memset(words,0,sizeof(words));uint16_t target=(uint16_t)(start+3*(visits[i]-1));words[target]=1;
  uint64_t x=before_scan(words,start,65535),y=odd_scan(words,start,65535);
  if(x!=target || y!=x)return 3;++cases;
 }
 puts("full_period_host_matches=63 errors=0");return 0;
}
'''

def command(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert not p.returncode,p.stderr;return p


def main():
    global a, before, body, h, name, no_progress, normalized, t, text, x, y, z
    a=argparse.ArgumentParser();a.add_argument('--plugin',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();x.out.mkdir(parents=True,exist_ok=True)
    (x.out/'source.c').write_text(SOURCE);(x.out/'control.c').write_text(CONTROL)
    command(['clang-18','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',x.out/'source.c','-o',x.out/'source.bc'])
    y=command(['opt-18','-load-pass-plugin='+str(x.plugin.resolve()),'-passes=ebpfos-bounded-loop-callbacks,verify','-S',x.out/'source.bc','-o',x.out/'after.ll'])
    assert 'odd_scan backedges=65535 callbacks=65536' in y.stderr,y.stderr
    text=(x.out/'after.ll').read_text();before=command(['llvm-dis-18',x.out/'source.bc','-o','-']).stdout
    for name in ['volatile_scan','atomic_scan','clock_scan','observable_scan','writer_scan']:
     body=lambda t:re.search(r'^define[^\n]*@'+name+r'\([^}]+^}',t,re.M).group()
     normalized=lambda t:re.sub(r'![0-9]+|#[0-9]+','!id',body(t))
     assert normalized(text)==normalized(before),name
    no_progress=before.replace('!"llvm.loop.mustprogress"','!"test.no-progress"');(x.out/'no-progress.ll').write_text(no_progress)
    z=command(['opt-18','-load-pass-plugin='+str(x.plugin.resolve()),'-passes=ebpfos-bounded-loop-callbacks,verify','-S',x.out/'no-progress.ll','-o',x.out/'no-progress-after.ll']);assert 'odd_scan backedges' not in z.stderr
    command(['llvm-extract-18','--recursive','--func=odd_scan',x.out/'source.bc','-o',x.out/'before.bc'])
    command(['llvm-dis-18',x.out/'before.bc','-o',x.out/'before.ll']);t=(x.out/'before.ll').read_text().replace('@odd_scan','@before_scan');(x.out/'before.ll').write_text(t)
    command(['clang-18','-O2','-c',x.out/'before.ll','-o',x.out/'before.o'])
    command(['llvm-extract-18','--recursive','--func=odd_scan','--func=odd_scan.bounded.callback',x.out/'after.ll','-o',x.out/'after.bc'])
    h=command(['llvm-dis-18',x.out/'after.bc','-o','-']).stdout.replace('inttoptr (i64 181 to ptr)','@host_bpf_loop')+'\ndeclare i64 @host_bpf_loop(i32,ptr,ptr,i64)\n';(x.out/'host.ll').write_text(h)
    command(['clang-18','-O2','-c',x.out/'host.ll','-o',x.out/'after.o'])
    command(['clang-18','-O2',x.out/'control.c',x.out/'before.o',x.out/'after.o','-o',x.out/'host'])
    # The callback helper is an integer call in LLVM; remap only the diagnostic
    # native object through the existing host adapter used by loop controls.
    print(command([x.out/'host']).stdout,end='');print('source_bounds=1 refusals=6 compiler_verify=pass')
