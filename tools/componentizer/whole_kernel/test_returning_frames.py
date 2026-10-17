#!/usr/bin/env python3
"""Source-frame dependencies cannot become returning-loop completions."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

SOURCE = r'''
#include <stdint.h>
volatile uint64_t effects;
__attribute__((noinline)) uint64_t source(uint64_t n,uint64_t lo,uint64_t hi) {
  uint64_t caller=(uint64_t)__builtin_return_address(0);
  while(n--) ++effects;
  return lo<=caller && caller<=hi;
}
'''
CONTROL = r'''
#include <stdint.h>
#include <stdio.h>
extern volatile uint64_t effects;
extern uint64_t source(uint64_t,uint64_t,uint64_t);
extern uint64_t step(uint64_t,uint64_t,uint64_t,void*) __asm__("source.group");
extern char frame_calls_begin[],frame_calls_end[];
__attribute__((noinline)) static uint64_t invoke(unsigned compiled,uint64_t n) {
  uint64_t record[1024]={0},status=0,answer;
  __asm__ volatile(".global frame_calls_begin\nframe_calls_begin:" ::: "memory");
  if(compiled) {
    unsigned entries=0;
    while(!status && entries++<1000)
      status=step(n,(uint64_t)frame_calls_begin,(uint64_t)frame_calls_end,record);
    if(status!=1)return 3;
    answer=record[1];
  } else answer=source(n,(uint64_t)frame_calls_begin,(uint64_t)frame_calls_end);
  __asm__ volatile(".global frame_calls_end\nframe_calls_end:" ::: "memory");
  return answer;
}
int main(void) {
  unsigned errors=0,completed=0,differences=0;
  for(unsigned n=0;n<100;++n) {
    effects=0;uint64_t native=invoke(0,n),native_effects=effects;
    effects=0;uint64_t generated=invoke(1,n);
    errors+=native!=1 || generated>1 || native_effects!=n || effects!=n;
    differences+=native!=generated;++completed;
  }
  printf("completed=%u differences=%u effect_errors=%u\n",completed,differences,errors);
  return errors || differences!=100;
}
'''


def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    parser.add_argument('--before-tool',type=Path)
    parser.add_argument('--cut-tool',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    commands=[];rows=[]

    def run(label,argv,success=True):
        argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(label=label,argv=argv,rc=result.returncode))
        (out/(label+'.log.gz')).write_bytes(gzip.compress((result.stdout+result.stderr).encode()))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        if success:result.check_returncode()
        return result

    (out/'source.c').write_text(SOURCE);(out/'control.c').write_text(CONTROL)
    run('source',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    if args.before_tool:
        run('before',[args.before_tool,'--input',out/'source.bc','--function','source',
                      '--quantum','16','--out',out/'before.bc'])
        run('object',['llc-18','-filetype=obj',out/'before.bc','-o',out/'before.o'])
        run('link',['clang-18','-O1','-no-pie',out/'control.c',out/'before.o','-o',out/'counterexample'])
        print(run('counterexample',[out/'counterexample']).stdout.strip())
    cases={
        'return-address':('declare ptr @llvm.returnaddress(i32 immarg)',
                          '%observed=call ptr @llvm.returnaddress(i32 0)',''),
        'frame-address':('declare ptr @llvm.frameaddress.p0(i32 immarg)',
                         '%observed=call ptr @llvm.frameaddress.p0(i32 0)',''),
        'return-slot':('declare ptr @llvm.addressofreturnaddress.p0()',
                       '%observed=call ptr @llvm.addressofreturnaddress.p0()',''),
        'saved-stack':('declare ptr @llvm.stacksave.p0()',
                       '%observed=call ptr @llvm.stacksave.p0()',''),
        'restored-stack':('declare void @llvm.stackrestore.p0(ptr)',
                          '%observed=inttoptr i64 0 to ptr',
                          'call void @llvm.stackrestore.p0(ptr %observed)'),
    }
    for label,(declaration,observe,restore) in cases.items():
        text=f'''target triple="x86_64-pc-linux-gnu"
{declaration}
define i64 @source(i64 %n) {{
entry:
  {observe}
  br label %loop
loop:
  %i=phi i64 [0,%entry],[%next,%loop]
  %next=add i64 %i,1
  %again=icmp ult i64 %next,%n
  br i1 %again,label %loop,label %exit
exit:
  {restore}
  %bits=ptrtoint ptr %observed to i64
  %answer=xor i64 %bits,%next
  ret i64 %answer
}}
'''
        for nested in (False,True):
            case=label+('-child' if nested else '-root')
            source=out/(case+'.ll');result=out/(case+'.bc')
            source.write_text(text+('define i64 @parent(i64 %n) { %v=call i64 @source(i64 %n) ret i64 %v }\n' if nested else ''))
            run(case+'-verify',['opt-18','-passes=verify',source,'-disable-output'])
            argv=[args.tool,'--input',source,'--function','parent' if nested else 'source',
                  '--out',result]
            if nested:argv+=['--callee','source']
            process=run(case,argv,False)
            assert process.returncode and 'source_frame_dependency' in process.stderr,(case,process.stderr)
            assert not result.exists(),case
            rows.append(dict(case=case,refused=True,passed=True))
        if args.cut_tool:
            source=out/(label+'-direct.ll')
            source.write_text(text.replace('@source(i64 %n)', '@source(i64 %n,ptr %record)'))
            run(label+'-direct',[args.cut_tool,source])
            rows.append(dict(case=label+'-direct',refused=True,passed=True))
    # An existing implementation cannot excuse a changed source frame use.
    plain=(out/'return-address-root.ll').read_text().replace(
        '%observed=call ptr @llvm.returnaddress(i32 0)','%observed=inttoptr i64 19 to ptr')
    (out/'plain.ll').write_text(plain)
    run('plain',[args.tool,'--input',out/'plain.ll','--function','source','--out',out/'plain.bc'])
    emitted=run('plain-disassemble',['llvm-dis-18',out/'plain.bc','-o','-']).stdout
    original_end=emitted.index('\n}',emitted.index('define i64 @source('))
    # Only the original source body changes; its emitted step remains intact.
    changed=emitted[:original_end].replace('br label %loop',
        '%frame = call ptr @llvm.returnaddress(i32 0)\n  br label %loop',1)+emitted[original_end:]
    (out/'reused.ll').write_text(changed)
    run('reused-verify',['opt-18','-passes=verify',out/'reused.ll','-disable-output'])
    process=run('reused',[args.tool,'--input',out/'reused.ll','--function','source',
                         '--out',out/'reused.bc'],False)
    assert process.returncode and 'source_frame_dependency' in process.stderr,process.stderr
    assert not (out/'reused.bc').exists()
    rows.append(dict(case='reused-source',refused=True,passed=True))
    (out/'controls.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(str(len(rows))+' source-frame controls passed')


if __name__=='__main__':main()
