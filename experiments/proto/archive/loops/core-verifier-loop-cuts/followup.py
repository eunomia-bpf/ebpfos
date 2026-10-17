#!/usr/bin/env python3
"""Retain first loads; load the actual allocation callee and outlined blocks."""
import argparse,csv,gzip,json,tarfile
from pathlib import Path
from run import ROOT,HERE,wk

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();work=out/'work';compiler=a.compiler.resolve()
    def invoke(argv,name):
        rc,s=wk.invoke(argv,out/(name+'.gz'),timeout=600)
        if rc:raise RuntimeError(name+': '+s[-2000:])
        return s
    for name in ['followup.py','boundaries.cpp','extract.py']:
        wk.packed(out/(name+'.followup.gz'),(HERE/name).read_bytes())
    invoke(['clang++-18','-O2',*wk.flags('core irreader bitwriter transformutils analysis scalaropts'),'-std=c++17',HERE / 'boundaries.cpp','-o',work/'boundaries-final'],'boundaries-final-build')
    invoke([work/'boundaries-final',wk.CANONICAL/'linked-ir.bc',work/'core-names'],'canonical-core-boundaries')
    rows=json.loads(gzip.decompress((out/'rows.json.gz').read_bytes()));ids=[]
    def add(root,label,typed):
        folder=work/(root+'-'+label);folder.mkdir()
        invoke([work/'boundaries-final',typed],root+'-'+label+'-lowered-boundaries')
        invoke(['llvm-dis-18',typed,'-o','-'],root+'-'+label+'-ir')
        invoke([compiler/'driver','--input',typed,'--entry',root,'--btf',wk.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'],root+'-'+label+'-driver')
        invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',folder/'driver.bc','-o',folder/'load.o'],root+'-'+label+'-codegen')
        invoke(['llvm-objdump-18','-dr',folder/'load.o'],root+'-'+label+'-disassembly')
        invoke(['llvm-readobj-18','--stack-sizes',folder/'load.o'],root+'-'+label+'-stack')
        index=len(rows);ids.append(index)
        wk.packed(out/'load-objects'/(str(index)+'.o.gz'),(folder/'load.o').read_bytes())
        rows.append(dict(id=index,function=root,variant=label,body_slots=wk.instruction_count(folder/'load.o',root)))
    for variant in ['original','cuts']:
        typed=work/('pgdat-'+variant+'.bc')
        zone=work/'__zone_watermark_ok'/'types.bc' if variant=='original' else work/'__zone_watermark_ok-cuts'/'cuts.bc'
        invoke(['llvm-link-18',work/'pgdat_balanced'/'types.bc',zone,'-o',typed],'pgdat-'+variant+'-real-callee-link')
        add('pgdat_balanced',variant+'-real-callee',typed)
    for root in ['__zone_watermark_ok','xas_find_marked']:
        text=gzip.decompress((out/(root+'-cuts.gz')).read_bytes()).decode().split('\n',1)[1]
        for r in csv.DictReader(text.splitlines()):add(r['helper'],root+'-block'+r['block'],work/(root+'-cuts')/'cuts.bc')
    for variant in ['original','cuts']:
        source=work/'__zone_watermark_ok'/'types.bc' if variant=='original' else work/'__zone_watermark_ok-cuts'/'cuts.bc'
        typed=work/('zone-'+variant+'-unroll.bc')
        invoke(['opt-18','-passes=function(loop-simplify,lcssa,loop-unroll-full),verify',source,'-o',typed],'zone-'+variant+'-unroll')
        add('__zone_watermark_ok',variant+'-unroll',typed)
    measured=wk.guest(work,out,ids,'core-loop-followup',1)
    for row in rows:
        if row['id'] not in measured:continue
        value=measured[row['id']];value.pop('verifier_log');value.pop('libbpf_log');row.update(value)
    wk.packed(out/'rows-final.json.gz',json.dumps(rows,indent=2).encode())
    with tarfile.open(out/'derived-work-final.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
    print(json.dumps(rows[8:],indent=2))

if __name__=='__main__':main()
