#!/usr/bin/env python3
"""Source NULL exits and saved-header checks; host diagnostics only."""
import argparse
from pathlib import Path
import subprocess

SOURCE=r'''
#include <stdint.h>
volatile uint64_t effects, capture;
__attribute__((noinline)) uint64_t guarded(uint64_t *p, uint64_t n) {
  ++effects; if (!p) return 17;
  uint64_t saved=*p; ++capture;
  while(n--) { saved=saved*33+n; *p=saved; ++effects; }
  return saved ^ ++capture;
}
__attribute__((noinline)) uint64_t parent(uint64_t *p, uint64_t n) {
  ++effects; if(!p) return 19;
  return guarded(p,n)+ ++effects;
}
__attribute__((noinline)) uint64_t joined(uint64_t *p,uint64_t *q,uint64_t n) {
  ++effects; if(!p || !q) return 21;
  while(n--) { *p += *q+n; ++effects; }
  return *p ^ *q;
}
__attribute__((noinline)) uint64_t unchecked(uint64_t *p,uint64_t n) {
  uint64_t saved=19;
  while(n--) { saved=saved*33+n; *p=saved; ++effects; }
  return saved;
}
'''
CONTROL=r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern volatile uint64_t effects,capture;
extern uint64_t guarded(uint64_t*,uint64_t),parent(uint64_t*,uint64_t),joined(uint64_t*,uint64_t*,uint64_t);
extern uint64_t g(uint64_t*,uint64_t,void*) __asm__("guarded.group");
extern uint64_t s(uint64_t*,uint64_t,void*) __asm__("guarded.step");
extern uint64_t a(uint64_t*,uint64_t,void*) __asm__("parent.group");
extern uint64_t j(uint64_t*,uint64_t*,uint64_t,void*) __asm__("joined.group");
int main(void) {
  uint64_t record[128];unsigned completed=0,pending=0;
  for(unsigned n=0;n<200;++n)for(unsigned which=0;which<3;++which)for(unsigned mode=0;mode<5;++mode) {
    uint64_t native[2]={19,23},actual[2]={19,23};
    uint64_t *p=mode==1 || mode==3?0:native,*q=mode==2 || mode==3?0:native+(mode!=4);
    effects=7;capture=11;
    uint64_t expected=which==0?guarded(p,n):which==1?parent(p,n):joined(p,q,n);
    uint64_t ee=effects,ec=capture;
    p=mode==1 || mode==3?0:actual;q=mode==2 || mode==3?0:actual+(mode!=4);
    effects=7;capture=11;memset(record,0,sizeof(record));unsigned status=0,calls=0;
    while(!status && calls++<10000){status=which==0?g(p,n,record):which==1?a(p,n,record):j(p,q,n,record);pending+=!status;}
    if(status!=1 || record[1]!=expected || effects!=ee || capture!=ec || memcmp(native,actual,sizeof(native)))return 3;
    uint64_t before[128];memcpy(before,record,sizeof(before));
    status=which==0?g(p,n,record):which==1?a(p,n,record):j(p,q,n,record);
    if(status!=1 || effects!=ee || capture!=ec || memcmp(before,record,sizeof(before)))return 4;
    ++completed;
  }
  uint64_t value=19,original=19;effects=7;capture=11;uint64_t expected=guarded(&original,11),ee=effects,ec=capture;
  effects=7;capture=11;memset(record,0,sizeof(record));record[1]=0xdeadbeef;
  if(s(&value,11,record)!=0)return 5;
  uint64_t before[128];memcpy(before,record,sizeof(before));uint64_t pe=effects,pc=capture;
  for(unsigned i=0;i<128;++i)if(s(0,11,record)!=2 || effects!=pe || capture!=pc || memcmp(before,record,sizeof(before)))return 6;
  unsigned status=0;while(!status)status=s(&value,11,record);
  if(status!=1 || record[1]!=expected || value!=original || effects!=ee || capture!=ec)return 7;
  printf("completed=%u pending=%u invalid_null_resumes=128 repaired_completions=1 errors=0\n",completed,pending);return 0;
}
'''
def main():
    p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def run(args):return subprocess.run(list(map(str,args)),capture_output=True,text=True,check=True)
    (out/'source.c').write_text(SOURCE);(out/'control.c').write_text(CONTROL)
    run(['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    current=out/'source.bc'
    for name in ['guarded','parent','joined']:
        after=out/(name+'.bc');args=[a.tool,'--input',current,'--function',name,'--quantum',16,'--out',after]
        if name=='parent':args+=['--callee','guarded']
        text=run(args).stdout;print(text.strip());assert 'source_null_checks,'+name+','+str(2 if name=='joined' else 1) in text
        current=after
    run(['llc-18','-filetype=obj',current,'-o',out/'source.o'])
    run(['clang-18','-O2','-no-pie',out/'control.c',out/'source.o','-o',out/'control'])
    print(run([out/'control']).stdout.strip())

if __name__=='__main__':main()
