#!/usr/bin/env python3
"""Read actual stock JIT bytes; no execution model or extra KVM boot."""
import csv,gzip,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def audit(raw):
 w=raw/'work/decoded-jit';w.mkdir();records=[]
 for boot in ['compiled-1','compiled-2']:
  folder=raw/boot;rows=table(folder/'functions.csv.gz')
  for arm in ['base','unchanged','proposal']:
   for kind,caller_name,callee_name in [('base','wk_crc_price_entry','rt_crc_apply'),('extension'if arm!='base'else'base','rt_crc_apply','crc32_le')]:
    label=arm+'-'+kind;functions=[r for r in rows if r['label']==label];caller=next(r for r in functions if r['function']==caller_name);callee=next(r for r in functions if r['function']==callee_name);stem=boot+'-'+label+'-'+caller_name;binary=w/(stem+'.jit');binary.write_bytes(gzip.decompress((folder/(label+'-'+caller['index']+'.jit.gz')).read_bytes()))
    command(raw,['objcopy','-I','binary','-O','elf64-x86-64','-B','i386:x86-64','--rename-section','.data=.text,alloc,load,readonly,code,contents',binary,w/(stem+'.o')],stem+'-elf')
    text=command(raw,['llvm-objdump-18','-d','--no-show-raw-insn',w/(stem+'.o')],stem+'-disassembly').decode();calls=[]
    for line in text.splitlines():
     match=re.search(r'^\s*([0-9a-f]+):\s+callq?\s+(0x[0-9a-f]+)',line)
     if match:
      target=(int(match[2],16)+int(caller['address']))&((1<<64)-1)
      if int(callee['address'])<=target<int(callee['address'])+int(callee['jit_bytes']):calls.append(int(match[1],16))
    records.append(dict(boot=boot,phase=arm,caller=caller_name,callee=callee_name,retained_direct_calls=len(calls),offsets=calls))
    if not calls:raise ValueError(stem+' has no retained direct call to '+callee_name)
 for variant in ['original','proposal']:
  for part,name in [('driver','wk_crc_native_apply_'+variant),('component','crc32_le'if variant=='original'else'wk_crc_candidate')]:
   text=gzip.decompress((raw/f'native-{part}-{variant}-relocations.log.gz').read_bytes()).decode();count=sum(name in line for line in text.splitlines()[1:]);records.append(dict(boot='host-native-object',phase=variant,caller=part,callee=name,retained_direct_calls=count))
   if not count:raise ValueError('Native source call disappeared: '+name)
 (raw/'call-readback.json.gz').write_bytes(gzip.compress(json.dumps(records,indent=2).encode()));return records
