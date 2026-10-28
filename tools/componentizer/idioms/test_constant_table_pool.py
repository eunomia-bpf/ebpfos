"""Bounded immutable integer reads use checked readonly constant storage."""

import argparse,ctypes,json,re,subprocess

from pathlib import Path

commands=[]

def run(args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True);commands.append(dict(argv=args,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode()

values=[(0x9e3779b9*i+0x12345678)&0xffffffff for i in range(32)]

libs=[]

pairs=0


def main():
    global a, arm, body, dst, expected, f, fn, i, idx, init, ir, lib, name, p, pairs, pools, s, src, summary, ty, x
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    init=', '.join('i32 '+str(x)for x in values)
    ir='target datalayout = "e-p:64:64-i64:64-n32:64-S128"\ntarget triple = "bpf"\n@source = constant [32 x i32] ['+init+']\n'
    ir+='define ptr @source_address() { ret ptr @source }\n'
    for name in ['masked','guarded','narrow','unbounded','negative_narrow']:
     ty='i8'if name=='narrow'else'i5'if name=='negative_narrow'else'i64';ir+='define i32 @'+name+'('+ty+' %input) {\n'
     if name in ['guarded','narrow']:ir+=' %valid = icmp ult '+ty+' %input, 32\n br i1 %valid, label %read, label %exit\nread:\n'
     if name=='masked':ir+=' %index = and i64 %input, 31\n';idx='%index'
     elif ty!='i64':ir+=' %index = sext '+ty+' %input to i64\n';idx='%index'
     else:idx='%input'
     ir+=' %p = getelementptr [32 x i32], ptr @source, i64 0, i64 '+idx+'\n %v = load i32, ptr %p, align 4\n ret i32 %v\n'
     if name in ['guarded','narrow']:ir+='exit:\n ret i32 0\n'
     ir+='}\n'
    (a.out/'source.ll').write_text(ir)
    run(['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc'])
    for src,dst in [('source','after'),('after','repeat')]:run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-constant-table-loads,verify',a.out/(src+'.bc'),'-o',a.out/(dst+'.bc')])
    run(['llvm-dis-18',a.out/'after.bc','-o',a.out/'after.ll'])
    s=(a.out/'after.ll').read_text()
    pools=[x for x in s.splitlines()if re.match('@__ebpfos_integer_constants[^ ]* =',x)]
    assert len(pools)==1 and 'constant [32 x i32]'in pools[0]and'!ebpfos.program.storage'in pools[0]
    for name in ['masked','guarded','narrow']:
     body=s.split('@'+name+'(',1)[1].split('\n}',1)[0];assert '@__ebpfos_integer_constants'in body and 'load i32'in body,name
    for name in ['unbounded','negative_narrow']:
     body=s.split('@'+name+'(',1)[1].split('\n}',1)[0];assert '@__ebpfos_integer_constants'not in body,name
    run(['llvm-dis-18',a.out/'repeat.bc','-o',a.out/'repeat.ll'])
    assert s.splitlines()[1:]==(a.out/'repeat.ll').read_text().splitlines()[1:]
    for arm in ['source','after']:
     lib=(a.out/(arm+'.so')).resolve();run(['clang-18','-target','x86_64-linux-gnu','-O2','-shared','-fPIC',a.out/(arm+'.bc'),'-o',lib]);f=ctypes.CDLL(str(lib));libs.append(f)
     for name in ['masked','guarded','narrow']:
      fn=getattr(f,name);fn.argtypes=[ctypes.c_uint8 if name=='narrow'else ctypes.c_uint64];fn.restype=ctypes.c_uint32
    for i in range(256):
     for name in ['masked','guarded','narrow']:
      expected=values[i&31]if name=='masked'else values[i]if i<32 else 0
      assert getattr(libs[0],name)(i)==getattr(libs[1],name)(i)==expected;pairs+=1
    assert 'ret ptr @source' in s.split('@source_address(',1)[1].split('}',1)[0]
    for f in libs:f.source_address.restype=ctypes.c_void_p;assert f.source_address()!=0
    summary=dict(positive_cases=3,refusal_cases=2,shared_readonly_pools=1,host_pairs=pairs,idempotent=True,source_address_preserved=True)
    (a.out/'summary.json').write_text(json.dumps(summary))
    print(json.dumps(summary))
