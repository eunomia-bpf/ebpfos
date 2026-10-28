"""Scoped MC type-8 recovery checks; differential execution belongs to KVM."""

import argparse

import gzip

import json

import os

from pathlib import Path

import subprocess

source=r'''target triple="x86_64-pc-linux-gnu"
define {i64,i64,i64,i8,i8} @probe(i64 %low,i64 %high,i64 %error,i32 %index) {
%result=call {i64,i64,i64,i8,i8} asm sideeffect "testl %ecx,%ecx;stc;1:wrmsr;2:\0A.pushsection __ex_table,\22a\22\0A.balign 4\0A.long 1b-.\0A.long 2b-.\0A.long DATA\0A.popsection", "={ax},={dx},={r10},={@ccc},={@ccz},0,1,2,{cx},~{flags}"(i64 %low,i64 %high,i64 %error,i32 %index)
ret {i64,i64,i64,i8,i8} %result
}
!ebpfos.koperation.bindings=!{!0}
!0=!{!"wrmsr_unchecked",i32 ID}
'''

rows=[]


def main():
    global a, cmd, data, descriptor, f, inp, lowered, name, out, p, r, text
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for name,data,descriptor,lowered in [('type8',8,101,True),('absent_binding',8,0,False),('extra_data',264,101,False),('wrong_type',12,101,False),('safe_not_unchecked',10,101,False)]:
        inp=a.out/(name+'.ll');out=a.out/(name+'.out.ll')
        inp.write_text(source.replace('DATA',str(data)).replace('ID',str(descriptor)))
        cmd=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=p-x86-lower,default<O2>,verify','-S',str(inp),'-o',str(out)]
        r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        with gzip.open(a.out/(name+'.log.gz'),'wb') as f:f.write(r.stdout)
        assert r.returncode==0,(name,r.stdout.decode())
        text=out.read_text();assert ('__ex_table' not in text)==lowered,(name,text)
        if lowered:
            assert '!ebpfos.koperation.func' in text
            assert 'sext i32' not in text,'type8 must not assign a source error register'
            assert 'i64 %error' in text
            assert 'i64 %low' in text and 'i64 %high' in text
        rows.append(dict(control=name,data=data,descriptor=descriptor,lowered=lowered,argv=cmd))
    with gzip.open(a.out/'controls.json.gz','wt') as f:json.dump(rows,f,indent=2)
    print('5 type-8 host controls passed; placeholder IDs were never loaded.')
