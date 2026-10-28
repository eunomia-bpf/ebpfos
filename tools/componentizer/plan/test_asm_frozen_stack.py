"""Freeze preserves a proved RSP field; poison, escape and changes refuse."""

import argparse

import gzip

import json

from pathlib import Path

import subprocess

prefix='''target triple = "x86_64-pc-linux-gnu"
declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata,i64)
!0 = !{!"rsp"}
'''

scalar=''' %sp = call i64 @llvm.read_register.i64(metadata !0)
 %f = freeze i64 %sp
 call void @llvm.write_register.i64(metadata !0,i64 %f)
 ret i64 7
'''

aggregate=''' %sp = call i64 @llvm.read_register.i64(metadata !0)
 %a = insertvalue {i64,i64} poison,i64 7,0
 %b = insertvalue {i64,i64} %a,i64 %sp,1
 %f = freeze {i64,i64} %b
 %s = extractvalue {i64,i64} %f,1
 %v = extractvalue {i64,i64} %f,0
 call void @llvm.write_register.i64(metadata !0,i64 %s)
 ret i64 %v
'''

rows=[]


def main():
    global args, body, cases, expected, name, observed, parser, path, result
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    cases={'scalar':(scalar,1),'aggregate':(aggregate,1),
     'nested freeze':(aggregate.replace(' %f = freeze',' %again = freeze {i64,i64} %b\n %f = freeze').replace('freeze {i64,i64} %b\n %s','freeze {i64,i64} %again\n %s'),1),
     'poison field':(aggregate.replace('i64 %sp,1','i64 poison,1'),0),
     'undef field':(aggregate.replace('i64 %sp,1','i64 undef,1'),0),
     'escaped stack':(aggregate.replace('ret i64 %v','ret i64 %s'),0),
     'stored stack':(aggregate.replace(' ret i64 %v',' store i64 %s,ptr @escaped\n ret i64 %v'),0),
     'adjusted stack':(scalar.replace(' %f = freeze i64 %sp',' %changed = add i64 %sp,8\n %f = freeze i64 %changed'),0),
     'stack changing instruction':(scalar.replace(' %f = freeze',' call void asm sideeffect "movq %rax,%rsp", "~{memory}"()\n %f = freeze'),0),
     'changed path':(''' %sp = call i64 @llvm.read_register.i64(metadata !0)
 br i1 true,label %left,label %right
left:
 br label %join
right:
 %changed = add i64 %sp,8
 br label %join
join:
 %a = phi i64 [%sp,%left],[%changed,%right]
 %f = freeze i64 %a
 call void @llvm.write_register.i64(metadata !0,i64 %f)
 ret i64 7
''',0)}
    for name,(body,expected) in cases.items():
     path=args.out/(name.replace(' ','-')+'.ll')
     path.write_text(prefix+'@escaped = global i64 0\ndefine i64 @root() {\n'+body+'}\n')
     result=subprocess.run([args.probe.resolve(),path,path.with_suffix('.out.ll')],capture_output=True)
     (args.out/(path.stem+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
     assert result.returncode==0,(name,result.stderr.decode())
     observed=int(result.stdout);assert observed==expected,(name,observed,expected)
     rows.append(dict(control=name,closed=observed,expected=expected))
    (args.out/'rows.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS 10 frozen RSP transport controls; host only')
