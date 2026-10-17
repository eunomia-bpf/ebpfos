#!/usr/bin/env python3
"""Alternate group-order precedence within trials of retained stock programs."""
import argparse
import gzip
import importlib.util
import json
import re
import subprocess
import tarfile
from pathlib import Path
from extract import extract
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());HERE=Path(__file__).resolve().parent
SHAPES=['first4', 'last4', 'first16', 'last16'];QUANTA=[4, 4, 16, 16];STEPS=[64, 64, 16, 16]
spec=importlib.util.spec_from_file_location('wk_transport',ROOT/'experiments/wk-whole-kernel/run.py')
wk=importlib.util.module_from_spec(spec);spec.loader.exec_module(wk)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--resume-after-btf',action='store_true');args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=args.resume_after_btf);work=out/'work';work.mkdir(exist_ok=args.resume_after_btf)
    def invoke(argv,name):
        rc,raw=wk.invoke(argv,out/(name+'.gz'))
        if rc:raise RuntimeError(raw)
        return raw
    for name in ['shared.h','globals.bpf.c','bodies.c','entries.c','bench.cpp','run.py','extract.py','btf-functions.cpp','compare-code.py','empty.bpf.c','timings.py']:
        wk.packed(out/(name+'.gz'),(HERE/name).read_bytes())
    if not args.resume_after_btf:
        invoke(['clang-18','--version'],'compiler')
        modules=[];objects=[]
        module=work/'bodies.bc';modules.append(module)
        body_flags=['-DSTYLE=0','-DPREFIX=inline_']
        invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-emit-llvm',*body_flags,'-c',HERE / 'bodies.c','-o',module],'bodies-build')
        obj=work/'bodies.native.o';objects.append(obj)
        invoke(['clang-18','-O2','-g','-DNATIVE','-Ddata=native_data',*body_flags,'-c',HERE / 'bodies.c','-o',obj],'bodies-native-build')
        for shape,q,steps in zip(SHAPES,QUANTA,STEPS):
            flags=['-fno-strict-overflow','-fno-jump-tables',f'-DQUANTUM={q}',f'-DSTEPS={steps}',f'-DPOINTER_LAST={int(shape.startswith("last"))}','-DPREFIX=inline_',f'-DENTRY={shape}_entry',f'-DRECORD_NAME={shape}_record',f'-DSTEP_NAME={shape}_step']
            module=work/(shape+'.bc');modules.append(module)
            invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-emit-llvm',*flags,'-c',HERE / 'entries.c','-o',module],shape+'-build')
            invoke(['llvm-dis-18',module,'-o','-'],shape+'-optimized-ir')
            invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',module,'-o',work/(shape+'.o')],shape+'-codegen')
            invoke(['llvm-objdump-18','-dr',work/(shape+'.o')],shape+'-disassembly')
            obj=work/(shape+'.native.o');objects.append(obj)
            invoke(['clang-18','-O2','-g','-DNATIVE','-Ddata=native_data',*flags,'-c',HERE / 'entries.c','-o',obj],shape+'-native-build')
        module=work/'empty.bc';modules.append(module)
        invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-emit-llvm','-c',HERE / 'empty.bpf.c','-o',module],'empty-build')
        module=work/'globals.bc';modules.append(module)
        invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-emit-llvm','-c',HERE / 'globals.bpf.c','-o',module],'globals-build')
        invoke(['llvm-link-18',*modules,'-o',work/'combined.bc'],'link')
        invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',work/'combined.bc','-o',work/'work.o'],'bpf-build')
        invoke(['llvm-objdump-18','-dr',work/'work.o'],'bpf-disassembly')
        invoke(['llvm-readobj-18','--stack-sizes',work/'work.o'],'stack-sizes')
        invoke(['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'bench.cpp',*objects,wk.CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'loader'],'harness-build')
    invoke(['clang++-18','-O2','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'btf-functions.cpp',wk.CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'btf-functions'],'btf-reader-build')
    rc,btf=wk.invoke([work/'btf-functions',work/'work.o'],out/'btf-reader-output.gz')
    if rc:raise RuntimeError(btf)
    # Command headers are diagnostics, not BTF data.
    wk.packed(out/'btf-functions.csv.gz',btf.encode())
    symbols=invoke(['nm','-S','--defined-only','--radix=d',work/'loader'],'native-symbols')
    for line in symbols.splitlines():
        parts=line.split()
        if len(parts)==4 and re.fullmatch(r'((?:(?:first|last)(?:1|4|16|40))_(?:entry|step|record)|inline_rec[0-7])',parts[3]):
            invoke(['objdump','-d','--disassemble='+parts[3],work/'loader'],'native-'+parts[3])
    wk.packed(out/'loader.gz',(work/'loader').read_bytes());wk.packed(out/'load-objects/0.o.gz',(work/'work.o').read_bytes())
    (out/'kvm').mkdir();records=wk.guest(work,out,[0],'bpf-private-continuation-interleaved-groups',1)
    with tarfile.open(out/'kvm/bpf-private-continuation-interleaved-groups.tar.gz') as archive:
        files={m.name.removeprefix('./'):archive.extractfile(m).read() for m in archive if m.isfile()}
    wk.packed(out/'checks.txt.gz',files['0.libbpf'])
    report=dict(record=records.get(0),verification={},jit={})
    for load in range(8):
        for shape in [*SHAPES,'empty']:
            key=f'load{load}-{shape}';guest_key=f'0.load{load}.{shape}'
            log=files[guest_key+'.verifier'].decode();wk.packed(out/(key+'-verifier.gz'),log.encode())
            stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log)
            report['verification'][key]=[dict(zip(['processed','limit','max_states_per_insn','total_states','peak_states','mark_read'],map(int,v))) for v in stats]
            if guest_key+'.meta.json' not in files:continue
            meta=json.loads(files[guest_key+'.meta.json']);report['jit'][key]=meta
            for fn in meta['functions']:
                file=work/(key+'-f'+str(fn['index'])+'.bin');file.write_bytes(files[guest_key+f'.f{fn["index"]}.bin'])
                invoke(['objdump','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+str(fn['address']),file],key+'-f'+str(fn['index'])+'-jit-disassembly')
    serial=gzip.decompress((out/'kvm/bpf-private-continuation-interleaved-groups.serial.gz').read_bytes()).decode()
    report['guest']=re.findall(r'Linux \([^)]*\) [^\r\n]+',serial)
    wk.packed(out/'results.json.gz',json.dumps(report,indent=2).encode())
    with tarfile.open(out/'derived-work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
    if not report['record'] or report['record']['rc']!=0:raise RuntimeError('guest comparison failed; retained raw')
    extract(out,None)

if __name__=='__main__':main()
