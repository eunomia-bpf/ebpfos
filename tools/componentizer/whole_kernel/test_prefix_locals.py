#!/usr/bin/env python3
"""Source stack identity before a return boundary; host diagnostics."""
import argparse
from pathlib import Path
import subprocess

SOURCE=r'''
@effects = global i64 0
@observed = global ptr null
@seen = global i64 0
declare void @llvm.lifetime.start.p0(i64 immarg,ptr nocapture)
declare void @llvm.lifetime.end.p0(i64 immarg,ptr nocapture)
declare void @observe(ptr)
define i64 @prefix(i64 %n,i64 %seed) {
entry:
 %local = alloca i64,align 8
 call void @llvm.lifetime.start.p0(i64 8,ptr %local)
 store volatile i64 %seed,ptr %local,align 8
 call void @observe(ptr %local)
 %old = load volatile i64,ptr %local,align 8
 call void @llvm.lifetime.end.p0(i64 8,ptr %local)
 %skip = icmp eq i64 %n,0
 br i1 %skip,label %exit,label %loop
loop:
 %count = phi i64 [ %n,%entry ],[ %next,%loop ]
 %sum = phi i64 [ %old,%entry ],[ %updated,%loop ]
 %updated = add i64 %sum,%count
 %effect = load volatile i64,ptr @effects,align 8
 %inc = add i64 %effect,1
 store volatile i64 %inc,ptr @effects,align 8
 %next = add i64 %count,-1
 %again = icmp ne i64 %next,0
 br i1 %again,label %loop,label %exit
exit:
 %result = phi i64 [ %old,%entry ],[ %updated,%loop ]
 ret i64 %result
}
'''
CONTROL=r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern uint64_t effects,seen;
extern void *observed;
extern uint64_t prefix(uint64_t,uint64_t);
extern uint64_t split(uint64_t,uint64_t,void*) __asm__("prefix.group");
void observe(uint64_t *p){ observed=p;seen=*p;++effects;*p+=7; }
int main(void){
 uint64_t frame[256];unsigned completed=0,pending=0;
 for(unsigned n=0;n<400;++n)for(unsigned mode=0;mode<3;++mode){
  uint64_t seed=mode==0?0:mode==1?UINT64_MAX:n*37;
  effects=11;seen=0;observed=0;uint64_t expected=prefix(n,seed),ee=effects,es=seen;
  effects=11;seen=0;observed=0;memset(frame,0,sizeof(frame));uint64_t status=0,address=0;unsigned calls=0;
  while(!status && ++calls<1000){
   status=split(n,seed,frame);pending+=!status;
   if(calls==1)address=(uintptr_t)observed;
   if(!address || (uintptr_t)observed!=address || seen!=es)return 3;
  }
  if(status!=1 || frame[1]!=expected || effects!=ee || seen!=es)return 4;
  uint64_t saved[256];memcpy(saved,frame,sizeof(saved));
  if(split(n,seed,frame)!=1 || memcmp(saved,frame,sizeof(saved)) || effects!=ee || (uintptr_t)observed!=address)return 5;
  frame[0]=99999;memcpy(saved,frame,sizeof(saved));
  if(split(n,seed,frame)!=2 || memcmp(saved,frame,sizeof(saved)) || effects!=ee || (uintptr_t)observed!=address)return 6;
  ++completed;
 }
 printf("completed=%u pending=%u prefix_observations=1200 completed_idempotence=1200 invalid_phases=1200 errors=0\n",completed,pending);return 0;
}
'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 def run(argv):return subprocess.run(list(map(str,argv)),capture_output=True,text=True,check=True)
 (out/'source.ll').write_text(SOURCE);(out/'control.c').write_text(CONTROL)
 run(['llvm-as-18',out/'source.ll','-o',out/'source.bc'])
 result=run([a.tool,'--input',out/'source.bc','--function','prefix','--quantum',16,'--out',out/'split.bc'])
 assert 'prefix_locals,prefix,1' in result.stdout,result.stdout;print(result.stdout.strip())
 ir=run(['llvm-dis-18',out/'split.bc','-o','-']).stdout
 body=ir.split('@prefix.step(',1)[1].split('\n}',1)[0]
 assert body.count('alloca i64, align 8')==1 and '@llvm.lifetime.start.p0' in body and '@llvm.lifetime.end.p0' in body
 assert body.count('@observe(')==1 and 'ptrtoint' not in ir
 run(['llc-18','-filetype=obj',out/'split.bc','-o',out/'split.o']);run(['clang-18','-O2','-no-pie',out/'control.c',out/'split.o','-o',out/'control']);print(run([out/'control']).stdout.strip())
 positives={
  'zero_address':SOURCE.replace(' call void @observe(ptr %local)',
       ' %alias = getelementptr i8,ptr %local,i64 0\n call void @observe(ptr %alias)').replace(
       '@llvm.lifetime.end.p0(i64 8,ptr %local)','@llvm.lifetime.end.p0(i64 8,ptr %alias)'),
  'whole_end':SOURCE.replace('@llvm.lifetime.end.p0(i64 8,ptr %local)',
       '@llvm.lifetime.end.p0(i64 -1,ptr %local)'),
 }
 for label,source in positives.items():
  (out/(label+'.ll')).write_text(source);run(['llvm-as-18',out/(label+'.ll'),'-o',out/(label+'.bc')])
  r=run([a.tool,'--input',out/(label+'.bc'),'--function','prefix','--quantum',16,'--out',out/(label+'-split.bc')])
  assert 'prefix_locals,prefix,1' in r.stdout,r.stdout
  ir=run(['llvm-dis-18',out/(label+'-split.bc'),'-o','-']).stdout
  body=ir.split('@prefix.step(',1)[1].split('\n}',1)[0]
  assert '@llvm.lifetime.start.p0' in body and '@llvm.lifetime.end.p0' in body
  run(['llc-18','-filetype=obj',out/(label+'-split.bc'),'-o',out/(label+'.o')]);run(['clang-18','-O2','-no-pie',out/'control.c',out/(label+'.o'),'-o',out/label])
  print(label,run([out/label]).stdout.strip())
 variants={
  'missing_end': SOURCE.replace(' call void @llvm.lifetime.end.p0(i64 8,ptr %local)\n',''),
  'partial_end': SOURCE.replace('@llvm.lifetime.end.p0(i64 8,ptr %local)','@llvm.lifetime.end.p0(i64 1,ptr %local)'),
  'overaligned_use': SOURCE.replace('store volatile i64 %seed,ptr %local,align 8','store volatile i64 %seed,ptr %local,align 16'),
  'resumed_address': SOURCE.replace(' %updated = add i64 %sum,%count',' call void @observe(ptr %local)\n %updated = add i64 %sum,%count'),
  'conditional_end': SOURCE.replace(' call void @llvm.lifetime.end.p0(i64 8,ptr %local)',' %should_end = icmp eq i64 %seed,0\n br i1 %should_end,label %ended,label %after_end\nended:\n call void @llvm.lifetime.end.p0(i64 8,ptr %local)\n br label %after_end\nafter_end:').replace('[ %n,%entry ]','[ %n,%after_end ]').replace('[ %old,%entry ]','[ %old,%after_end ]'),
  'nonstatic_object': SOURCE.replace(' %local = alloca i64,align 8',' br label %allocate\nallocate:\n %local = alloca i64,align 8').replace('[ %n,%entry ]','[ %n,%allocate ]').replace('[ %old,%entry ]','[ %old,%allocate ]'),
 }
 for label,source in variants.items():
  (out/(label+'.ll')).write_text(source);run(['llvm-as-18',out/(label+'.ll'),'-o',out/(label+'.bc')])
  r=subprocess.run(list(map(str,[a.tool,'--input',out/(label+'.bc'),'--function','prefix','--out',out/(label+'-refused.bc')])),capture_output=True,text=True)
  expected='unsupported_local_alignment' if label=='overaligned_use' else 'escaping_local_storage'
  assert r.returncode and expected in r.stderr,(label,r.returncode,r.stderr)
 print('prefix identity/lifetime retained; 6 escaping, live-object or alignment refusals: passed')
if __name__=='__main__':main()
