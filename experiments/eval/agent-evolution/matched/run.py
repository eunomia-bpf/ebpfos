#!/usr/bin/env python3
from pathlib import Path
import argparse,gzip,json,sys
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest
def main():
 p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--label',required=True);p.add_argument('--native',action='store_true');a=p.parse_args();s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw'])
 files={n:w/f for n,f in [('controller','controller'),('manager.o','manager.o'),('inactive.o','inactive.o'),('active.o','active.o'),('fields.tsv','original-fields.tsv'),('sites.json','sites.json'),('export-results','export-results')]}
 guest(w/'guest',r,ROOT/'results/rt-context8459-20261016-01/execution-image/bzImage',files,'exec /controller '+('native 'if a.native else'')+'> /output/controller.log 2>&1\n',a.label,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc);print(gzip.decompress((r/a.label/'summary.json.gz').read_bytes()).decode())
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
