"""Recover the ten measured source-write failures, one IR unit at a time."""
from pathlib import Path
import csv,gzip,hashlib,json,re,subprocess,zipfile
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-source-write-completion-20261014';R=ROOT/'results/u-source-write-completion-20261014'
W=ROOT/'results/wk-busybox-open-scope-20261014T200028Z';C=ROOT/'results/wk-cache';H=ROOT/'archive/experiments/u-imports/static-native-storage-20261014'
selected={int(x['id'])for x in csv.DictReader((H/'verdicts.csv').open())if x['arm']=='after'and x['cause']=='field_authority'}
rows=[json.loads(line)for line in gzip.open(W/'per-function.jsonl.gz','rt')]
selected.update(x['id']for x in rows if x.get('owner')=='U'and x.get('normalized_cause','').startswith('field_authority:'))
rows=[x for x in rows if x['id']in selected];assert len(rows)==10
prefixes={}
for key in json.load(gzip.open(C/'manifests'/(W.name+'.json.gz'),'rt'))['records']:
 with zipfile.ZipFile(C/'records'/key[:2]/(key+'.zip'))as a:
  record=json.loads(a.read('record.json'));recipe=record.get('recipe',{})
  if recipe.get('kind')!='lower/idioms':continue
  command=json.loads(gzip.decompress(a.read('log.gz')).split(b'\n',1)[0])
  match=re.search(r'/(loads|source-units)/(\d+)/idioms.bc$',command['argv'][-1])
  if not match or int(match[2])not in selected:continue
  id=int(match[2])
  if id in prefixes and match[1]!='loads':continue
  prefixes[id]=dict(record=key,blob=recipe['inputs']['unit'],argv=command['argv'])
assert set(prefixes)==selected,(selected-set(prefixes))
audit={x['id']:x['object_sha256']for x in json.load(gzip.open(W/'physical-object-audit.json.gz','rt'))['objects']if x['id']in selected}
import sys
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from verdict_protocol import btf_strings
full=gzip.decompress((W/'field-authority.tsv.gz').read_bytes());header=b'function\tbtf_id\toffset\tsize\n';records=[]
for row in rows:
 id=row['id'];d=B/str(id);d.mkdir(exist_ok=True)
 previous=B/'previous'/str(id)/'after.o'
 if previous.exists():obj=previous.read_bytes();before=(previous.parent/'after.fields').read_bytes()
 else:
  blob=audit[id];obj=gzip.decompress((C/'blobs'/blob[:2]/(blob+'.gz')).read_bytes());assert hashlib.sha256(obj).hexdigest()==blob
  names=btf_strings(obj);before=header+b''.join(l+b'\n'for l in sorted({l for l in full.splitlines()if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)}))
 (d/'original.o').write_bytes(obj);(d/'before.fields').write_bytes(before)
 blob=prefixes[id]['blob'];ir=gzip.decompress((C/'blobs'/blob[:2]/(blob+'.gz')).read_bytes());assert hashlib.sha256(ir).hexdigest()==blob;(d/'source.bc').write_bytes(ir);del ir
 argv=list(map(str,[B/'field-tool','--input',d/'source.bc','--btf',ROOT/'.build/p-native-next-layer-bulk-20261014/image/vmlinux','--table',d/'scalar.tsv','--load-table',d/'source.fields','--report',d/'sites.tsv']))
 p=subprocess.run(argv,capture_output=True);(R/(str(id)+'-source.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
 names=btf_strings(obj);new={l for l in(d/'source.fields').read_bytes().splitlines()if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)};old=set(before.splitlines())-{header.strip()}
 (d/'after.fields').write_bytes(header+b''.join(l+b'\n'for l in sorted(old|new)))
 for n in ['scalar.tsv','source.fields','sites.tsv']:(R/(str(id)+'-'+n+'.gz')).write_bytes(gzip.compress((d/n).read_bytes()));(d/n).unlink()
 (d/'source.bc').unlink()
 records.append(dict(id=id,function=row['function'],object_sha256=hashlib.sha256(obj).hexdigest(),before=len(old),after=len(old|new),added=[l.decode()for l in sorted(new-old)]));print(records[-1],flush=True)
(R/'selection.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(R/'prefixes.json.gz').write_bytes(gzip.compress(json.dumps(prefixes).encode()));(R/'pairs.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));(B/'pairs.json').write_text(json.dumps(records))
