#!/usr/bin/env python3
"""Decode copied stock-JIT bytes for the programs used in the timed guests."""
import csv,gzip,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed
def audit(raw):
 w=raw/'work';out=raw/'jit-readback';out.mkdir();rows=[];function=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes())).get('function','tnum_step')
 native=command(out,['llvm-readelf-18','--relocs',w/'native.o'],'native-relocations').decode()
 if function not in native or '__fentry__'in native:raise ValueError('native source call absent or profiling inherited')
 for copy in [1,2]:
  guest=raw/('copy-'+str(copy));functions=list(csv.DictReader(gzip.open(guest/'functions.csv.gz','rt')))
  for arm in ['older','older-copy','latest']:
   group=[r for r in functions if r['arm']==arm];caller=next(r for r in group if r['function']=='wk_cost_0');source=next(r for r in group if r['function']==function);label=str(copy)+'-'+arm
   code=gzip.decompress((guest/(arm+'-'+caller['index']+'.jit.gz')).read_bytes());binary=w/(label+'.bin');binary.write_bytes(code);obj=w/(label+'.o')
   command(out,['objcopy','-I','binary','-O','elf64-x86-64','-B','i386:x86-64','--rename-section','.data=.text,alloc,load,readonly,code,contents',binary,obj],label+'-elf')
   sections=json.loads(command(out,['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',obj],label+'-readback'))[0]['Sections'];copied=bytes(next(r['Section']['SectionData']['Bytes']for r in sections if r['Section']['Name']['Name']=='.text'))
   if copied!=code:raise ValueError('copied stock-JIT bytes changed')
   text=command(out,['llvm-objdump-18','-d','--no-show-raw-insn',obj],label+'-disassembly').decode();calls=[]
   for line in text.splitlines():
    match=re.search(r'^\s*([0-9a-f]+):\s+callq?\s+(0x[0-9a-f]+)',line)
    if match:
     target=(int(match[2],16)+int(caller['address']))&((1<<64)-1)
     if int(source['address'])<=target<int(source['address'])+int(source['jit_bytes']):calls.append(int(match[1],16))
   if not calls:raise ValueError('actual source call absent from '+label)
   rows.append(dict(copy=copy,arm=arm,source_calls=len(calls),caller_jit_bytes=caller['jit_bytes'],source_jit_bytes=source['jit_bytes'],copied_bytes_equal=True))
 packed(raw/'calls.json.gz',json.dumps(rows).encode());packed(raw/'executed-audit.py.gz',Path(__file__).read_bytes());return rows
