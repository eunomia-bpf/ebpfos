from pathlib import Path
import gzip,json,zipfile,re,subprocess
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-ownership-group-20261014';R=ROOT/'results/u-ownership-group-20261014';C=ROOT/'results/wk-cache';run='wk-busybox-open-scope-20261014T112157Z'
rows=[json.loads(x) for x in gzip.open(ROOT/'results'/run/'per-function.jsonl.gz','rt')];rows=[x for x in rows if x.get('owner')=='U' and x.get('normalized_cause','').startswith('ownership:')];wanted={str(x['id']):x for x in rows};found={};calls=[]
(R/'current-selection.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
for row in rows:
 h=row['verdict_cache_key']
 with zipfile.ZipFile(C/'records'/h[:2]/(h+'.zip')) as z:
  v=z.read('verifier').decode();(R/(str(row['id'])+'-current-verifier.gz')).write_bytes(gzip.compress(v.encode()))
 q=re.findall(r'call ([A-Za-z_][\w.]*)#\d+',v);assert q,row['function'];calls.append(dict(id=row['id'],callee=q[-1]))
(R/'current-calls.json.gz').write_bytes(gzip.compress(json.dumps(calls).encode()))
m=json.load(gzip.open(C/'manifests'/(run+'.json.gz'),'rt'))
for h in m['records']:
 with zipfile.ZipFile(C/'records'/h[:2]/(h+'.zip')) as z:
  record=json.loads(z.read('record.json'));recipe=record.get('recipe',{});kind=recipe.get('kind')
  if kind!='lower/types':continue
  cmd=json.loads(gzip.decompress(z.read('log.gz')).splitlines()[0]);match=re.search(r'/(?:loads|source-units)/(\d+)/types.bc$',cmd['argv'][-1])
  if not match or match[1] not in wanted:continue
  i=match[1];d=B/(i+'-current');d.mkdir(exist_ok=True);bh=recipe['inputs']['unit'];(d/'prefix.bc').write_bytes(gzip.decompress((C/'blobs'/bh[:2]/(bh+'.gz')).read_bytes()));found[i]=dict(record=h,input=bh,kind=kind);(R/(i+'-current-prefix-log.gz')).write_bytes(z.read('log.gz'))
assert len(found)==len(rows),(len(found),len(rows))
(R/'current-prefixes.json.gz').write_bytes(gzip.compress(json.dumps(found).encode()))
calls={str(x['id']):x for x in calls};out=[]
for i,row in wanted.items():
 argument=int(row['verifier_message'].split()[0][1:])-1
 a=[str(B/'source-origins'),str(B/(i+'-current')/'prefix.bc'),row['function'],calls[i]['callee'],str(argument)];p=subprocess.run(a,capture_output=True);(R/(i+'-current-origins.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();q=json.loads(p.stdout);assert q['matches'],row['function'];out.append(q);print(row['function'],calls[i]['callee'],[x['origin'] for x in q['matches']],flush=True)
(R/'current-source-origins.json.gz').write_bytes(gzip.compress(json.dumps(out).encode()))
