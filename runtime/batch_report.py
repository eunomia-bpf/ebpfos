"""Extract every named-batch outcome with the common cohort and WK diagnostics."""
import argparse,collections,csv,gzip,importlib.util,json,re
from pathlib import Path
from runtime.named_cohort import collect,rows,write
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('rt_verifier_diagnostics',ROOT/'experiments/wk-whole-kernel/verifier_diagnostics.py')
diag=importlib.util.module_from_spec(spec);spec.loader.exec_module(diag)

def read(path):
 data=path.read_bytes();return json.loads(gzip.decompress(data)if path.suffix=='.gz'else data)

def refusal_detail(stage,reason,logs):
 # A candidate's successful verifier transcript cannot explain a later L1
 # link refusal. Keep the stage/errno contract authoritative. Parse verifier
 # diagnostics only for the actual current-image admission refusal.
 if stage=='program_load'and reason=='not_verified_current_image'and logs:
  messages=[diag.verifier_failure(text)[0]for text in logs]
  return ';'.join(dict.fromkeys(messages)),stage+':'+','.join(sorted({diag.classify(message)for message in messages}))
 return reason,stage+':'+reason

def source_refusal_category(stage,reason):
 """Group observed source stops without using per-name IDs or crash frames."""
 if re.search(r"failed to find BTF for extern '[^']+'",reason):return 'source:missing_native_import'
 if stage=='kernel-globals'and 'unbound_kernel_storage'in reason:return 'source:unbound_native_storage'
 if stage=='types'and 'unresolved indirect call'in reason:return 'source:indirect_target_set'
 if stage in ['admission','prepare']:return 'source:'+diag.classify(reason)
 return 'source:'+stage

def source_refusal_reason(item,reason):
 # Complete source records retain raw compiler dumps. The CSV carries the
 # existing diagnostic parser's first error rather than repeating every
 # binding and crash frame in each outcome; its diagnostics column points
 # back to the complete source record. Admission/link reasons stay intact.
 return diag.message(reason)if item.get('ready')is False else reason

def throughput(report,offered,prepared,linked,new):
 """Separate repeated activation rate from unique headline growth."""
 if any(not r['ok']for r in report['arms']):raise ValueError('failed guest pair has no checked throughput')
 seconds=report['wall_seconds']
 if seconds<=0:raise ValueError('nonpositive guest wall interval')
 return dict(guest_jobs=report['jobs'],guests=len(report['arms']),wall_seconds=seconds,
             offered=offered,prepared=prepared,linked_here=linked,new_linked=new,
             linked_revalidations_per_hour=linked*3600/seconds,
             new_linked_per_hour=new*3600/seconds,scope=report['scope'])

def workload_checks(run,output_format='checks'):
 if output_format not in ('checks','bytes'):raise ValueError('unknown workload output format')
 if output_format=='bytes':
  native_status=list(csv.DictReader(gzip.decompress((run/'native/workload-status.csv.gz').read_bytes()).decode().splitlines()))
  assert len(native_status)==1 and native_status[0]['rc']=='0'
  reference=gzip.decompress((run/'native'/('workload-'+native_status[0]['phase']+'.log.gz')).read_bytes())
 checks=[]
 for arm in ['native','compiled']:
  status=list(csv.DictReader(gzip.decompress((run/arm/'workload-status.csv.gz').read_bytes()).decode().splitlines()))
  total=observations=byte_count=0
  for phase in status:
   raw=gzip.decompress((run/arm/('workload-'+phase['phase']+'.log.gz')).read_bytes())
   if output_format=='bytes':
    assert phase['rc']=='0'
    assert raw==reference,arm+': workload bytes differ from native'
   observations+=len(raw.splitlines());byte_count+=len(raw)
   if output_format=='checks':
    body=raw.decode()
    values=list(csv.reader(line for line in body.splitlines()if line.count(',')==3))
    assert all(row[3]=='1'for row in values);total+=len(values)
  checks.append(dict(arm=arm,windows=len(status),checks=total,failures=0,output_format=output_format,observations=observations,bytes=byte_count))
 return checks

def report(manifest,prepared,run,out,baseline,previous=(),workload_format='checks'):
 out.mkdir(parents=True,exist_ok=True);source=read(manifest);ready=read(prepared)
 # The collector needs the exact prepared catalog, not inferred admissions.
 catalog=out/'catalog.json';catalog.write_text(json.dumps(ready))
 try:functions,metrics=collect(run,catalog,out/'live')
 finally:catalog.unlink(missing_ok=True)
 linked={r['function']for r in functions};byname={r['function']:r for r in ready};assert len(byname)==len(ready)
 replies=[json.loads(line)for line in gzip.decompress((run/'compiled/command-replies.jsonl.gz').read_bytes()).splitlines()]
 outcomes={r['function']:r for r in replies[0]['functions']}
 logs={p.name:gzip.decompress(p.read_bytes()).decode(errors='replace')for p in(run/'compiled').glob('candidate*.verifier.gz')}
 # Service serials are shared by candidate loads and cold journals. Replay
 # the actual first catalog's dispatch order, accounting for each retained
 # journal load. Terminating diagnostics need not contain the root name.
 snapshot=read(run/'snapshots.json.gz')[0];serial=0;load_logs={}
 for row in snapshot:
  outcome=outcomes[row['function']]
  if row['status']!='emitted'or outcome['stage']in ['catalog','native_entry']:continue
  serial+=1;name=f'candidate{serial}.verifier.gz'
  if name in logs:load_logs[row['function']]=name
  if(run/'compiled'/f'journal{serial+1}.load-attempts.csv.gz').exists():serial+=1
 data=[]
 for item in source:
  name=item['function'];r=byname.get(name);o=outcomes.get(name,{})
  if name in linked:stage='linked';reason='linked';category='linked';log_names=[]
  elif r is None:
   # Source-list callers retain earlier compiler/admission stops alongside
   # the prepared catalog. Preserve those outcomes rather than calling them
   # missing intake; neither kind is a runtime binding.
   stage=item.get('stage','intake');reason=item.get('reason','not retained');category=item.get('category','intake_refusal');log_names=[]
  elif r['status']!='emitted':
   stage=r.get('stage','prepare');reason=r.get('reason','not prepared');detail=r.get('diagnostic',{}).get('refused',[])
   if detail:
    dependencies=detail[0].get('dependencies',[])
    reason=';'.join(dict.fromkeys(d.get('status','')for d in dependencies))or detail[0]['status']
   category=source_refusal_category(stage,reason);reason=source_refusal_reason(item,reason)
   log_names=[str(manifest)+'#function='+name]if item.get('ready')is False else[]
  else:
   stage=o.get('stage','runtime');reason=o.get('reason','no acknowledged binding');category=stage+':'+reason
   log_names=[load_logs[name]]if name in load_logs else[]
   reason,category=refusal_detail(stage,reason,[logs[p]for p in log_names])
  data.append(dict(id=item['id'],function=name,module=item.get('module',''),prepared=(r or{}).get('status','not_retained'),linked=int(name in linked),stage=stage,reason=reason,category=category,errno=o.get('errno',''),diagnostics=';'.join(log_names)))
 assert len(data)==len(source) and sum(r['linked']for r in data)==len(functions)
 write(out/'outcomes.csv',data);counts=collections.Counter(r['category']for r in data if not r['linked'])
 write(out/'refusal-classes.csv',[dict(category=c,functions=n)for c,n in counts.most_common()],['category','functions']);assert sum(counts.values())+len(functions)==len(source)
 baseline=read(baseline);names={r['function']for r in baseline['baseline']}
 for path in previous:names.update(r['function']for r in rows(path))
 new=linked-names
 write(out/'headline.csv',[dict(previous_union=len(names),new_count=len(new),new_names=';'.join(sorted(new)),linked_union=len(names|linked),offered=len(source),prepared=sum(r['status']=='emitted'for r in ready),linked_here=len(linked),refused=len(source)-len(linked),scope='checked named-cohort union; not simultaneous whole-image activation')])
 timing=run/'guest-throughput.json.gz'
 if timing.exists():
  write(out/'throughput.csv',[throughput(read(timing),len(source),sum(r['status']=='emitted'for r in ready),len(linked),len(new))])
 checks=workload_checks(run,workload_format)
 write(out/'workload-checks.csv',checks)
 result=dict(offered=len(source),prepared=sum(r['status']=='emitted'for r in ready),linked=len(linked),refused=sum(counts.values()),new=len(new),union=len(names|linked),checks=sum(r['checks']for r in checks),entry_checks=metrics['entry_byte_checks'])
 print(json.dumps(result));return result

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['manifest','prepared','run','out','baseline']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--previous-linked',type=Path,action='append',default=[])
 p.add_argument('--workload-format',choices=['checks','bytes'],default='checks',help='checks: four-column assertion rows; bytes: arbitrary native-equal output')
 a=p.parse_args()
 report(a.manifest,a.prepared,a.run,a.out,a.baseline,a.previous_linked,a.workload_format)
if __name__=='__main__':main()
