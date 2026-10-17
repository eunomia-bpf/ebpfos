#!/usr/bin/env python3
"""Use the existing native-site reader before more expensive cold compilation."""
from pathlib import Path
from collections import Counter
import csv,gzip,json,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
s=json.loads((ROOT/'.build/wk-whole-kernel/ready-entry-round6-current.json').read_text());w=Path(s['build']);raw=Path(s['raw'])
linked={r['function']for r in csv.DictReader((HERE.parent/'linked-coverage/functions.csv').open())};tried=set()
for p in HERE.parent.glob('*/candidates.csv'):tried.update(r['function']for r in csv.DictReader(p.open()))
offers={}
for p in sorted((HERE.parent/'open-image/wk-open-image-20261017T055349Z').glob('rt-admitted-*.csv')):
 for r in csv.DictReader(p.open()):
  if r['complete_load_admitted']=='1'and r['function']not in linked and r['function']not in tried and all((ROOT/r[k]).is_file()for k in ['unit','fields']):offers[r['function']]=r
# The reader's legacy selection schema says compatible. It is only a name
# request here: no compiled ELF is supplied,so no compiled ABI is tested.
request=w/'native-site-screen.json';request.write_text(json.dumps(dict(functions=[dict(function=n,status='compatible',pure=False)for n in sorted(offers)])))
cmd=json.loads(gzip.decompress((raw/'prepare-command.json.gz').read_bytes()));tool=Path(cmd[cmd.index('--tools')+1])/'entry-points-emitted';image=Path(cmd[cmd.index('--image')+1]);argv=[str(tool),str(image),str(request)]
q=subprocess.run(argv,capture_output=True);(raw/'native-site-screen-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,scope='native site only; result and compiled ABI unmeasured')).encode()+b'\n'+q.stderr,mtime=0));assert q.returncode==0,q.stderr
(raw/'native-site-screen.json.gz').write_bytes(gzip.compress(q.stdout,mtime=0));d=json.loads(q.stdout);r={x['function']:x for x in d['entries']+d['refused']};assert set(r)==set(offers)
rows=[]
for n in sorted(r):
 x=r[n];rows.append(dict(function=n,status=x['status'],entry_site_present=x['status']=='prepared',compiled_contract_checked=False,entry_address=x.get('entry_address',''),trace_address=x.get('trace_address',''),obligations=json.dumps(x.get('obligations',[])),new_KVM=0))
with(HERE/'native-site-screen.csv').open('w')as f:t=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');t.writeheader();t.writerows(rows)
ready=[offers[n]for n in sorted(r)if r[n]['status']=='prepared'];(raw/'site-present-offers.json.gz').write_bytes(gzip.compress(json.dumps(ready).encode(),mtime=0));print(json.dumps(dict(screened=len(rows),site_present=len(ready),causes=Counter(x['status']for x in rows))))
