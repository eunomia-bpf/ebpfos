#!/usr/bin/env python3
"""Compare saved-stop classifiers at one frozen census publication; no loads."""
from pathlib import Path
from collections import Counter
import argparse,csv,gzip,hashlib,io,json,subprocess,sys,tarfile,tempfile,types,zipfile

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'docs/history/wk-runs/wk-entry-contract-triage-20261018'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import hint_triage as current

def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_bytes(gzip.compress(data,mtime=0))

def table(name,rows):
 current.write(HERE/(name+'.csv'),rows)

def functions(directory):
 return {r['function']:r for p in sorted(directory.glob('functions-*.csv')) for r in current.csv_rows(p)}

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--raw',type=Path,required=True)
 parser.add_argument('--before-revision',required=True)
 args=parser.parse_args();raw=args.raw.resolve();HERE.mkdir(parents=True,exist_ok=True)
 evidence=raw/'hint-triage/caller-frame-20261018'
 if (evidence/'readback.json.gz').exists():raise RuntimeError('Preserve the completed frozen comparison')
 evidence.mkdir(parents=True,exist_ok=True)
 publication=current.read(raw/'stream-publication.json.gz')
 source=subprocess.check_output(['git','show',args.before_revision+':experiments/wk-whole-kernel/hint_triage.py'],cwd=ROOT)
 packed(evidence/'before-reader.py.gz',source)
 packed(evidence/'after-reader.py.gz',Path(current.__file__).read_bytes())
 packed(evidence/'publication.json.gz',json.dumps(publication,sort_keys=True).encode())
 old=types.ModuleType('before_triage');old.__file__=current.__file__;exec(compile(source,old.__file__,'exec'),old.__dict__)
 # Both readers see exactly the same published prefix even as the sole
 # census continues. This does not modify the actual publication receipt.
 for module in (old,current):
  original=module.read
  module.read=lambda p,original=original:publication if p==raw/'stream-publication.json.gz' else original(p)
 with tempfile.TemporaryDirectory(prefix='wk-caller-triage-')as work:
  work=Path(work);before=work/'before';after=work/'after'
  b=old.render(raw,before);a=current.render(raw,after)
  with zipfile.ZipFile(evidence/'tables.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
   for label,path in [('before',before),('after',after)]:
    for p in sorted(path.glob('*.csv')):z.write(p,label+'/'+p.name)
  br=functions(before);ar=functions(after);assert br.keys()==ar.keys()
  stable=('id','function','batch','saved_stop','own_body_verdict','own_instruction','load_instruction','stop_subprogram','rc','loader_stage','verifier_attempted','source_record','only_this_group_proven','later_stops_censored')
  assert all(all(row[k]==ar[name][k]for k in stable)for name,row in br.items())
  changes=[];details=[]
  for name,row in br.items():
   new=ar[name]
   if any(row[k]!=new[k]for k in ('group','lane','cause','reason')):
    changes.append(dict(function=name,id=row['id'],batch=row['batch'],before_group=row['group'],after_group=new['group'],before_lane=row['lane'],after_lane=new['lane'],before_cause=row['cause'],after_cause=new['cause'],own_body_verdict=row['own_body_verdict'],own_instruction=row['own_instruction'],load_instruction=row['load_instruction']))
   if new['producer_kind']=='caller_contract':
    archive,member=new['producer_source'].split('::',1)
    with tarfile.open(ROOT/archive)as t:log=t.extractfile(member).read().decode(errors='replace')
    prefix=log[:log.rfind(new['saved_stop'])].rstrip()
    assert prefix.splitlines()[-1]==new['producer_detail']
    assert f"{new['producer_instruction']}: (85) {new['producer_native_call']}" in prefix
    assert new['own_body_verdict']=='not_checked'and not new['own_instruction']
    details.append(dict(function=name,id=row['id'],batch=row['batch'],group=new['group'],lane=new['lane'],cause=new['cause'],detail=new['producer_detail'],load_instruction=new['load_instruction'],own_instruction=new['own_instruction'],source=new['producer_source']))
  table('changes',changes);table('caller-details',details)
  ranks=Counter((r['group'],r['cause'],r['lane'])for r in details)
  table('caller-causes',[dict(group=g,cause=c,lane=l,functions=n)for(g,c,l),n in ranks.most_common()])
  table('groups',[dict(group=g,before=sum(r['group']==g for r in br.values()),after=sum(r['group']==g for r in ar.values()),only_this_group_proven='unmeasured')for g in current.GROUPS])
  table('snapshot',[dict(phase=label,**r)for label,r in [('before',b),('after',a)]])
  # Retain all group top-ten ranks and owners next to this fixed analysis.
  table('top10-causes',current.csv_rows(after/'top10-causes.csv'))
  fp=[r for r in ar.values()if 'expected=fp'in r['saved_stop']]
  callback=[r for r in ar.values()if 'expected pointer to func'in r['saved_stop']]
  assert all(r['lane']=='P/V'for r in fp)and all(r['lane']=='SC'for r in callback)
  checks=[dict(check=k,value=v)for k,v in dict(frozen_batch=a['through_batch'],unverified_functions=len(ar),immutable_saved_fields=len(stable),changed_verdicts_or_PCs=0,caller_details_checked_against_raw=len(details),caller_unknown_to_not_hint=sum(r['before_group']=='unknown'and r['after_group']=='not hint-able'for r in changes),caller_unknown_to_hint=sum(r['before_group']=='unknown'and r['after_group']=='hint-able'for r in changes),caller_type_matches_still_unknown=sum(r['group']=='unknown'for r in details),frame_pointer_stops_owned_P_V=len(fp),function_pointer_stops_owned_SC=len(callback),new_compiler_calls=0,new_KVM_calls=0,new_links=0).items()]
  table('readback',checks)
  report=dict(before=b,after=a,checks=checks,before_revision=args.before_revision,reader_sha256=hashlib.sha256(Path(current.__file__).read_bytes()).hexdigest())
  packed(evidence/'readback.json.gz',json.dumps(report,sort_keys=True).encode())
  print(json.dumps(report),flush=True)

if __name__=='__main__':main()
