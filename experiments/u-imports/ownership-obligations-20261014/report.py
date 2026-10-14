"""Extract the selected source obligations; this performs no compiler or VM run."""
from pathlib import Path
import csv, gzip, json, hashlib, zipfile, collections
ROOT=Path('/workspaces/repository');R=ROOT/'results/u-ownership-group-20261014';B=ROOT/'.build/u-ownership-group-20261014';OUT=Path(__file__).resolve().parent
run='wk-busybox-open-scope-20261014T112157Z'
rows=[json.loads(x) for x in gzip.open(ROOT/'results'/run/'per-function.jsonl.gz','rt')]
selected=json.load(gzip.open(R/'current-selection.json.gz','rt'));origins=json.load(gzip.open(R/'current-source-origins.json.gz','rt'));prefixes=json.load(gzip.open(R/'current-prefixes.json.gz','rt'))
assert len(selected)==len(origins)==len(prefixes)==26
byname={x['function']:x for x in origins};records=[]
def base(o):
 while o['kind'] in ('cast','address','aggregate_result'):o=o['base']
 return o
for row in selected:
 source=byname[row['function']];kinds=[base(x['origin'])['kind'] for x in source['matches']]
 first=source['matches'][0]['origin'];b=base(first)
 if b['kind']=='formal':group='callback_container' if first['kind']=='address' and first.get('offset',0)<0 else 'formal_argument'
 elif b['kind']=='merge':group='merged_list_pointer'
 else:group='stored_or_cpu_pointer'
 p=B/(str(row['id'])+'-current')/'prefix.bc';sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==prefixes[str(row['id'])]['input']
 records.append(dict(function=row['function'],id=row['id'],group=group,callee=source['matches'][0]['callee'],argument=source['matches'][0]['argument'],matching_sites=len(source['matches']),source_origins=json.dumps([x['origin'] for x in source['matches']],sort_keys=True),verdict=row['own_body_verdict'],message=row['verifier_message'],cache_key=row['verdict_cache_key'],prefix_sha256=sha,newly_admitted=0))
for row in rows:
 if row.get('owner')!='U' or not row.get('normalized_cause','').startswith('lock_state:'):continue
 h=row['verdict_cache_key'];p=ROOT/'results/wk-cache/records'/h[:2]/(h+'.zip')
 with zipfile.ZipFile(p) as z:log=z.read('libbpf')
 (R/(str(row['id'])+'-binding.gz')).write_bytes(gzip.compress(log));lines=log.decode().splitlines();message=next(x for x in lines if 'not found in kernel or module BTFs' in x)
 records.append(dict(function=row['function'],id=row['id'],group='missing_native_binding',callee=message.split("'")[1],argument='',matching_sites='',source_origins='',verdict=row['own_body_verdict'],message=message,cache_key=h,prefix_sha256='',newly_admitted=0))
assert len(records)==37
with (OUT/'data.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n");w.writeheader();w.writerows(sorted(records,key=lambda x:(x['group'],x['function'])))
counts=collections.Counter(x['group'] for x in records);print(json.dumps(counts,sort_keys=True))
assert counts==dict(formal_argument=17,stored_or_cpu_pointer=6,callback_container=2,merged_list_pointer=1,missing_native_binding=11)
(R/'extract.json.gz').write_bytes(gzip.compress(json.dumps(dict(run=run,counts=counts,newly_admitted=0,diagnostic_only=True)).encode()))
