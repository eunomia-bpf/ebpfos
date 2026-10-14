"""Recover the seven selected source inputs from WK's retained scoped cache."""
from pathlib import Path
import gzip,json,zipfile,re
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-open-obligations-20261014';R=ROOT/'results/u-open-obligations-20261014';CACHE=ROOT/'results/wk-cache'
B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
result=json.load(gzip.open(ROOT/'results/wk-busybox-open-scope-20261014/result.json.gz','rt'))
selected=[x for x in result['root_rows'] if x.get('owner')=='U' and x.get('normalized_cause','').startswith('field_authority:')];assert len(selected)==7
by_id={str(x['id']):x for x in selected};found={}
for h in json.load(gzip.open(CACHE/'manifests/wk-busybox-open-scope-20261014.json.gz','rt'))['records']:
 with zipfile.ZipFile(CACHE/'records'/h[:2]/(h+'.zip')) as z:
  rec=json.loads(z.read('record.json'));recipe=rec.get('recipe',{})
  if recipe.get('kind')!='lower/idioms':continue
  cmd=json.loads(gzip.decompress(z.read('log.gz')).split(b'\n',1)[0]);match=re.search(r'/loads/(\d+)/idioms.bc$',cmd['argv'][-1])
  if not match or match[1] not in by_id:continue
  ident=match[1];d=B/ident;d.mkdir(exist_ok=True);blob=recipe['inputs']['unit'];(d/'early.bc').write_bytes(gzip.decompress((CACHE/'blobs'/blob[:2]/(blob+'.gz')).read_bytes()));found[ident]=dict(record=h,input=blob)
assert len(found)==7
(R/'selection.json.gz').write_bytes(gzip.compress(json.dumps(selected).encode()));(R/'early-prefixes.json.gz').write_bytes(gzip.compress(json.dumps(found).encode()))
