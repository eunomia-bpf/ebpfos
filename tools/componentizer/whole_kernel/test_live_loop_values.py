#!/usr/bin/env python3
"""Keep iteration-local pointers in SSA; retain values across real cuts."""
import argparse
from pathlib import Path
import subprocess

SOURCE = r'''
@effects = global i64 0
declare void @mutate(ptr,i64)
define i64 @transient(ptr %slot,i64 %n) {
entry:
 %empty=icmp eq i64 %n,0
 br i1 %empty,label %exit,label %loop
loop:
 %i=phi i64 [0,%entry],[%next,%latch]
 %sum=phi i64 [0,%entry],[%answer,%latch]
 %p=load volatile ptr,ptr %slot,align 8
 %odd=and i64 %i,1
 %choose=icmp ne i64 %odd,0
 br i1 %choose,label %left,label %right
left:
 %a=load volatile i64,ptr %p,align 8
 %av=add i64 %a,%i
 br label %join
right:
 %b=load volatile i64,ptr %p,align 8
 %bv=xor i64 %b,%i
 br label %join
join:
 %v=phi i64 [%av,%left],[%bv,%right]
 br label %latch
latch:
 %answer=add i64 %sum,%v
 call void @mutate(ptr %slot,i64 %i)
 %next=add i64 %i,1
 %again=icmp ult i64 %next,%n
 br i1 %again,label %loop,label %exit
exit:
 %result=phi i64 [0,%entry],[%answer,%latch]
 ret i64 %result
}
'''
CONTROL = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern uint64_t transient(uint64_t **,uint64_t),captured(uint64_t **,uint64_t);
extern uint64_t trans_step(uint64_t **,uint64_t,void*) __asm__("transient.group");
extern uint64_t cap_step(uint64_t **,uint64_t,void*) __asm__("captured.group");
extern uint64_t nested(uint64_t **,uint64_t);
extern uint64_t nested_step(uint64_t **,uint64_t,void*) __asm__("nested.group");
uint64_t first,second,visits;
void mutate(uint64_t **slot,uint64_t i){++visits;first+=i+3;second^=i*37+11;*slot=(i&1)?&first:&second;}
int main(void){
 unsigned completed=0,pending=0;uint64_t frame[128];
 for(unsigned n=0;n<500;++n)for(unsigned mode=0;mode<3;++mode){
  first=n*17;second=~first;visits=0;uint64_t *p=&first;
  uint64_t expected=mode==2?nested(&p,n):mode?captured(&p,n):transient(&p,n),a=first,b=second,c=visits;
  unsigned which=p==&first;
  first=n*17;second=~first;visits=0;p=&first;memset(frame,0,sizeof(frame));
  unsigned calls=0;uint64_t status=0;
  while(!status && ++calls<1000){status=mode==2?nested_step(&p,n,frame):mode?cap_step(&p,n,frame):trans_step(&p,n,frame);pending+=!status;}
  if(status!=1 || frame[1]!=expected || first!=a || second!=b || visits!=c || (p==&first)!=which)return 3;
  uint64_t saved[128];memcpy(saved,frame,sizeof(frame));
  if((mode==2?nested_step(&p,n,frame):mode?cap_step(&p,n,frame):trans_step(&p,n,frame))!=1 || memcmp(saved,frame,sizeof(frame)) || visits!=c)return 4;
  frame[0]=9999;memcpy(saved,frame,sizeof(frame));
  if((mode==2?nested_step(&p,n,frame):mode?cap_step(&p,n,frame):trans_step(&p,n,frame))!=2 || memcmp(saved,frame,sizeof(frame)) || visits!=c)return 5;
  ++completed;
 }
 printf("completed=%u pending=%u effects_and_pointer_choices_preserved=1 errors=0\n",completed,pending);return completed!=1500;
}
'''
NESTED = r'''
define i64 @nested(ptr %slot,i64 %n) {
entry:
 %empty=icmp eq i64 %n,0
 br i1 %empty,label %exit,label %outer
outer:
 %i=phi i64 [0,%entry],[%next,%finish]
 %sum=phi i64 [0,%entry],[%answer,%finish]
 %p=load volatile ptr,ptr %slot,align 8
 br label %inner
inner:
 %j=phi i64 [0,%outer],[%jnext,%inner]
 %inner_sum=phi i64 [%sum,%outer],[%updated,%inner]
 %v=load volatile i64,ptr %p,align 8
 %updated=add i64 %inner_sum,%v
 call void @mutate(ptr %slot,i64 %j)
 %jnext=add i64 %j,1
 %more=icmp ult i64 %jnext,3
 br i1 %more,label %inner,label %finish
finish:
 %answer=add i64 %updated,%i
 %next=add i64 %i,1
 %again=icmp ult i64 %next,%n
 br i1 %again,label %outer,label %exit
exit:
 %result=phi i64 [0,%entry],[%answer,%finish]
 ret i64 %result
}
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def run(argv):
        return subprocess.run(list(map(str, argv)), capture_output=True, text=True, check=True).stdout

    # Read the changing pointer once before the loop in the captured variant.
    captured = SOURCE.replace('@transient(', '@captured(').replace(
        'entry:\n', 'entry:\n %p=load volatile ptr,ptr %slot,align 8\n', 1).replace(
        ' %p=load volatile ptr,ptr %slot,align 8\n %odd', ' %odd')
    source = SOURCE + 'define i64 @captured(' + captured.split('define i64 @captured(', 1)[1] + NESTED
    (out / 'source.ll').write_text(source)
    (out / 'control.c').write_text(CONTROL)
    run(['llvm-as-18', out / 'source.ll', '-o', out / 'source.bc'])
    current = out / 'source.bc'
    for name in ('transient', 'captured', 'nested'):
        following = out / (name + '.bc')
        print(run([args.tool, '--input', current, '--function', name, '--quantum', 16,
                   '--out', following]).strip())
        current = following
    ir = run(['llvm-dis-18', current, '-o', '-'])
    for name, persistent in [('transient', False), ('captured', True), ('nested', True)]:
        body = ir.split('@' + name + '.step(', 1)[1].split('\n}', 1)[0]
        assert ('store ptr' in body) == persistent, (name, body)
        assert body.count('load volatile ptr') == 1, (name, body)
    assert 'step.analysis' not in ir and 'ptrtoint' not in ir
    run(['llc-18', '-filetype=obj', current, '-o', out / 'source.o'])
    run(['clang-18', '-O2', '-no-pie', out / 'control.c', out / 'source.o', '-o', out / 'control'])
    print(run([out / 'control']).strip())


if __name__ == '__main__':
    main()
