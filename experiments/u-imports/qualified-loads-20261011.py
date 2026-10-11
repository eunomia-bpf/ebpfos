#!/usr/bin/env python3
"""Focused qualification controls; no whole-image compiler or admission run."""
import csv,gzip,hashlib,importlib.util,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-qualified-loads'
RAW=ROOT/'results/u-qualified-loads-20261011'
PREFIX=ROOT/'experiments/u-imports/qualified-loads-20261011'
def write(name,rows):
 path=Path(str(PREFIX)+('-identities.csv' if name.endswith('-identities') else '-verdicts.csv'))
 previous=[]
 if path.exists():
  with path.open() as f:previous=[r for r in csv.DictReader(f) if r['arm']!=rows[0]['arm']]
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(previous+rows)
def main():
 arm=sys.argv[1];RAW.mkdir(parents=True,exist_ok=True)
 spec=importlib.util.spec_from_file_location('qualified_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
 h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);h.BUILD=BUILD;h.RAW=RAW
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if arm=='stock' else ROOT/'.build/u-percpu-symbols/kernel/arch/x86/boot/bzImage'
 h.packed(RAW/(arm+'-source.cpp.gz'),(ROOT/'tests/typed-kernel-memory/qualified_loads.cpp').read_bytes())
 h.packed(RAW/(arm+'-control.gz'),(BUILD/'control').read_bytes())
 outputs=h.guest(arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n/control '+('symbols' if arm=='product' else 'component' if arm in ('final','complete') else 'before' if arm=='before' else 'stock')+' > cases.txt 2>&1\necho $? > cases.rc',[(BUILD/'control','control')])
 print(outputs.get('cases.txt',b'').decode(),flush=True)
 rows=[]
 for name,qualifier,admitted,error in re.findall(r'QUALIFIED case=(\S+) qualification=(\S+) admitted=(\d+) errno=(\d+)',outputs['cases.txt'].decode()):
  log=outputs[name+'.verifier'].decode()
  message='; '.join(l for l in log.splitlines() if any(x in l for x in ['processed ','invalid ','access user','access percpu','expected=','Caller passes','only read','safe for any','destination is not writable','incompatible address space']))
  rows.append(dict(arm=arm,case=name,qualification=qualifier,admitted=int(admitted),errno=int(error),executed=0,message=message,raw=str(RAW.relative_to(ROOT))+'/'+arm+'-outputs.tar.gz'))
 write(arm,rows)
 identity=[dict(arm=arm,path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in [image,BUILD/'control']]
 write(arm+'-identities',identity)
 assert outputs['cases.rc'].strip()==b'0' and len(rows)==(2 if arm=='product' else 20),(outputs['cases.rc'],len(rows))
if __name__=='__main__':main()
