#!/usr/bin/env python3
"""Extract actual registration, context and original-body KVM observations."""
import csv,gzip,json,re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/'results/u-buffer-registration-20261013'
def read(name):return gzip.open(RAW/name,'rt').read()
rows=[]
for label,context in [('same-base-before','syscall'),('final-buffer-context','syscall'),('final-buffer-context','raw')]:
 records=read(label+'-'+context+'.records.gz')
 result=[line for line in records.splitlines() if line.startswith('RESULT,')]
 assert len(result)==12,(label,len(result))
 for line in result:
  _,_,name,load,run,value,passed=line.split(',')
  if label=='final-buffer-context':assert passed=='1',line
  else:assert int(load)!=0,line
  log=read(label+'-'+context+'-'+name+'.verifier.gz')
  if context=='raw':assert 'calling kernel function' in log and 'is not allowed' in log
  rows.append(dict(kind='service_context',case=name,arm=label,context=context,
   result='admit_execute' if int(load)==0 else 'reject',load_rc=load,run_rc=run,value=value))
for label,name in [('same-base-before','dmesg'),('registration-boot','dmesg')]:
 log=read(label+'-'+name+'.gz')
 for function in ['buffer_mov_register','rdmsr_register','wrmsr_register','window_register']:
  matches=re.findall(r'initcall ([^\n]*'+function+r'[^\n]*) returned (-?\d+) after (\d+) usecs',log)
  assert len(matches)==1,(label,function,matches)
  _,rc,micros=matches[0]
  rows.append(dict(kind='initcall',case=function,arm=label,load_rc=rc,microseconds=micros))
for arm in ['before','after']:
 for name in ['pci_biosrom_size','romsignature','copy_uabi_from_kernel_to_xstate']:
  label='final-'+arm+'-originals-'+name
  receipt=json.loads(read(label+'.json.gz'));assert not receipt['verifier_log_full']
  verifier=read(label+'.verifier.gz');opening=read(label+'.load.log.gz')
  reason=next((line for line in verifier.splitlines() if 'infinite loop detected' in line),'')
  if receipt['stage']=='open':reason=next((line for line in opening.splitlines() if 'failed to find BTF' in line),'')
  processed=re.findall(r'processed (\d+) insns',verifier)
  rows.append(dict(kind='original_scope',case=name,arm=arm,result='admit' if receipt['rc']==0 else 'unmeasured' if receipt['stage']=='open' else 'reject',
   load_rc=receipt['rc'],stage=receipt['stage'],slots=receipt['load_instructions'],processed=processed[-1] if processed else '',reason=reason))
columns=['kind','case','arm','context','result','load_rc','run_rc','value','microseconds','stage','slots','processed','reason']
target=ROOT/'experiments/u-imports/buffer-registration-20261013.csv'
with target.open('w',newline='') as stream:
 writer=csv.DictWriter(stream,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert target.stat().st_size<1_000_000
print('EXTRACT',len(rows),target.stat().st_size)
