#!/usr/bin/env python3
"""Upper-bound unrolling and complete allocation diagnostic logs."""
import argparse,gzip,json,tarfile
from pathlib import Path
from run import ROOT,HERE,wk

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();work=out/'work';compiler=a.compiler.resolve()
    def invoke(argv,name):
        rc,s=wk.invoke(argv,out/(name+'.gz'),timeout=600)
        if rc:raise RuntimeError(name+': '+s[-2000:])
        return s
    for name in ['final-control.py','load.cpp','extract.py']:
        wk.packed(out/(name+'.final-control.gz'),(HERE/name).read_bytes())
    rows=json.loads(gzip.decompress((out/'rows-final.json.gz').read_bytes()))
    root='__zone_watermark_ok';label='upperbound-unroll';folder=work/(root+'-'+label);folder.mkdir()
    typed=folder/'unroll.bc'
    invoke(['opt-18','-passes=function(loop-unroll<upperbound;full-unroll-max=16;no-partial;no-runtime;no-peeling>),verify',
        '-unroll-threshold=10000',work/root/'types.bc','-o',typed],'zone-upperbound-unroll')
    invoke([work/'boundaries-final',typed],root+'-'+label+'-lowered-boundaries')
    invoke(['llvm-dis-18',typed,'-o','-'],root+'-'+label+'-ir')
    invoke([compiler/'driver','--input',typed,'--entry',root,'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'],root+'-'+label+'-driver')
    invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',folder/'driver.bc','-o',folder/'load.o'],root+'-'+label+'-codegen')
    invoke(['llvm-objdump-18','-dr',folder/'load.o'],root+'-'+label+'-disassembly')
    invoke(['llvm-readobj-18','--stack-sizes',folder/'load.o'],root+'-'+label+'-stack')
    index=len(rows);wk.packed(out/'load-objects'/(str(index)+'.o.gz'),(folder/'load.o').read_bytes())
    measured=wk.guest(work,out,[index],'core-loop-upperbound',1)[index]
    measured.pop('verifier_log');measured.pop('libbpf_log')
    rows.append(dict(id=index,function=root,variant=label,body_slots=wk.instruction_count(folder/'load.o',root),**measured))
    wk.packed(out/'rows-final.json.gz',json.dumps(rows,indent=2).encode())
    diagnostic=work/'large-logs';diagnostic.mkdir()
    invoke(['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
        HERE / 'load.cpp',wk.CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',diagnostic/'loader'],'large-log-loader-build')
    wk.packed(out/'large-log-loader.gz',(diagnostic/'loader').read_bytes())
    measured=wk.guest(diagnostic,out,[4,8,index],'core-loop-large-logs',1)
    for r in measured.values():r.pop('verifier_log');r.pop('libbpf_log')
    wk.packed(out/'large-log-rows.json.gz',json.dumps(measured,indent=2).encode())
    with tarfile.open(out/'derived-work-last.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
    print(json.dumps(measured,indent=2))

if __name__=='__main__':main()
