#!/usr/bin/env python3
"""A complete private array keeps exact loads through transparent records."""
import argparse, ctypes, json, random, re, subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(__doc__)
    for n in ['plugin','baseline','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv):
        argv=list(map(str,argv));s=subprocess.run(argv,capture_output=True,text=True)
        (a.out/(label+'.log')).write_text(s.stdout+s.stderr);commands.append(dict(label=label,argv=argv,rc=s.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2));s.check_returncode();return s.stdout
    shapes=[
        ('wrapped','{ [2 x i64] }','[2 x i64]','i64','load',True),
        ('nested','{ { [2 x i64] } }','[2 x i64]','i64','load',True),
        ('packed','<{ [2 x i64] }>','[2 x i64]','i64','load',True),
        ('byte_array','{ [2 x i8] }','[2 x i8]','i8','load',True),
        ('record_rows','{ [2 x { i64, i64 }] }','[2 x { i64, i64 }]','i64','load',True),
        ('plain','[2 x i64]','[2 x i64]','i64','load',True),
        ('neighbor','{ [2 x i64], i64 }','[2 x i64]','i64','load',False),
        ('padding','{ [2 x i8], [0 x i64] }','[2 x i8]','i8','load',False),
        ('different_view','{ [2 x i64] }','[4 x i32]','i32','load',False),
        ('partial','{ [2 x i64] }','[2 x i64]','i32','load',False),
        ('volatile','{ [2 x i64] }','[2 x i64]','i64','load volatile',False),
        ('atomic','{ [2 x i64] }','[2 x i64]','i64','load atomic',False),
        ('dynamic','{ [2 x i64] }, i64 %index','[2 x i64]','i64','load',False),
        ('multiple','{ [2 x i64] }, i64 2','[2 x i64]','i64','load',False),
        ('large','{ [33 x i64] }','[33 x i64]','i64','load',False),
        ('pointers','{ [2 x ptr] }','[2 x ptr]','ptr','load',False),
        ('address_space','{ [2 x i64] }','[2 x i64]','i64','load',False),
    ]
    ir='target triple = "bpf"\ntarget datalayout = "e-p:64:64-p1:64:64-i64:64-n32:64"\n'
    for name,alloc,array,ty,operation,yes in shapes:
        pointer='ptr addrspace(1)'if name=='address_space'else'ptr'
        # Source initialization stays in place, including an aliased output
        # cell. The transformed load must retain metadata and ordering.
        stride=16 if name=='record_rows'else 1 if ty=='i8'else 8
        stores=''
        if yes:
            for j in range(2):
                data='%a'if j==0 else'%b';value=data
                if ty!='i64':stores+=f'  %v{j} = trunc i64 {data} to {ty}\n';value=f'%v{j}'
                stores+=f'  %s{j} = getelementptr i8, ptr %values, i64 {j*stride}\n  store {ty} {value}, ptr %s{j}, align 1\n'
        at=' monotonic'if operation=='load atomic'else''
        allocation=alloc+', align 8'+(', addrspace(1)'if name=='address_space'else'')
        ir+=f'''define {ty} @{name}(i64 %index, i64 %a, i64 %b) {{
entry:
  %values = alloca {allocation}
{stores}  %cell = getelementptr {array}, {pointer} %values, i64 0, i64 %index
  %result = {operation} {ty}, {pointer} %cell{at}, align 1, !ebpfos.test.source !0
  ret {ty} %result
}}
'''
    ir+='!0 = !{!"original-selected-load"}\n';(a.out/'shapes.ll').write_text(ir)
    for arm,plugin in [('before',a.baseline),('after',a.plugin)]:
        run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-abi-debug,verify',a.out/'shapes.ll','-o',a.out/(arm+'.bc')])
        run(arm+'-ir',['llvm-dis-18',a.out/(arm+'.bc'),'-o',a.out/(arm+'.ll')])
    after=(a.out/'after.ll').read_text();before=(a.out/'before.ll').read_text()
    for name,alloc,array,ty,operation,yes in shapes:
        body=after.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert ('array.read.value'in body)==yes,(name,body)
        if yes:
            assert body.count('load ')==2 and body.count('!ebpfos.test.source')==2,(name,body)
            assert body.count('store ')==2,(name,body)
        else:assert body.count('load ')==1 and body.count('!ebpfos.test.source')==1,(name,body)
    run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-abi-debug,verify',a.out/'after.bc','-o',a.out/'twice.bc'])
    run('idempotent',['llvm-diff-18',a.out/'after.bc',a.out/'twice.bc'])
    for name,_,_,_,_,yes in shapes:
        body=before.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert ('array.read.value'in body)==(name=='plain')
    # Extract only defined source cases for host execution; rejected shapes
    # remain compile-only controls and supply no out-of-bounds experiment.
    libraries=[]
    names=[n for n,*_,yes in shapes if yes]
    for arm in ['before','after']:
        run(arm+'-defined',['llvm-extract-18',*[f'--func={n}'for n in names],a.out/(arm+'.bc'),'-o',a.out/(arm+'-defined.bc')])
        text=run(arm+'-host-ir',['llvm-dis-18',a.out/(arm+'-defined.bc'),'-o','-'])
        text=re.sub(r'target datalayout = .*\n','',text).replace('target triple = "bpf"','target triple = "x86_64-pc-linux-gnu"')
        (a.out/(arm+'-host.ll')).write_text(text)
        run(arm+'-library',['clang-18','-O0','-shared','-fPIC',a.out/(arm+'-host.ll'),'-o',a.out/(arm+'.so')])
        lib=ctypes.CDLL(str((a.out/(arm+'.so')).resolve()))
        for n in names:getattr(lib,n).argtypes=[ctypes.c_uint64]*3;getattr(lib,n).restype=ctypes.c_uint8 if n=='byte_array'else ctypes.c_uint64
        libraries.append(lib)
    rng=random.Random(41971);count=0
    for n in names:
        stride=16 if n=='record_rows'else 1 if n=='byte_array'else 8
        indices=[0,1]
        if stride>1:indices += [1<<(64-(stride.bit_length()-1)),(1<<(64-(stride.bit_length()-1)))+1,(1<<64)-2*(1<<(64-(stride.bit_length()-1))),(1<<64)-2*(1<<(64-(stride.bit_length()-1)))+1]
        for _ in range(64):
            x,y=rng.getrandbits(64),rng.getrandbits(64)
            for i in indices:
                values=[getattr(lib,n)(i,x,y)for lib in libraries]
                expected=[x,y][i%2] & (255 if n=='byte_array'else (1<<64)-1)
                assert values==[expected,expected],(n,i,values,expected);count+=1
    (a.out/'native-shapes.ll').write_text(ir.replace('target triple = "bpf"','target triple = "x86_64-pc-linux-gnu"'))
    run('native-before',['opt-18','-passes=verify',a.out/'native-shapes.ll','-o',a.out/'native-before.bc'])
    run('native-after',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-abi-debug,verify',a.out/'native-shapes.ll','-o',a.out/'native-after.bc'])
    run('native-unchanged',['llvm-diff-18',a.out/'native-before.bc',a.out/'native-after.bc'])
    summary=dict(native_unchanged=True,controls=len(shapes),positive=6,excluded=11,host_pairs=count,idempotent=True,metadata_preserved=True,source_stores_preserved=True)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2));print(summary)
if __name__=='__main__':main()
