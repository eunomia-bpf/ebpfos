"""Locate only the two selected groups' actual measured codegen inputs."""
from pathlib import Path
import gzip,hashlib,json,zipfile
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-static-native-storage-20261014';R=ROOT/'results/u-static-native-storage-20261014';W=ROOT/'results/wk-busybox-open-scope-20261014T200028Z';C=ROOT/'results/wk-cache'
rows=[json.loads(line)for line in gzip.open(W/'per-function.jsonl.gz','rt')]
selected=[x for x in rows if x.get('normalized_cause')=='other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'or(x.get('owner')=='U'and x.get('normalized_cause','').startswith('ownership:'))]
assert len(selected)==137
wanted={x['id']:x for x in json.load(gzip.open(W/'physical-object-audit.json.gz','rt'))['objects']if x['id']in{x['id']for x in selected}}
assert len(wanted)==137
by_hash={x['object_sha256']:id for id,x in wanted.items()};prefixes={}
manifest=json.load(gzip.open(C/'manifests'/(W.name+'.json.gz'),'rt'))
for key in manifest['records']:
 path=C/'records'/key[:2]/(key+'.zip')
 if not path.exists():continue
 with zipfile.ZipFile(path)as archive:
  record=json.loads(archive.read('record.json'));recipe=record.get('recipe',{})
  if recipe.get('kind')not in ('lower/codegen','link/codegen'):continue
  hash=record.get('outputs',{}).get('object')
  if hash not in by_hash:continue
  id=by_hash[hash];prefixes[str(id)]=dict(record=key,blob=recipe['inputs']['unit'],object_sha256=hash,recipe=recipe)
assert len(prefixes)==137,(len(prefixes),set(wanted)-{int(x)for x in prefixes})
(B/'rows.json').write_text(json.dumps(selected));(B/'prefixes.json').write_text(json.dumps(prefixes))
for name,data in (('selection.json',selected),('prefixes.json',prefixes)):(R/(name+'.gz')).write_bytes(gzip.compress(json.dumps(data).encode()))
print('selected ownership19 plus storage118; cache-prefix mappings',len(prefixes),flush=True)
