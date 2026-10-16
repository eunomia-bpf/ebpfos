#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import csv,zipfile,gzip,subprocess,json,re
import argparse
parser=argparse.ArgumentParser(description="Scoped codegen replay of only census-touched original bodies; no verifier batch")
for flag in ('work','census','source-index','sources','prepare','before-plugin','after-plugin'):
 parser.add_argument('--'+flag,type=Path,required=True)
a=parser.parse_args();w=a.work.resolve();p=w/'scheduler';p.mkdir(parents=True,exist_ok=True)
names={r['function'] for r in csv.DictReader(a.census.open())}
rows=[r for r in csv.DictReader(a.source_index.open()) if r['function'] in names and r['status']=='retained'];results=[];commands=[]
def run(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(p/(label+'.log')).write_text(q.stdout+q.stderr);q.check_returncode();return q.stdout
with zipfile.ZipFile(a.sources) as z:
 for r in rows:
  n=r['function'];source=p/(n+'-full.bc');source.write_bytes(gzip.decompress(z.read(r['member'])))
  run(n+'-extract',['llvm-extract-18','--func='+n,source,'-o',p/(n+'-root.bc')]);source.unlink()
  out=run(n+'-prepare',[a.prepare,p/(n+'-root.bc'),p/(n+'-input.bc'),'-','restore']);sites=int(re.search(r'tzcnt_sites=(\d+)',out)[1]);record=dict(function=n,sites=sites,previously_admitted=r['own_body_admitted']);blobs=[]
  for arm in ['before','after']:
   prefix=n+'-'+arm
   run(prefix+'-lower',['opt-18','-load-pass-plugin='+str((a.before_plugin if arm=='before' else a.after_plugin).resolve()),'-passes=ebpfos-lower-cttz,verify',p/(n+'-input.bc'),'-o',p/(prefix+'.bc')])
   run(prefix+'-elf',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',p/(prefix+'.bc'),'-o',p/(prefix+'.o')])
   dis=run(prefix+'-code',['llvm-objdump-18','-d',p/(prefix+'.o')]);inst=[x for x in dis.splitlines() if re.match(r'^\s*\d+:',x)];record[arm+'_instructions']=len(inst);record[arm+'_slots']=sum((len(re.match(r'^\s*\d+:\s+((?:[0-9a-f]{2} )+)',x)[1].split())+7)//8 for x in inst)
   # Compare emitted code only; metadata and relocation symbol tables are not instructions.
   run(prefix+'-text',['llvm-objcopy-18','--dump-section','.text='+str(p/(prefix+'.text')),p/(prefix+'.o')]);blobs.append((p/(prefix+'.text')).read_bytes())
  record['identical_text']=blobs[0]==blobs[1];results.append(record)
(w/'replay-commands.json').write_text(json.dumps(commands,indent=2))
with (w/'scheduler.csv').open('w') as f:
 writer=csv.DictWriter(f,fieldnames=results[0].keys());writer.writeheader();writer.writerows(results)
print(json.dumps(dict(functions=len(results),sites=sum(x['sites'] for x in results),smaller=sum(x['after_slots']<x['before_slots'] for x in results),larger=sum(x['after_slots']>x['before_slots'] for x in results),saved_slots=sum(x['before_slots']-x['after_slots'] for x in results))))
print('\n'.join(str(x) for x in results if not x['identical_text']))
