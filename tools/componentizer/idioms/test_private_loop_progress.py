#!/usr/bin/env python3
"""Private operand storage versus observable source loop progress."""
import argparse
from pathlib import Path
import subprocess

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--plugin',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    shapes=[('private_binding','','',False,False,'=*rm,0',True),
            ('private_memory','','',False,False,None,True),
            ('escaped_binding','call void @capture(ptr %slot)\n','',False,False,'=*rm,0',True),
            ('volatile_binding','','',True,False,'=*rm,0',True),
            ('atomic_binding','','',False,True,'=*rm,0',True),
            ('shared_binding','','',False,False,'=*rm,0',True),
            ('effect_binding','','sideeffect ',False,False,'=*rm,0',True),
            ('machine_binding','','',False,False,'=*rm,0',True),
            ('memory_clobber','','',False,False,'=*rm,0,~{memory}',True),
            ('unmatched_output','','',False,False,'=*m,r',True),
            ('escaped_register','%leaked=call i64 asm "", "=r,0"(ptr %slot)\n','',False,False,'=*rm,0',True),
            ('no_promise','','',False,False,'=*rm,0',False),
            ('function_only','','',False,False,'=*rm,0',False)]
    source='@shared = global i64 0\ndeclare void @capture(ptr)\n'
    for name,escape,effect,volatile,atomic,constraints,promised in shapes:
        address='@shared' if name=='shared_binding' else '%slot'
        binding='' if constraints is None else f'call void asm {effect}"'+('nop' if name=='machine_binding' else '')+f'", "{constraints}"(ptr elementtype(i64) {address}, i64 %word)\n'
        load=f'load '+('atomic ' if atomic else '')+('volatile ' if volatile else '')+f'i64, ptr {address}'+(' monotonic' if atomic else '')+', align 8'
        store=lambda value:f'store '+('atomic ' if atomic else '')+('volatile ' if volatile else '')+f'i64 {value}, ptr {address}'+(' monotonic' if atomic else '')+', align 8'
        source+=f'''define i64 @{name}(i64 noundef %n,i64 noundef %d){' mustprogress' if name=='function_only' else ''} {{
entry:
 %slot=alloca i64, align 8
 {store('%n')}
 {escape}
 %enter=icmp uge i64 %n,%d
 br i1 %enter,label %loop,label %exit
loop:
 %word=phi i64 [ %n,%entry ],[ %next,%loop ]
 {binding}
 %read={load}
 %next=sub i64 %read,%d
 {store('%next')}
 %done=icmp ult i64 %next,%d
 br i1 %done,label %exit,label %loop{', !llvm.loop !0' if promised else ''}
exit:
 %result=phi i64 [ %n,%entry ],[ %next,%loop ]
 ret i64 %result
}}
'''
    source+='!0=distinct !{!0,!1}\n!1=!{!"llvm.loop.mustprogress"}\n'
    path=args.out/'source.ll';path.write_text(source)
    result=subprocess.run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-source-loop-progress,verify','-S',str(path),'-o',str(args.out/'captured.ll')],capture_output=True,text=True,check=True)
    assert result.stderr.strip()=='SOURCE_PURE_PROGRESS loops=2',result.stderr
    captured=(args.out/'captured.ll').read_text()
    for name,*unused in shapes:
        body=captured.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert ('!ebpfos.source.pure-progress' in body)==(name in ['private_binding','private_memory']),name
    print('13 source controls: 2 private facts; 11 observable, escaped, opaque or unpromised cases excluded')

if __name__=='__main__':main()
