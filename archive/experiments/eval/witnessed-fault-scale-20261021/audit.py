#!/usr/bin/env python3
"""Read actual stock-JIT transfers; do not construct or modify executable code."""
import csv,gzip,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command
def audit(raw):
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));w=raw/'work';out=raw/'jit-readback';out.mkdir(exist_ok=True);rows=[]
 def transfers(caller,source,label):
  code=gzip.decompress((guest/(name+'-'+caller['index']+'.jit.gz')).read_bytes());binary=w/(label+'.bin');binary.write_bytes(code);obj=w/(label+'.elf')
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
  return calls
 for fixture,function in plan['functions'].items():
  native=command(out,['llvm-readelf-18','--relocs',w/fixture/'native.o'],fixture+'-native-relocations').decode()
  if function not in native or '__fentry__'in native:raise ValueError('native source call absent or profiling inherited')
  for copy in [1,2]:
   overrides=json.loads(gzip.decompress((raw/'copy-overrides.json.gz').read_bytes()))if(raw/'copy-overrides.json.gz').exists()else{}
   guest=raw/overrides.get(str(copy),f'copy-{copy}')
   rc=guest/(fixture+'-control.rc.gz')
   if not rc.exists()or gzip.decompress(rc.read_bytes()).strip()!=b'0':continue
   functions=list(csv.DictReader(gzip.open(guest/(fixture+'-functions.csv.gz'),'rt')))
   for arm in [f'{variant}-w{worker}'for worker in range(plan['max_workers'])for variant in ['compiled-a','compiled-b','compiled-c']]:
    name=fixture+'-'+arm;group=[r for r in functions if r['arm']==name];caller=next(r for r in group if r['function']=='wk_cost_0');source=next(r for r in group if r['function']==function);label=f'{fixture}-{copy}-{arm}'
    entry_calls=transfers(caller,source,label)
    wrapper=source;implementation=next((r for r in group if r['function']==function+'.implementation'),None)
    if implementation is not None:source=implementation;calls=transfers(wrapper,source,label+'-implementation')
    else:calls=entry_calls
    rows.append(dict(fixture=fixture,function=function,copy=copy,arm=arm,source_calls=len(calls),caller_jit_bytes=caller['jit_bytes'],source_jit_bytes=source['jit_bytes'],copied_bytes_equal=True))
    if implementation is not None:rows[-1].update(ABI_wrapper_calls=len(entry_calls),ABI_wrapper_jit_bytes=wrapper['jit_bytes'],source_function=source['function'])
 (raw/'calls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));return rows
