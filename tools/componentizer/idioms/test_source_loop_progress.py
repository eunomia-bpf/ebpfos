#!/usr/bin/env python3
"""Retain zero behavior when source iteration effects supplied progress."""
import argparse
from pathlib import Path
import subprocess

def main():
    p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    def body(name,effect='',loop=True,attributes=''):
        tag=', !llvm.loop !0' if loop else ''
        return f'''define i64 @{name}(i64 noundef %n,i64 noundef %d){attributes} {{
entry:
 %enter=icmp uge i64 %n,%d
 br i1 %enter,label %loop,label %exit
loop:
 %word=phi i64 [ %n,%entry ],[ %next,%loop ]
 {effect}
 %next=sub i64 %word,%d
 %done=icmp ult i64 %next,%d
 br i1 %done,label %exit,label %loop{tag}
exit:
 %result=phi i64 [ %n,%entry ],[ %next,%loop ]
 ret i64 %result
}}
'''
    source=body('pure_source')+body('source_call','call void @effect()')+body('no_promise',loop=False)+body('function_only',loop=False,attributes=' mustprogress')
    source+='declare void @effect()\n!0=distinct !{!0,!1}\n!1=!{!"llvm.loop.mustprogress"}\n'
    (a.out/'source.ll').write_text(source)
    def run(args):return subprocess.run(list(map(str,args)),capture_output=True,text=True,check=True)
    args=['opt-18','-load-pass-plugin='+str(a.plugin.resolve())]
    result=run([*args,'-passes=ebpfos-source-loop-progress,verify','-S',a.out/'source.ll','-o',a.out/'captured.ll'])
    assert result.stderr.strip()=='SOURCE_PURE_PROGRESS loops=1'
    captured=(a.out/'captured.ll').read_text()
    # Simulate the observed trap: a later effect lowering erases a call but
    # leaves the loop's mustprogress. Its source-purity fact must stay absent.
    erased=captured.replace('  call void @effect()\n','')
    assert 'call void @effect()' not in erased
    (a.out/'lowered.ll').write_text(erased)
    run([*args,'-passes=function(ebpfos-subtraction-loops),verify','-S',a.out/'lowered.ll','-o',a.out/'after.ll'])
    after=(a.out/'after.ll').read_text()
    for name in ('pure_source','source_call','no_promise','function_only'):
        fn=after.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert 'subtraction.quotient' in fn
        assert ('subtraction.zero' in fn)==(name!='pure_source'),name
    print('source-pure promise captured; three zero-divisor paths retained, including erased source effect')

if __name__=='__main__':main()
