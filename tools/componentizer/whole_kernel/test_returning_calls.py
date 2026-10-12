#!/usr/bin/env python3
"""Completed nested calls and failed-child resumes; host diagnostics only."""
import argparse
from pathlib import Path
import re
import subprocess

SOURCE = r'''
#include <stdint.h>
volatile uint64_t effects, capture;
__attribute__((noinline)) uint64_t leaf(uint64_t n, uint64_t seed) {
  ++effects; const uint64_t once = ++capture;
  while (n--) { seed = seed * 33 + n; ++effects; }
  return seed ^ once;
}
__attribute__((noinline)) int32_t signed_leaf(uint64_t n, uint64_t seed) {
  while (n--) { seed = seed * 33 + n; ++effects; }
  return (int32_t)seed;
}
__attribute__((noinline)) void void_leaf(uint64_t n) {
  while (n--) { capture += n; ++effects; }
}
__attribute__((noinline)) uint64_t middle(uint64_t n, uint64_t seed) {
  ++effects;
  uint64_t value = leaf(n, seed + ++capture);
  int32_t signed_value = signed_leaf(n % 5, value);
  void_leaf(n % 7);
  return value + (int64_t)signed_value + ++effects;
}
__attribute__((noinline)) uint64_t outer(uint64_t n, uint64_t seed) {
  ++effects;
  for (uint64_t i = 0; i < n; ++i) seed ^= middle(i % 13, seed + i);
  return seed + ++capture;
}
__attribute__((noinline)) uint64_t once(uint64_t n, uint64_t seed) {
  ++effects;
  return leaf(n, seed + ++capture) + ++effects;
}
__attribute__((noinline)) uint64_t pointer_leaf(uint64_t *p, uint64_t n) {
  uint64_t value = 0;
  while (n--) { value += *p; *p++ += 1; ++effects; }
  return value;
}
__attribute__((noinline)) uint64_t pointer_parent(uint64_t *p, uint64_t n) {
  ++effects; return pointer_leaf(p, n) ^ ++capture;
}
__attribute__((noinline)) void output_leaf(uint64_t n, uint64_t seed, uint64_t *p) {
  while (n--) { seed = seed * 33 + n; *p = seed; ++effects; }
}
__attribute__((noinline)) uint64_t output_parent(uint64_t n, uint64_t seed) {
  uint64_t saved = seed;
  ++effects; output_leaf(n, seed, &saved);
  output_leaf(n % 5, saved, &saved);
  return saved ^ ++capture;
}
uint64_t *retained;
__attribute__((noinline)) void retaining_leaf(uint64_t n, uint64_t *p) {
  while (n--) { retained = p; *p += ++effects; }
}
__attribute__((noinline)) uint64_t escaped_output(uint64_t n) {
  uint64_t saved = n; retaining_leaf(n, &saved); return saved;
}
__attribute__((noinline)) uint64_t nullable_parent(uint64_t n, uint64_t seed) {
  output_leaf(n, seed, (uint64_t *)0); return effects;
}
__attribute__((noinline)) void identity_leaf(uint64_t n, uint64_t *p) {
  while (n--) if (p == (uint64_t *)n) ++effects;
}
__attribute__((noinline)) uint64_t identity_parent(uint64_t n) {
  uint64_t saved = n; identity_leaf(n, &saved); return saved;
}
__attribute__((noinline)) uint64_t aligned_output(uint64_t n) {
  _Alignas(32) uint64_t saved = n; output_leaf(n, n, &saved); return saved;
}
__attribute__((noinline)) uint64_t recursive(uint64_t n) {
  return n ? recursive(n - 1) + ++effects : 0;
}
'''

CONTROL = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern volatile uint64_t effects, capture;
extern uint64_t outer(uint64_t,uint64_t),once(uint64_t,uint64_t),pointer_parent(uint64_t*,uint64_t),output_parent(uint64_t,uint64_t);
extern uint64_t outer_step(uint64_t,uint64_t,void*) __asm__("outer.group");
extern uint64_t once_step(uint64_t,uint64_t,void*) __asm__("once.group");
extern uint64_t pointer_step(uint64_t*,uint64_t,void*) __asm__("pointer_parent.group");
extern uint64_t output_step(uint64_t,uint64_t,void*) __asm__("output_parent.group");
extern uint64_t single(uint64_t,uint64_t,void*) __asm__("once.step");
int main(void) {
  uint64_t record[4096], original[512], data[512]; unsigned checks=0,pending=0;
  for(unsigned n=0;n<200;++n) for(unsigned which=0;which<4;++which) {
    for(unsigned i=0;i<512;++i)data[i]=original[i]=(uint64_t)i*0x9e3779b97f4a7c15ULL+n;
    effects=7;capture=11;
    uint64_t expected=which==0?outer(n,19):which==1?once(n,19):which==2?pointer_parent(original,n):output_parent(n,19);
    uint64_t expected_effects=effects,expected_capture=capture;
    effects=7;capture=11;memset(record,0,sizeof(record));unsigned status=0,calls=0;
    while(!status && calls++<10000){status=which==0?outer_step(n,19,record):which==1?once_step(n,19,record):which==2?pointer_step(data,n,record):output_step(n,19,record);pending+=!status;}
    if(status!=1 || record[1]!=expected || effects!=expected_effects || capture!=expected_capture || memcmp(data,original,sizeof(data)))return 3;
    uint64_t saved[4096];memcpy(saved,record,sizeof(saved));
    status=which==0?outer_step(n,19,record):which==1?once_step(n,19,record):which==2?pointer_step(data,n,record):output_step(n,19,record);
    if(status!=1 || memcmp(record,saved,sizeof(saved)))return 4;
    ++checks;
  }
  effects=7;capture=11;uint64_t expected=once(11,19),ee=effects,ec=capture;
  effects=7;capture=11;memset(record,0,sizeof(record));record[1]=0xdeadbeef;
  if(single(11,19,record)!=0 || record[0]!=PARENT_PHASE)return 5;
  uint64_t good=record[CHILD_SLOT];record[CHILD_SLOT]=999999;
  uint64_t saved[4096];memcpy(saved,record,sizeof(saved));uint64_t pe=effects,pc=capture;
  if(single(11,19,record)!=2 || record[0]!=saved[0] || record[1]!=saved[1] ||
      memcmp(record+CHILD_SLOT,saved+CHILD_SLOT,CHILD_BYTES) || effects!=pe || capture!=pc)return 6;
  memcpy(saved,record,sizeof(saved));
  for(unsigned i=1;i<128;++i)if(single(11,19,record)!=2 || memcmp(record,saved,sizeof(saved)) || effects!=pe || capture!=pc)return 6;
  record[CHILD_SLOT]=good;unsigned status=0;
  while(!status)status=single(11,19,record);
  if(status!=1 || record[1]!=expected || effects!=ee || capture!=ec)return 7;
  printf("completed=%u pending=%u failed_resumes=128 repaired_completions=1 errors=0\n",checks,pending);return 0;
}
'''

def main():
    p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def run(args):return subprocess.run(list(map(str,args)),check=True,capture_output=True,text=True)
    (out/'source.c').write_text(SOURCE)
    run(['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    current=out/'source.bc'
    # A later parent reuses existing child steps rather than creating aliases.
    for name,children in [('outer',['middle','leaf','signed_leaf','void_leaf']),('once',['leaf']),('pointer_parent',['pointer_leaf']),('output_parent',['output_leaf'])]:
        after=out/(name+'.bc')
        arguments=[a.tool,'--input',current,'--function',name,'--quantum',16,'--out',after]
        for child in children:arguments+=['--callee',child]
        result=run(arguments);print(result.stdout.strip())
        if name=='once':
            row=next(line.split(',') for line in result.stdout.splitlines() if line.startswith('call_frame,once,'))
            control=CONTROL.replace('CHILD_SLOT',str(int(row[3])//8)).replace('PARENT_PHASE',row[5]).replace('CHILD_BYTES',row[4])
            (out/'control.c').write_text(control)
        current=after
    run(['llc-18','-filetype=obj',current,'-o',out/'source.o'])
    run(['clang-18','-O2','-no-pie',out/'control.c',out/'source.o','-o',out/'control'])
    print(run([out/'control']).stdout.strip())
    ir=run(['llvm-dis-18',current,'-o','-']).stdout
    assert 'ptrtoint' not in ir and 'store ptr' in ir
    for line in ir.splitlines():
        if line.startswith('define ') and '.step(' in line:assert 'nocapture' not in line,line
    refusal=subprocess.run([str(a.tool),'--input',str(out/'source.bc'),'--function','recursive','--out',str(out/'refused.bc')],capture_output=True,text=True)
    assert refusal.returncode and 'recursive_suspended_calls' in refusal.stderr,refusal.stderr
    refusal=subprocess.run([str(a.tool),'--input',str(out/'source.bc'),'--function','escaped_output','--callee','retaining_leaf','--out',str(out/'refused-escape.bc')],capture_output=True,text=True)
    assert refusal.returncode and 'escaping_local_storage' in refusal.stderr,refusal.stderr
    refusal=subprocess.run([str(a.tool),'--input',str(out/'source.bc'),'--function','aligned_output','--callee','output_leaf','--out',str(out/'refused-alignment.bc')],capture_output=True,text=True)
    assert refusal.returncode and 'unsupported_local_alignment' in refusal.stderr,refusal.stderr
    refusal=subprocess.run([str(a.tool),'--input',str(out/'source.bc'),'--function','identity_parent','--callee','identity_leaf','--out',str(out/'refused-identity.bc')],capture_output=True,text=True)
    assert refusal.returncode and 'escaping_local_storage' in refusal.stderr,refusal.stderr
    revised=out/'nullable-caller.bc'
    run([a.tool,'--input',current,'--function','nullable_parent','--callee','output_leaf','--out',revised])
    ir=run(['llvm-dis-18',revised,'-o','-']).stdout
    line=next(line for line in ir.splitlines() if line.startswith('define ') and '@output_leaf.step(' in line)
    assert 'ebpfos.returning.inferred-nonnull' not in line,line
    print('typed pointers, source ABI, recursive-call and escaping-output refusals: passed')
    print('additional nullable caller withdraws the private inferred contract: passed')
    print('pointer identity observation refuses local relocation: passed')
    print('stronger local alignment is not weakened by relocation: passed')

if __name__=='__main__':main()
