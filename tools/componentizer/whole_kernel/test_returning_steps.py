#!/usr/bin/env python3
"""Native compiler controls for completed returning loops; no admission claim."""
import argparse
from pathlib import Path
import subprocess

SOURCE = r'''
#include <stdint.h>
uint64_t effects, capture;
__attribute__((noinline)) uint64_t scalar(uint64_t n, uint64_t seed) {
  ++effects; const uint64_t once = ++capture;
  while (n--) { seed = seed * 33 + n; ++effects; }
  return seed ^ once;
}
__attribute__((noinline)) uint64_t nested(uint64_t n, uint64_t seed) {
  ++effects;
  for (uint64_t i = 0; i < n; ++i)
    for (uint64_t j = 0; j < i % 7; ++j) { seed = seed * 33 + j; ++effects; }
  return seed;
}
__attribute__((noinline)) uint64_t pointer(uint64_t *p, uint64_t n) {
  uint64_t sum = 0;
  for (uint64_t *end = p + n; p != end; ++p) { sum ^= *p; *p += 1; ++effects; }
  return sum;
}
__attribute__((noinline)) uint64_t local(uint64_t n, uint64_t seed) {
  volatile uint64_t saved = seed;
  while (n--) saved = saved * 33 + n;
  return saved;
}
extern void escape(uint64_t *);
__attribute__((noinline)) uint64_t escaped(uint64_t n) {
  uint64_t saved = n; escape(&saved); while (n--) { ++saved; escape(&saved); } return saved;
}
'''

CONTROL = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern uint64_t effects, capture;
extern uint64_t scalar(uint64_t,uint64_t),nested(uint64_t,uint64_t),pointer(uint64_t*,uint64_t),local(uint64_t,uint64_t);
extern uint64_t scalar_step(uint64_t,uint64_t,void*) __asm__("scalar.group");
extern uint64_t nested_step(uint64_t,uint64_t,void*) __asm__("nested.group");
extern uint64_t pointer_step(uint64_t*,uint64_t,void*) __asm__("pointer.group");
extern uint64_t local_step(uint64_t,uint64_t,void*) __asm__("local.group");
void escape(uint64_t *p) { *p += 1; }
int main(void) {
  uint64_t record[4096], data[512], original[512]; unsigned checks = 0, pending = 0;
  for (unsigned n=0;n<300;++n) for(unsigned which=0;which<4;++which) {
    for(unsigned i=0;i<512;++i) data[i]=original[i]=(uint64_t)i*0x9e3779b97f4a7c15ULL+n;
    effects=7;capture=11;
    uint64_t expected=which==0?scalar(n,19):which==1?nested(n,19):which==2?pointer(original,n):local(n,19);
    uint64_t expected_effects=effects, expected_capture=capture;
    effects=7;capture=11;memset(record,0,sizeof(record));uint64_t status=0;unsigned calls=0;
    while(!status && calls++<10000) {
      status=which==0?scalar_step(n,19,record):which==1?nested_step(n,19,record):which==2?pointer_step(data,n,record):local_step(n,19,record);
      pending += !status;
    }
    if(status!=1 || record[1]!=expected || effects!=expected_effects || capture!=expected_capture || memcmp(data,original,sizeof(data))) return 3;
    uint64_t saved[4096];memcpy(saved,record,sizeof(saved));uint64_t prior_effects=effects;
    uint64_t again=which==0?scalar_step(n,19,record):which==1?nested_step(n,19,record):which==2?pointer_step(data,n,record):local_step(n,19,record);
    if(again!=1 || effects!=prior_effects || memcmp(record,saved,sizeof(saved)))return 4;
    record[0]=9999;memcpy(saved,record,sizeof(saved));
    again=which==0?scalar_step(n,19,record):which==1?nested_step(n,19,record):which==2?pointer_step(data,n,record):local_step(n,19,record);
    if(again!=2 || effects!=prior_effects || memcmp(record,saved,sizeof(saved)))return 5;
    ++checks;
  }
  printf("completed=%u pending=%u errors=0\n",checks,pending);return checks!=1200;
}
'''

def main():
    p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def run(args):return subprocess.run(list(map(str,args)),check=True,capture_output=True,text=True)
    (out/'source.c').write_text(SOURCE);(out/'control.c').write_text(CONTROL)
    run(['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    current=out/'source.bc'
    for name in ('scalar','nested','pointer','local'):
        after=out/(name+'.bc')
        print(run([a.tool,'--input',current,'--function',name,'--quantum',16,'--out',after]).stdout.strip())
        current=after
    run(['llc-18','-filetype=obj',current,'-o',out/'source.o'])
    run(['clang-18','-O2','-no-pie',out/'control.c',out/'source.o','-o',out/'control'])
    print(run([out/'control']).stdout.strip())
    refusal=subprocess.run([str(a.tool),'--input',str(out/'source.bc'),'--function','escaped','--out',str(out/'refused.bc')],capture_output=True,text=True)
    assert refusal.returncode and 'escaping_local_storage' in refusal.stderr,refusal.stderr
    ir=run(['llvm-dis-18',out/'pointer.bc','-o','-']).stdout
    # The source contains no pointer-to-integer encoding. A relative cursor
    # can be rebuilt from its original argument and a saved scalar offset;
    # actual captured pointers still require typed storage.
    assert 'ptrtoint' not in ir
    assert 'store ptr' in ir or 'cursor.address' in ir
    for line in ir.splitlines():
        if line.startswith('define ') and ('@pointer.step(' in line or '@pointer.group(' in line):
            assert 'nocapture' not in line,line
    assert 'define dso_local i64 @pointer(' in ir or 'define i64 @pointer(' in ir
    print('escaping-local refusal and typed pointer storage: passed')

if __name__=='__main__':main()
