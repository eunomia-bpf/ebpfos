#!/usr/bin/env python3
"""Argument-relative cursors and source fields captured once; host diagnostics."""
import argparse
from pathlib import Path
import subprocess

SOURCE=r'''
#include <stdint.h>
volatile uint64_t effects,capture;
__attribute__((noinline)) uint64_t forward(const uint64_t *p,uint64_t n) {
 ++effects;if(!p)return 17;uint64_t sum=++capture;
 while(n--){sum=sum*33+*p++;++effects;}return sum;
}
__attribute__((noinline)) uint64_t reverse(const uint64_t *p,uint64_t n) {
 ++effects;if(!p)return 19;const uint64_t *cursor=p+n;uint64_t sum=++capture;
 while(n--){sum=sum*33+*--cursor;++effects;}return sum;
}
__attribute__((noinline)) uint64_t paired(const uint64_t *p,const uint64_t *q,uint64_t n) {
 ++effects;if(!p || !q)return 21;q+=n;uint64_t sum=++capture;
 while(n--){sum=sum*33+*p++ + *--q;++effects;}return sum;
}
__attribute__((noinline)) uint64_t captured(const uint64_t **slot,uint64_t n) {
 ++effects;const uint64_t *p=*slot;uint64_t sum=++capture;if(!p)return 23;
 while(n--){sum=sum*33+*p++;++effects;}return sum;
}
__attribute__((noinline)) uint64_t variable(const uint64_t *p,uint64_t n) {
 ++effects;if(!p)return 25;uint64_t sum=++capture;
 while(n--){sum=sum*33+*p;p+=n%3;++effects;}return sum;
}
__attribute__((noinline)) uint64_t joined(const uint64_t *p,uint64_t n,uint64_t m) {
 uint64_t sum=++capture;const uint64_t *cursor=p;
 while(n--){sum=sum*33+*cursor++;++effects;}
 sum+=7;++effects;
 while(m--){sum=sum*33+*cursor++;++effects;}return sum;
}
'''
DUPLICATE=r'''
define i64 @duplicate_edges(ptr %p,i64 %n) {
entry:
 br label %loop
loop:
 %cursor=phi ptr [ %p,%entry ],[ %next,%latch ],[ %next,%latch ]
 %i=phi i64 [ 0,%entry ],[ %inc,%latch ],[ %inc,%latch ]
 %sum=phi i64 [ 0,%entry ],[ %updated,%latch ],[ %updated,%latch ]
 %done=icmp uge i64 %i,%n
 br i1 %done,label %exit,label %latch
latch:
 %value=load i64,ptr %cursor,align 8
 %updated=add i64 %sum,%value
 %next=getelementptr i64,ptr %cursor,i64 1
 %inc=add i64 %i,1
 %choice=and i64 %inc,1
 switch i64 %choice,label %exit [ i64 0,label %loop
                                i64 1,label %loop ]
exit:
 %result=phi i64 [ %sum,%loop ],[ %updated,%latch ]
 ret i64 %result
}
define i64 @different_roots(ptr %p,ptr %q,i64 %n) {
entry:
 %bit=and i64 %n,1
 %choose=icmp eq i64 %bit,0
 br i1 %choose,label %a,label %b
a:
 br label %start
b:
 br label %start
start:
 %base=phi ptr [ %p,%a ],[ %q,%b ]
 br label %loop
loop:
 %cursor=phi ptr [ %base,%start ],[ %next,%latch ]
 %i=phi i64 [ 0,%start ],[ %inc,%latch ]
 %sum=phi i64 [ 0,%start ],[ %updated,%latch ]
 %done=icmp uge i64 %i,%n
 br i1 %done,label %exit,label %latch
latch:
 %value=load i64,ptr %cursor,align 8
 %updated=add i64 %sum,%value
 %next=getelementptr i64,ptr %cursor,i64 1
 %inc=add i64 %i,1
 br label %loop
exit:
 ret i64 %sum
}
'''
CONTROL=r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern volatile uint64_t effects,capture;
extern uint64_t forward(const uint64_t*,uint64_t),reverse(const uint64_t*,uint64_t),paired(const uint64_t*,const uint64_t*,uint64_t);
extern uint64_t captured(const uint64_t**,uint64_t),variable(const uint64_t*,uint64_t);
extern uint64_t f(const uint64_t*,uint64_t,void*) __asm__("forward.group");
extern uint64_t r(const uint64_t*,uint64_t,void*) __asm__("reverse.group");
extern uint64_t j(const uint64_t*,const uint64_t*,uint64_t,void*) __asm__("paired.group");
extern uint64_t c(const uint64_t**,uint64_t,void*) __asm__("captured.step");
extern uint64_t v(const uint64_t*,uint64_t,void*) __asm__("variable.group");
extern uint64_t duplicate_edges(const uint64_t*,uint64_t);
extern uint64_t joined(const uint64_t*,uint64_t,uint64_t);
extern uint64_t jn(const uint64_t*,uint64_t,uint64_t,void*) __asm__("joined.group");
extern uint64_t different_roots(const uint64_t*,const uint64_t*,uint64_t);
extern uint64_t dr(const uint64_t*,const uint64_t*,uint64_t,void*) __asm__("different_roots.group");
extern uint64_t d(const uint64_t*,uint64_t,void*) __asm__("duplicate_edges.group");
int main(void){
 uint64_t data[512],other[512],record[256];unsigned completed=0,pending=0;
 for(unsigned i=0;i<512;++i){data[i]=(uint64_t)i*0x9e3779b97f4a7c15ULL+19;other[i]=data[i]^0xa5a5a5a5a5a5a5a5ULL;}
 for(unsigned n=0;n<200;++n)for(unsigned kind=0;kind<4;++kind)for(unsigned mode=0;mode<3;++mode){
  const uint64_t *p=mode==1?0:data,*q=mode==2?0:other;
  effects=7;capture=11;uint64_t result=kind==0?forward(p,n):kind==1?reverse(p,n):kind==2?paired(p,q,n):variable(p,n),ee=effects,ec=capture;
  effects=7;capture=11;memset(record,0,sizeof(record));unsigned status=0,calls=0;
  while(!status && ++calls<10000){status=kind==0?f(p,n,record):kind==1?r(p,n,record):kind==2?j(p,q,n,record):v(p,n,record);pending+=!status;}
  if(status!=1 || record[1]!=result || effects!=ee || capture!=ec)return 3;
  uint64_t saved[256];memcpy(saved,record,sizeof(saved));
  status=kind==0?f(p,n,record):kind==1?r(p,n,record):kind==2?j(p,q,n,record):v(p,n,record);
  if(status!=1 || memcmp(record,saved,sizeof(saved)) || effects!=ee || capture!=ec)return 4;++completed;
 }
 const uint64_t *base=data;effects=7;capture=11;uint64_t result=captured(&base,31),ee=effects,ec=capture;
 effects=7;capture=11;memset(record,0,sizeof(record));if(c(&base,31,record)!=0)return 5;
 base=other;unsigned status=0;while(!status)status=c(&base,31,record);
 if(status!=1 || record[1]!=result || effects!=ee || capture!=ec)return 6;
 for(unsigned n=0;n<200;++n){
  uint64_t expected=duplicate_edges(data,n);memset(record,0,sizeof(record));unsigned status=0,calls=0;
  while(!status && ++calls<1000)status=d(data,n,record);
  if(status!=1 || record[1]!=expected)return 7;
  expected=different_roots(data,other,n);memset(record,0,sizeof(record));status=0;calls=0;
  while(!status && ++calls<1000)status=dr(data,other,n,record);
  if(status!=1 || record[1]!=expected)return 9;
 }
 for(unsigned n=0;n<100;++n)for(unsigned m=0;m<8;++m){
  effects=7;capture=11;uint64_t expected=joined(data,n,m),ee=effects,ec=capture;
  effects=7;capture=11;memset(record,0,sizeof(record));unsigned status=0,calls=0;
  while(!status && ++calls<1000)status=jn(data,n,m,record);
  if(status!=1 || record[1]!=expected || effects!=ee || capture!=ec)return 8;
 }
 printf("completed=%u pending=%u captured_field_reads=1 duplicate_edge_cases=200 joined_cases=800 distinct_root_cases=200 errors=0\n",completed,pending);return 0;
}
'''
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--tool',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def run(argv):return subprocess.run(list(map(str,argv)),capture_output=True,text=True,check=True)
    (out/'source.c').write_text(SOURCE);(out/'control.c').write_text(CONTROL)
    run(['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    (out/'duplicate.ll').write_text(DUPLICATE);run(['llvm-as-18',out/'duplicate.ll','-o',out/'duplicate.bc'])
    run(['llvm-link-18',out/'source.bc',out/'duplicate.bc','-o',out/'joined.bc']);current=out/'joined.bc'
    for name,count in [('forward',1),('reverse',1),('paired',2),('captured',0),('variable',0),('duplicate_edges',1),('joined',2),('different_roots',0)]:
        following=out/(name+'.bc');text=run([args.tool,'--input',current,'--function',name,'--quantum',16,'--out',following]).stdout
        assert 'relative_cursors,'+name+','+str(count) in text,text;print(text.strip());current=following
    ir=run(['llvm-dis-18',current,'-o','-']).stdout
    assert 'ptrtoint' not in ir
    for name in ['captured','variable','different_roots']:
        body=ir.split('@'+name+'.step(',1)[1].split('\n}',1)[0];assert 'store ptr' in body,name
    run(['llc-18','-filetype=obj',current,'-o',out/'source.o']);run(['clang-18','-O2','-no-pie',out/'control.c',out/'source.o','-o',out/'control'])
    print(run([out/'control']).stdout.strip())
if __name__=='__main__':main()
