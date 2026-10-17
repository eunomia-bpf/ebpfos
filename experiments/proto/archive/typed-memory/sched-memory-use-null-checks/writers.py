#!/usr/bin/env python3
"""Diagnose compiler-derived writes; never install extra permission rows."""
import argparse,csv,gzip,io,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();raw=a.out.resolve()
identity=json.load(gzip.open(raw/'identity.json.gz','rt'));image=Path(identity['frozen']['kernel_build'])
work=raw/'work/writers';work.mkdir(exist_ok=True);records=[]
common=set(gzip.decompress((raw/'common-field-authority.tsv.gz').read_bytes()).decode().splitlines()[1:])
for receipt in sorted((raw/'rows').glob('*.gz')):
 row=json.load(gzip.open(receipt,'rt'))
 if not row['changed']:continue
 by_arm={}
 for arm,source_dir in [('before','before-units'),('after','units')]:
  folder=work/(str(row['id'])+'-'+arm);folder.mkdir(exist_ok=True)
  (folder/'unit.bc').write_bytes(gzip.decompress((raw/source_dir/(str(row['id'])+'.bc.gz')).read_bytes()))
  cmd=[raw/'work/field-tool','--input',folder/'unit.bc','--btf',image/'vmlinux','--table',folder/'scalar.tsv','--report',folder/'sites.tsv','--load-table',folder/'fields.tsv']
  result=subprocess.run(list(map(str,cmd)),capture_output=True)
  destination=raw/'writers'/(str(row['id'])+'-'+arm);destination.mkdir(parents=True,exist_ok=True)
  (destination/'command.gz').write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,cmd)),rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr,mtime=0));result.check_returncode()
  for name in ['scalar','sites','fields']:(destination/(name+'.tsv.gz')).write_bytes(gzip.compress((folder/(name+'.tsv')).read_bytes(),mtime=0))
  by_arm[arm]=set((folder/'fields.tsv').read_text().splitlines()[1:])
 for line in sorted(by_arm['after']-by_arm['before']):
  function,btf_id,offset,size=line.split('\t');records.append(dict(unit=row['function'],function=function,btf_id=btf_id,offset=offset,size=size,already_in_common=line in common,installed=False,scope='host compiler diagnostic only; load permissions unchanged'))
(raw/'writers.json.gz').write_bytes(gzip.compress(json.dumps(records).encode(),mtime=0));print('Newly derivable write rows',len(records),'installed',0)
