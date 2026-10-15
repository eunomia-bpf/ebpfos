"""Replay all seven storage-exposed writes; reuse their checked machine code."""
from pathlib import Path
import csv,gzip,hashlib,json,subprocess
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-source-return-storage-20261014';R=ROOT/'results/u-source-return-storage-20261014';C=ROOT/'results/wk-cache';OLD=ROOT/'results/u-source-write-completion-20261014'
prefixes=json.load(gzip.open(OLD/'prefixes.json.gz','rt'));previous=json.load(gzip.open(OLD/'pairs.json.gz','rt'))
members={int(r['id'])for r in csv.DictReader((ROOT/'experiments/u-imports/source-write-completion-20261014/membership.csv').open())if r['group']=='storage-exposed7'}
rows=[r for r in previous if r['id']in members];assert len(rows)==7
records=[];header=b'function\tbtf_id\toffset\tsize\n'
import sys
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
for row in rows:
 i=str(row['id']);d=B/i;blob=prefixes[i]['blob'];data=gzip.decompress((C/'blobs'/blob[:2]/(blob+'.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==blob
 (d/'source.bc').write_bytes(data);names=btf_strings((d/'original.o').read_bytes())
 before=set((d/'before.fields').read_bytes().splitlines())-{header.strip()};after=set(before)
 for arm,tool in [('before','field-tool-verified'),('after','field-tool')]:
  argv=list(map(str,[B/tool,'--input',d/'source.bc','--btf',ROOT/'.build/p-native-next-layer-bulk-20261014/image/vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.source.fields'),'--report',d/(arm+'.sites'),'--pointer-table',d/(arm+'.pointers'),'--nullability',d/(arm+'.nullability')]))
  p=subprocess.run(argv,capture_output=True);(R/(i+'-'+arm+'-source.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
  new={l for l in(d/(arm+'.source.fields')).read_bytes().splitlines()if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)}
  if arm=='before':
   assert new<=before,(i,new-before)
   source_before=new
  else:
   assert source_before<=new,(i,source_before-new)
   after|=new
  for suffix in ['scalar','source.fields','sites','pointers','nullability']:
   f=d/(arm+'.'+suffix);(R/(i+'-'+arm+'-'+suffix+'.gz')).write_bytes(gzip.compress(f.read_bytes()));f.unlink()
 (d/'after.fields').write_bytes(header+b''.join(l+b'\n'for l in sorted(after)));(d/'source.bc').unlink()
 records.append(dict(id=row['id'],function=row['function'],object_sha256=hashlib.sha256((d/'original.o').read_bytes()).hexdigest(),before=len(before),after=len(after),added=[l.decode()for l in sorted(after-before)]));print(records[-1],flush=True)
(B/'pairs.json').write_text(json.dumps(records));(R/'pairs.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
