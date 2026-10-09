#!/usr/bin/env python3
"""An unused integer ABI operand still needs a scalar at a BPF call."""
import argparse
import json
from pathlib import Path
import subprocess

SOURCE='''
target triple = "bpf"
declare void @consume(i8, i16, i32, i64, i64, i128)
declare void @pointer(ptr)
declare void @llvm.assume(i1)
define void @caller(ptr %fn, i64 %n) {
  call void @consume(i8 undef, i16 poison, i32 undef, i64 poison, i64 %n, i128 poison)
  call void %fn(i64 poison, i64 37)
  call void @pointer(ptr undef)
  call void @llvm.assume(i1 undef)
  ret void
}
'''

def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    commands=[]
    def run(label,source):
        argv=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-abi-debug,verify','-S',str(source),'-o','-']
        result=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,returncode=result.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(result.stderr);result.check_returncode()
        (a.out/(label+'.ll')).write_text(result.stdout);return result.stdout
    (a.out/'source.ll').write_text(SOURCE)
    repaired=run('repaired',a.out/'source.ll')
    assert 'i8 0, i16 0, i32 0, i64 0, i64 %n, i128 poison' in repaired
    assert 'call void %fn(i64 0, i64 37)' in repaired
    assert 'call void @pointer(ptr undef)' in repaired
    assert 'call void @llvm.assume(i1 undef)' in repaired
    twice=run('twice',a.out/'repaired.ll')
    assert repaired.split('\n',1)[1]==twice.split('\n',1)[1]
    (a.out/'host-source.ll').write_text(SOURCE.replace('"bpf"','"x86_64-unknown-linux-gnu"'))
    host=run('host',a.out/'host-source.ll')
    assert 'i8 undef, i16 poison, i32 undef, i64 poison, i64 %n, i128 poison' in host
    assert 'call void %fn(i64 poison, i64 37)' in host
    print('undefined BPF scalar calls initialized; defined/pointer/wide/intrinsic/host operands preserved; repeat pass stable')

if __name__=='__main__':main()
