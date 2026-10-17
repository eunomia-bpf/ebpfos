#!/usr/bin/env python3
from pathlib import Path
import argparse,gzip,json,sys
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest
def main():
 p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--label',required=True);p.add_argument('--observed',action='store_true');a=p.parse_args();s=json.loads(a.state.read_text());work=Path(s['build']);raw=Path(s['raw'])
 files={n:work/f for n,f in [('controller','controller'),('manager.o','manager.o'),('original-component.o','original-component.o'),('inactive.o','inactive.o'),('fields.tsv','original-fields.tsv'),('sites.json','sites.json'),('observe.o','observe.o'),('export-results','export-results')]}
 guest(work/'guest',raw,ROOT/'results/rt-context8459-20261016-01/execution-image/bzImage',files,'exec /controller '+('observed 'if a.observed else'')+'> /output/controller.log 2>&1\n',a.label,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((raw/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc)
 for name in ['summary.json','loads.csv']:
  path=raw/a.label/(name+'.gz')
  if path.exists():print(name,gzip.decompress(path.read_bytes()).decode())
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
