from pathlib import Path

import json,subprocess,csv

import argparse

r=Path(__file__).resolve().parents[3]

source='''define i32 @NAME(ptr %p,ptr %out,i8 %start,i32 %seed) nosync nounwind {
entry: br label %head
head:
 %i=phi i8 [%start,%entry],[%next,%latch]
 %acc=phi i32 [%seed,%entry],[%updated,%latch]
 %index=zext i8 %i to i64
 %address=getelementptr i8,ptr %p,i64 %index
 %byte=load i8,ptr %address
 %done=icmp eq i8 %byte,0
 br i1 %done,label %exit,label %body
body:
 %odd=and i32 %acc,1
 %choose=icmp eq i32 %odd,0
 br i1 %choose,label %left,label %right
left:
 %a=add i32 %acc,17
 br label %latch
right:
 %b=xor i32 %acc,25
 br label %latch
latch:
 %updated=phi i32 [%a,%left],[%b,%right]
 %next=add i8 %i,3
 br label %head,!llvm.loop !0
exit: ret i32 %acc
}
'''

classifiers={}

rows=[]


def main():
    global _, a, actual, args, arm, b, cases, classifiers, cmd, exe, expected, f, flags, n, name, p, parser, raw, root, s, text, writer
    parser=argparse.ArgumentParser()
    for name in ['before-root','after-root','out']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    raw=args.out
    raw.mkdir(parents=True,exist_ok=True)
    cases=[('output_only',source,40,8),('output_gates_value',source.replace('%done=icmp eq i8 %byte,0','%done=icmp eq i32 %acc,17'),40,40),('output_gates_reach',source.replace(' br i1 %done,label %exit,label %body',' %gate=icmp eq i32 %acc,17\n br i1 %gate,label %test,label %body\ntest:\n br i1 %done,label %exit,label %body'),40,40),('merged_control',source.replace(' br i1 %done,label %exit,label %body',' %gate=icmp eq i32 %acc,17\n br i1 %gate,label %yes,label %no\nyes: br label %test\nno: br label %test\ntest:\n %merged=phi i1 [true,%yes],[false,%no]\n br i1 %merged,label %exit,label %body'),40,40),('nonaffine_cursor',source.replace('%next=add i8 %i,3','%step=trunc i32 %acc to i8\n %next=add i8 %i,%step'),40,40),('fixed_write',source.replace(' %next=add',' store i32 %updated,ptr %out\n %next=add'),72,72),('variable_write',source.replace(' %next=add',' %target=getelementptr i8,ptr %out,i64 %index\n store i8 %i,ptr %target\n %next=add'),-1,-1),('volatile_read',source.replace('load i8','load volatile i8'),-1,-1),('missing_progress',source.replace(',!llvm.loop !0',''),-1,-1),('opaque_call',source.replace(' %done=',' %unused=call i32 @opaque()\n %done='),-1,-1)]
    text='target datalayout="e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ndeclare i32 @opaque() nosync nounwind memory(none)\n'+''.join(s.replace('NAME',n)for n,s,_,_ in cases)+'!0=distinct !{!0,!1}\n!1=!{!"llvm.loop.mustprogress"}\n'
    (raw/'control-dependencies.ll').write_text(text)
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'],text=True).split()
    for arm,root in [('before',args.before_root),('after',args.after_root)]:
     exe=raw/(arm+'-classifier');cmd=['clang++-18','-O1',*flags,'-std=c++17','-I'+str(r/'kernel/tools/lib'),str(root/'tools/componentizer/idioms/test_finite_memory_loop_iterators.cpp'),'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',str(exe)]
     (raw/(arm+'-build-command.json')).write_text(json.dumps(cmd,indent=2));subprocess.run(cmd,stdout=open(raw/(arm+'-build.log'),'w'),stderr=subprocess.STDOUT,check=True);classifiers[arm]=str(exe)
    for n,_,b,a in cases:
     for arm,exe,expected in [('before',classifiers['before'],b),('after',classifiers['after'],a)]:
      p=subprocess.run([exe,str(raw/'control-dependencies.ll'),n],capture_output=True,text=True);(raw/(n+'-'+arm+'.log')).write_text(p.stdout+p.stderr);p.check_returncode();actual=p.stdout.strip().split(',')[1];actual=-1 if actual=='unproved'else int(actual);assert actual==expected,(n,arm,actual,expected);rows.append(dict(function=n,arm=arm,expected=expected,actual=actual))
    with(raw/'control-dependencies.csv').open('w')as f:
     writer=csv.DictWriter(f,fieldnames=['function','arm','expected','actual']);writer.writeheader();writer.writerows(rows)
    print('CONTROL_DEPENDENCIES_PASS pairs='+str(len(cases)))
