"""Compiler controls; execution comparisons are in the KVM experiment."""

import argparse

from pathlib import Path

import shlex

import subprocess

root=Path(__file__).resolve().parent

logs=[]

def run(command):
    command=list(map(str,command));r=subprocess.run(command,capture_output=True,text=True)
    logs.append('COMMAND '+shlex.join(command)+'\n'+r.stdout+r.stderr)
    (a.out/'commands.log').write_text('\n'.join(logs));r.check_returncode();return r.stdout


def main():
    global a, call, flags, p, target, text
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--plugin',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'],text=True))
    run(['clang++-18','-O1',*flags,'-std=c++17',root/'test_address_scalar_calls.cpp','-o',a.out/'controls'])
    print(run([a.out/'controls',a.out]),end='')
    for target in ['native','bpf']:
        run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/(target+'-control.bc'),'-S','-o',a.out/(target+'-after.ll')])
        text=(a.out/(target+'-after.ll')).read_text()
        call='call i64 @calculation(i64 %x)'
        assert (call in text)==(target=='native'),target
        assert 'define i64 @calculation(i64 %x)'in text,target
    print('TARGET_CONTROL_PASS native retains call; BPF expands arithmetic and retains global definition')
