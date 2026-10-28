"""One AC-window family: pairing and source-control-flow refusals (host only)."""

import argparse

import gzip

import json

import os

import re

from pathlib import Path

import subprocess

stac='call void asm sideeffect "stac", "~{memory}"()\n'

clac='call void asm sideeffect "clac", "~{memory}"()\n'

cases={
    'balanced':(stac+clac+'ret void',1),
    'sequential':(stac+clac+stac+clac+'ret void',2),
    'unclosed':(stac+'ret void',0),
    'close_only':(clac+'ret void',0),
    'nested':(stac+stac+clac+clac+'ret void',0),
    'real_call':(stac+'call void @external()\n'+clac+'ret void',0),
    'prefixed_open':('call void asm sideeffect ".byte 0x66; stac", "~{memory}"()\n'+clac+'ret void',0),
    'prefixed_close':(stac+'call void asm sideeffect ".byte 0x66; clac", "~{memory}"()\nret void',0),
    'source_ret':('call void asm sideeffect "stac;retq", "~{memory}"()\n'+clac+'ret void',0),
    'separate_blocks':(stac+'br label %next\nnext:\n'+clac+'ret void',1),
}

cases['source_rsp']=(stac+'%sp = call i64 @llvm.read_register.i64(metadata !0)\n'+'call void @llvm.write_register.i64(metadata !0, i64 %sp)\n'+clac+'ret void',1)

cases['flags_register']=(stac+'call void @llvm.write_register.i64(metadata !1, i64 0)\n'+clac+'ret void',0)

cases['other_register']=(stac+'%sp = call i64 @llvm.read_register.i64(metadata !2)\n'+clac+'ret void',0)

cases['two_closes']=(stac+'br i1 %choice, label %yes, label %no\nyes:\n'+clac+'ret void\nno:\n'+clac+'ret void', (1,2))

cases['open_loop']=(stac+'br label %loop\nloop:\n%index = phi i32 [ 0, %entry ], [ %next, %loop ]\n%next = add i32 %index, 1\n%more = icmp ult i32 %next, 4\nbr i1 %more, label %loop, label %exit\nexit:\n'+clac+'ret void',1)

cases['unclosed_arm']=(stac+'br i1 %choice, label %yes, label %no\nyes:\n'+clac+'ret void\nno:\nret void',0)

cases['closed_join']=( 'br i1 %choice, label %yes, label %join\nyes:\n'+stac+'br label %join\njoin:\n'+clac+'ret void',0)

cases['shared_close']=( 'br i1 %choice, label %yes, label %no\nyes:\n'+stac+'br label %join\nno:\n'+stac+'br label %join\njoin:\n'+clac+'ret void',0)

cases['call_arm']=(stac+'br i1 %choice, label %yes, label %no\nyes:\ncall void @external()\n'+clac+'ret void\nno:\n'+clac+'ret void',0)

cases['nested_blocks']=(stac+'br label %next\nnext:\n'+stac+clac+clac+'ret void',0)

cases['reopen_loop']=( 'br label %loop\nloop:\n'+stac+'br i1 %choice, label %loop, label %exit\nexit:\n'+clac+'ret void',0)

cases['closed_loop']=( 'br label %loop\nloop:\n'+stac+clac+'br i1 %choice, label %loop, label %exit\nexit:\nret void',1)

rows=[]

env=dict(os.environ,P_X86_KOP_USER_ACCESS_OPEN_BTF_ID='101',
         P_X86_KOP_USER_ACCESS_CLOSE_BTF_ID='102')


def main():
    global args, attributes, body, check, cleanup, cmd, f, found, group, line, name, number, optimized, optimized_calls, optimized_text, p, pairs, r, refusal, result, source, text
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for name,(body,pairs) in cases.items():
        source=args.out/(name+'.ll');result=args.out/(name+'.out.ll')
        source.write_text('target triple = "x86_64-pc-linux-gnu"\n'
                         'declare void @external()\n'
                         'declare i64 @llvm.read_register.i64(metadata)\n'
                         'declare void @llvm.write_register.i64(metadata, i64)\n'
                         'define void @window_family(i1 %choice) {\nentry:\n'+body+'\n}\n!0 = !{!\"rsp\"}\n!1 = !{!\"rflags\"}\n!2 = !{!\"esp\"}\n')
        cmd=['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=p-x86-lower,verify','-S',str(source),'-o',str(result)]
        r=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        with gzip.open(args.out/(name+'.log.gz'),'wb') as f:f.write(r.stdout)
        assert r.returncode==0,(name,r.stdout.decode())
        text=result.read_text()
        found=text.count('!ebpfos.koperation.func')
        assert found==(sum(pairs) if isinstance(pairs,tuple) else 2*pairs),(name,found,pairs)
        assert text.count('!ebpfos.koperation.source-memory-free')==found,(name,text)
        optimized=args.out/(name+'.optimized.ll')
        cleanup=subprocess.run(['opt-18','-passes=default<O2>,verify','-S',str(result),'-o',str(optimized)],
                               stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        with gzip.open(args.out/(name+'.optimized.log.gz'),'wb') as f:f.write(cleanup.stdout)
        assert cleanup.returncode==0,(name,cleanup.stdout.decode())
        optimized_text=optimized.read_text()
        attributes={number:body for number,body in re.findall(r'^attributes #(\d+) = \{(.*)\}$',optimized_text,re.M)}
        optimized_calls=[line for line in optimized_text.splitlines() if 'call ' in line and '.byte 0x85,0x40' in line]
        for line in optimized_calls:
            group=re.search(r' #(\d+)',line)
            assert group and '"ebpfos.koperation.source-memory-free"="1"' in attributes[group[1]],(name,line)
        check=['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
               '-passes=p-x86-require-lowered,verify',str(result),'-disable-output']
        refusal=subprocess.run(check,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        with gzip.open(args.out/(name+'.requirements.log.gz'),'wb') as f:f.write(refusal.stdout)
        assert (refusal.returncode==0)==bool(pairs),(name,refusal.stdout.decode())
        rows.append(dict(control=name,pairs=pairs,proof_calls=found,
                         optimized_proof_calls=len(optimized_calls),optimized_facts_retained=True,
                         lower_rc=r.returncode,requirements_rc=refusal.returncode,
                         argv=cmd,requirements_argv=check))
    with gzip.open(args.out/'controls.json.gz','wt') as f:json.dump(rows,f,indent=2)
    print(f'{len(rows)} AC-window host controls passed; placeholder IDs were never loaded.')
