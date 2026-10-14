#!/usr/bin/env python3
"""Source-count proofs and representation-selection refusals."""
import argparse,subprocess
from pathlib import Path
HELPER='''define internal i64 @helper(i32 %n) {
entry: br label %h
h: %j=phi i32 [0,%entry],[%k,%h]
 %k=add nuw i32 %j,1
 %again=icmp ult i32 %k,%n
 br i1 %again,label %h,label %done
done: ret i64 1
}
'''
CALLER='''define i64 @caller(i32 %n) {
entry:
 %prefix=call i64 @helper(i32 %n)
 %empty=icmp eq i32 %n,0
 br i1 %empty,label %exit,label %head
head:
 %i=phi i32 [0,%entry],[%next,%head]
 store volatile i32 %i,ptr @effect,align 4
 %next=add nuw i32 %i,1
 %again=icmp ult i32 %next,%n
 br i1 %again,label %head,label %exit
exit:
 ret i64 %prefix
}
'''
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True);p.check_returncode();return p
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--plugin',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();x.out.mkdir(parents=True,exist_ok=True)
 cases=[('bounded_prefix',HELPER,CALLER,True),
  ('shared_switch_exit',HELPER,CALLER.replace('[%next,%head]','[%next,%latch]').replace(
      ' %next=add nuw i32 %i,1',
      ' %tag=and i32 %i,3\n switch i32 %tag,label %latch [i32 1,label %exit i32 2,label %exit]\nlatch:\n %next=add nuw i32 %i,1'),True),
  ('short',HELPER,CALLER.replace('icmp ult i32 %next,%n','icmp ult i32 %next,16'),False),
  ('unproved',HELPER,CALLER.replace('%again=icmp ult i32 %next,%n','%read=load volatile i32,ptr @effect\n %again=icmp ne i32 %read,0'),False),
  ('leaf','define internal i64 @helper(i32 %n) {ret i64 1}\n',CALLER,False),
  ('declared','declare i64 @helper(i32)\n',CALLER,False),
  ('aggregate',HELPER,CALLER.replace('define i64 @caller','define {i64} @caller').replace('ret i64 %prefix','%r=insertvalue {i64} poison,i64 %prefix,0\n ret {i64} %r'),False)]
 for name,helper,caller,expected in cases:
  source=x.out/(name+'.ll');before=x.out/(name+'-before.bc');after=x.out/(name+'-after.bc')
  source.write_text('target datalayout="e-p:64:64-i64:64-n32:64"\n@effect=global i32 0\n'+helper+caller)
  run(['opt-18','-passes=verify',source,'-o',before])
  p=run(['opt-18','-load-pass-plugin='+str(x.plugin.resolve()),'-passes=ebpfos-source-loop-iterators,verify',before,'-o',after])
  text=run(['llvm-dis-18',after,'-o','-']).stdout
  original=run(['llvm-dis-18',before,'-o','-']).stdout
  changed=original.splitlines()[1:]!=text.splitlines()[1:];assert changed==expected,(name,p.stderr)
  assert text.count('store volatile i32')==1,name
  if expected:
   assert 'bpf_iter_num_next' in text and 'state_bits=32 digits=2' in p.stderr,p.stderr
   assert 'llvm.loop.mustprogress' not in text
  print(name,'selected' if changed else 'unchanged')
 print('source_bound_controls=7 errors=0')
