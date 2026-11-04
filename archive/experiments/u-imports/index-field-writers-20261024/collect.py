"""Recover matching saved verifier logs; never run or re-type bytecode."""
from pathlib import Path
from collections import defaultdict
import csv,gzip,importlib.util,json,re,tarfile
root=Path.cwd();raw=root/'results/u-index-field-writers-20261024';prior=root/'results/u-field-stop-origins-20261024'
raw.mkdir(parents=True,exist_ok=True)
frontier=list(csv.DictReader((root/'results/u-stack-field-writers-20261024/retained-frontier.csv').open()));ids={int(x['id'])for x in frontier if x['stop_class']=='index_range'}
rows=[x for x in json.loads((prior/'rows.json').read_text())if int(x['id'])in ids];assert len(rows)==133
(raw/'rows.json').write_text(json.dumps(rows));(raw/'logs').mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('nullable_trace',root/'archive/experiments/u-imports/index-field-writers-20261024/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
cache={};groups=defaultdict(lambda:defaultdict(list));chains={}
def earlier(source,ident):
 p=Path(source)/'partial'/f'{ident}.json'
 if p.exists():return json.loads(p.read_text())
 p=Path(source)/'verdicts.json'
 if not p.exists():return None
 if str(p)not in cache:cache[str(p)]={int(x['id']):x for x in json.loads(p.read_text())}
 return cache[str(p)].get(ident)
for row in rows:
 ident=int(row['id']);source=row.get('identical_reused');seen=set();chain=[];current=row
 while source and source not in seen:
  seen.add(source);chain.append(source);load=current.get('own_body_evidence',{}).get('load_id',ident)
  groups[source][str(load)+'.verifier'].append(row)
  old=earlier(source,ident)
  if old is None or any(old.get(k)!=row.get(k)for k in ('function','verifier_message','verifier_instruction')):break
  current=old;source=old.get('identical_reused')
 chains[ident]=chain
index={};unmatched=0
for source,wanted in groups.items():
 needed={name:[row for row in cases if str(row['id'])not in index]for name,cases in wanted.items()}
 needed={name:cases for name,cases in needed.items()if cases}
 if not needed:continue
 paths=sorted((Path(source)/'kvm').glob('*.tar.gz'))
 for path in paths:
  if not needed:break
  with tarfile.open(path)as archive:
   for member in archive:
    if not needed:break
    name=Path(member.name).name
    if name not in needed or not member.isfile():continue
    data=archive.extractfile(member).read();log=data.decode(errors='replace');remaining=[]
    for row in needed[name]:
     result=reader.context(row,log)
     if 'instruction'not in result and result.get('origin')!='nested_frame':remaining.append(row);unmatched+=1;continue
     ident=int(row['id']);(raw/'logs'/f'{ident}.log.gz').write_bytes(gzip.compress(data,mtime=0));index[str(ident)]=dict(source=str(path)+'::'+member.name,bytes=len(data),reuse_chain=chains[ident])
    if remaining:needed[name]=remaining
    else:del needed[name]
 print(source,'recovered',len(index),'of133',flush=True)
 (raw/'log-index.json').write_text(json.dumps(index,indent=2))
(raw/'reuse-chains.json').write_text(json.dumps(chains,indent=2));(raw/'collection-summary.json').write_text(json.dumps(dict(cases=len(rows),logs=len(index),unmatched_attempts=unmatched),indent=2));print('TOTAL',len(index),'of133',flush=True)
