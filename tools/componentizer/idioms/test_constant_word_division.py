#!/usr/bin/env python3
"""Exact constant quotients, refusal controls and emitted BPF readback."""
import argparse,ctypes,json,random,re,subprocess
from pathlib import Path
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    source='target triple = "bpf"\n'
    divisors=list(range(1,256))+[65535,65536,65537,0x7fffffff,0x80000000,0xfffffffd,0xfffffffe,0xffffffff]
    for divisor in divisors:
        source+=f'define i32 @d{divisor}(i32 %x) {{ %q = udiv i32 %x, {divisor}\nret i32 %q }}\n'
    source+='''define i32 @zero(i32 %x) { %q = udiv i32 %x, 0
ret i32 %q }
define i32 @variable(i32 %x, i32 %d) { %q = udiv i32 %x, %d
ret i32 %q }
define i32 @signed(i32 %x) { %q = sdiv i32 %x, 10
ret i32 %q }
define i32 @remainder(i32 %x) { %q = urem i32 %x, 10
ret i32 %q }
define i64 @wide(i64 %x) { %q = udiv i64 %x, 10
ret i64 %q }
'''
    (a.out/'source.ll').write_text(source)
    commands=[]
    def run(args):
        args=list(map(str,args));q=subprocess.run(args,capture_output=True)
        commands.append(dict(argv=args,rc=q.returncode,stderr=q.stderr.decode(errors='replace')))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');q.check_returncode();return q.stdout.decode()
    run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',a.out/'source.ll','-o',a.out/'after.bc'])
    ir=run(['llvm-dis-18',a.out/'after.bc','-o','-']);(a.out/'after.ll').write_text(ir)
    assert not re.search(r'udiv i32 %x, 10\b',ir)
    assert re.search(r'udiv i32 %x, 7\b',ir), 'add-correction case must retain existing lowering'
    assert re.search(r'udiv i32 %x, 8\b',ir), 'power of two must retain existing lowering'
    for name,operation in [('zero','udiv i32 %x, 0'),('variable','udiv i32 %x, %d'),('signed','sdiv i32 %x, 10'),('remainder','urem i32 %x, 10'),('wide','udiv i64 %x, 10')]:
        assert operation in ir,name
    run(['clang-18','-target','x86_64-linux-gnu','-shared','-O2','-fPIC',a.out/'after.bc','-o',a.out/'after.so'])
    library=ctypes.CDLL(str((a.out/'after.so').resolve()))
    rng=random.Random(0x646976);values=list(range(65536))+[rng.getrandbits(32) for _ in range(2048)]
    values+=[0xffffffff,0xfffffffe,0x80000000,0x7fffffff]
    cases=0
    for divisor in divisors:
        fn=getattr(library,'d'+str(divisor));fn.argtypes=[ctypes.c_uint32];fn.restype=ctypes.c_uint32
        # Exhaust the short-word range for the representative reciprocal
        # shapes, and retain full-word edge/random checks for every divisor.
        selected=values if divisor in [3,5,6,7,10,14,31,255,0xffffffff] else values[65536:]+[0,1,divisor-1,divisor,min(0xffffffff,divisor+1)]
        for value in selected:assert fn(value)==value//divisor,(divisor,value,fn(value));cases+=1
    # Keep only the non-add constant control for ordinary BPF code generation;
    # the signed/wide source controls retain their existing target limits.
    run(['llvm-extract-18','--func=d10',a.out/'after.bc','-o',a.out/'ten.bc'])
    run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',a.out/'ten.bc','-o',a.out/'ten.o'])
    code=run(['llvm-objdump-18','-d',a.out/'ten.o']);(a.out/'ten.asm').write_text(code)
    assert '/=' not in code and '*=' in code and '>>=' in code
    changed=len(re.findall(r'mul i64',ir))
    (a.out/'summary.json').write_text(json.dumps(dict(cases=cases,differences=0,divisors=len(divisors),lowered=changed,unchanged_controls=5,bpf_divides_for_ten=0))+'\n')
    print('exact quotients',cases,'divisors',len(divisors),'lowered',changed,'controls5; no BPF DIV for /10')
if __name__=='__main__':main()
