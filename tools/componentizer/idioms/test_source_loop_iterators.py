"""Source-count proofs and representation-selection refusals."""

import argparse,re,subprocess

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


def main():
    global a, after, before, bits, body, caller, cases, changed, dynamic, early, expected, helper, liveout, name, original, p, pointer, source, text, x
    a=argparse.ArgumentParser();a.add_argument('--plugin',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();x.out.mkdir(parents=True,exist_ok=True)
    cases=[('bounded_prefix',HELPER,CALLER,True),
     ('shared_switch_exit',HELPER,CALLER.replace('[%next,%head]','[%next,%latch]').replace(
         ' %next=add nuw i32 %i,1',
         ' %tag=and i32 %i,3\n switch i32 %tag,label %latch [i32 1,label %exit i32 2,label %exit]\nlatch:\n %next=add nuw i32 %i,1'),True),
     ('short',HELPER,CALLER.replace('icmp ult i32 %next,%n','icmp ult i32 %next,16'),True),
     ('unproved',HELPER,CALLER.replace('%again=icmp ult i32 %next,%n','%read=load volatile i32,ptr @effect\n %again=icmp ne i32 %read,0'),False),
     ('leaf','define internal i64 @helper(i32 %n) {ret i64 1}\n',CALLER,True),
     ('declared','declare i64 @helper(i32)\n',CALLER,True),
     ('single_callback_limit','declare i64 @helper(i32)\n',CALLER.replace('icmp ult i32 %next,%n','icmp ult i32 %next,8388608'),True),
     ('grouped_callback_limit','declare i64 @helper(i32)\n',CALLER.replace('icmp ult i32 %next,%n','icmp ult i32 %next,8388609'),True),
     ('aggregate',HELPER,CALLER.replace('define i64 @caller','define {i64} @caller').replace('ret i64 %prefix','%r=insertvalue {i64} poison,i64 %prefix,0\n ret {i64} %r'),False)]
    pointer=CALLER.replace('define i64 @caller(i32 %n)', 'define ptr @caller(i32 %n,ptr %base)').replace('ret i64 %prefix','%r=getelementptr i8,ptr %base,i64 %prefix\n ret ptr %r')
    cases += [('pointer_leaf','define internal i64 @helper(i32 %n) {ret i64 1}\n',pointer,True),
     ('pointer_declared','declare i64 @helper(i32)\n',pointer,True),
     ('pointer_short',HELPER,pointer.replace('icmp ult i32 %next,%n','icmp ult i32 %next,16'),True),
     ('pointer_unproved',HELPER,pointer.replace('%again=icmp ult i32 %next,%n','%read=load volatile i32,ptr @effect\n %again=icmp ne i32 %read,0'),False),
     ('pointer_address_space',HELPER,pointer.replace('define ptr @caller','define ptr addrspace(1) @caller').replace('ptr %base','ptr addrspace(1) %base').replace('ret ptr %r','ret ptr addrspace(1) %r'),False)]
    liveout='''define ptr @caller(i32 %n,ptr %base) {
entry:
 %empty=icmp eq i32 %n,0
 br i1 %empty,label %exit,label %head
head:
 %i=phi i32 [0,%entry],[%next,%head]
 %wide=zext i32 %i to i64
 %p=getelementptr i8,ptr %base,i64 %wide
 store volatile i32 %i,ptr @effect,align 4
 %next=add nuw i32 %i,1
 %again=icmp ult i32 %next,%n
 br i1 %again,label %head,label %exit
exit:
 %r=phi ptr [%base,%entry],[%p,%head]
 ret ptr %r
}
'''
    early=liveout.replace('[%next,%head]','[%next,%latch]').replace(
     ' %next=add nuw i32 %i,1',
     ' %tag=and i32 %i,7\n %stop=icmp eq i32 %tag,3\n br i1 %stop,label %exit,label %latch\nlatch:\n %next=add nuw i32 %i,1').replace(
     '[%p,%head]','[%p,%head],[%p,%latch]')
    dynamic=early.replace('ptr %base)', 'ptr %base,i32 %stopat)').replace('icmp eq i32 %tag,3','icmp eq i32 %i,%stopat')
    cases += [('pointer_liveout','',liveout,True),('pointer_small_early_exit','',early,True),('pointer_early_exit','',dynamic,True)]
    for name,helper,caller,expected in cases:
     source=x.out/(name+'.ll');before=x.out/(name+'-before.bc');after=x.out/(name+'-after.bc')
     source.write_text('target datalayout="e-p:64:64-i64:64-n32:64"\n@effect=global i32 0\n'+helper+caller)
     run(['opt-18','-passes=verify',source,'-o',before])
     p=run(['opt-18','-load-pass-plugin='+str(x.plugin.resolve()),'-passes=ebpfos-source-loop-iterators,verify',before,'-o',after])
     text=run(['llvm-dis-18',after,'-o','-']).stdout
     original=run(['llvm-dis-18',before,'-o','-']).stdout
     # The helper can independently need grouped-callback lowering too. Check
     # this source caller, rather than attributing every module edit to it.
     body=lambda ir:re.sub(r'!\d+|#\d+','ID',re.search(r'^define [^\n]*@caller\(.*?^}',ir,re.M|re.S).group(0))
     changed=body(original)!=body(text);assert changed==expected,(name,p.stderr)
     assert text.count('store volatile i32')==1,name
     if expected:
      bits=2 if name=='pointer_small_early_exit'else 4 if name in ('short','pointer_short')else 23 if name=='single_callback_limit'else 24 if name=='grouped_callback_limit' else 32
      assert 'bpf_iter_num_next' in text and 'finite_memory_loop_iterator caller state_bits='+str(bits)+' digits='+str((bits+22)//23) in p.stderr,p.stderr
      assert 'llvm.loop.mustprogress' not in text
     print(name,'selected' if changed else 'unchanged')
    print('source_bound_controls=17 errors=0')
