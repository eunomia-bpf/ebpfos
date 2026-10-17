#!/usr/bin/env python3
"""Describe retained stock-JIT code, without assigning instruction costs."""
from pathlib import Path
import argparse,csv,gzip,re,subprocess
HERE=Path(__file__).resolve().parent

def rows(p):return list(csv.DictReader(p.open()))
def shape(raw,code,label):
 scratch=raw/'work'/('audit-'+label+'.bin');scratch.write_bytes(code)
 text=subprocess.check_output(['objdump','-D','-w','-b','binary','-m','i386:x86-64',str(scratch)],text=True)
 (raw/(label+'-audit.log.gz')).write_bytes(gzip.compress(text.encode()))
 instructions=[]
 for line in text.splitlines():
  m=re.match(r'^\s*[0-9a-f]+:\s+(?:[0-9a-f]{2} )+\s*\t(.+)$',line)
  if m:instructions.append(m[1].strip())
 assert instructions,(label,text)
 pushes=[i.split()[-1] for i in instructions if i.startswith('push')]
 return dict(machine_bytes=len(code),machine_instructions=len(instructions),conditional_branches=sum(i.startswith('j') and not i.startswith('jmp') for i in instructions),call_instructions=sum(i.startswith('call') for i in instructions),pushed_registers=';'.join(pushes),explicit_stack_memory_operands=sum(bool(re.search(r'\([^)]*%(?:rbp|rsp)[^)]*\)',i)) for i in instructions))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--compiled',default='10-compiled');p.add_argument('--paired',default='14-paired-compiled');a=p.parse_args();data=[]
 for r in rows(HERE/'admission.csv'):
  if r['arm']!='compiled':continue
  label=r['id']+'-'+r['copy'];blob=gzip.decompress((a.raw/a.compiled/(label+'-jit.bin.gz')).read_bytes());n=int(r['body_bytes']);assert len(blob)==int(r['jit_bytes']) and len(blob)-n==47
  data.append(dict(id=r['id'],variant='baseline',copy=r['copy'],role='body',**shape(a.raw,blob[-n:],label)))
 for r in rows(HERE/'changes-admission.csv'):
  label=r['id']+'-'+r['variant']+'-'+r['copy'];blob=gzip.decompress((a.raw/a.paired/(label+'-jit.bin.gz')).read_bytes());assert r['base_index']=='1' and r['opt_index']=='2'
  start=int(r['root_bytes']);base=int(r['base_bytes']);opt=int(r['opt_bytes']);assert start+base+opt==len(blob)==int(r['jit_bytes'])
  for role,n in [('base',base),('opt',opt)]:
   data.append(dict(id=r['id'],variant=r['variant'],copy=r['copy'],role=role,**shape(a.raw,blob[start:start+n],label+'-'+role)));start+=n
 with (HERE/'code-shape.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 print('Retained JIT bodies described:',len(data))
if __name__=='__main__':main()
