"""Read the original live windows and request timestamps; run no application."""
import argparse,bisect,csv,gzip,json,lzma,statistics,tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
def read_json(path,default=None):
 for ext,reader in [('',lambda p:p.read_bytes()),('.gz',lambda p:gzip.decompress(p.read_bytes())),('.xz',lambda p:lzma.decompress(p.read_bytes()))]:
  candidate=Path(str(path)+ext)
  if candidate.exists():return json.loads(reader(candidate))
 return default
def csvout(name,rows):
 if not rows:return
 keys=list(dict.fromkeys(k for row in rows for k in row))
 with(a.out/name).open('w')as f:
  writer=csv.DictWriter(f,fieldnames=keys);writer.writeheader();writer.writerows(rows)
def number(row,key):
 try:return float(row[key])
 except(ValueError,KeyError,TypeError):return None
source=read_json(a.source/'result.json',{});events=source.get('phase_events')or read_json(a.source/'upgrade-markers.json',[])
host=read_json(a.source/'host-results.json',{});controller=source.get('controller')or read_json(a.source/'guest/segment-controller.json',{})
segments=[];f=a.source/'segments.csv'
if f.exists():segments=list(csv.DictReader(f.open()))
pairs=[]
for pair in range(5):
 for kind,side in [('http','selected'),('http','peer'),('redis','selected'),('redis-get','selected')]:
  chosen={int(r['segment']):r for r in segments if r['application']==kind and r['side']==side}
  base,up=chosen.get(2*pair,{}),chosen.get(2*pair+1,{})
  row=dict(pair=pair,application=kind,side=side,baseline_segment=2*pair,upstream_segment=2*pair+1)
  for metric in ('throughput','p99_ms'):
   b,u=number(base,metric),number(up,metric);row.update({metric+'_baseline':b,metric+'_upstream':u,metric+'_difference_upstream_minus_baseline':u-b if b is not None and u is not None else None,metric+'_relative_difference_percent':(u-b)/b*100 if b and u is not None else None})
  pairs.append(row)
csvout('segments.csv',segments);csvout('five-pairs.csv',pairs)
# Serial timestamps are observations, not a perfect host/guest clock mapping.
marks={}
for event in events:
 text=event.get('guest_message','');fields=text.split()
 if len(fields)<4 or fields[0]!='CS2_SWITCH':continue
 phase,index,variant=fields[1],int(fields[2]),fields[3]
 row=dict(phase=phase,index=index,variant=variant,host_ns=round(event['host_monotonic']*1e9),guest_monotonic_ns=int(fields[4])if len(fields)>4 else None,guest_realtime_ns=int(fields[5])if len(fields)>5 else None)
 marks[(phase,index)]=row
brackets=[]
for kind,indexes in [('update',range(1,11)),('bootstrap_restore',[0]),('prepared_graph',[0]),('detach',[11])]:
 for index in indexes:
  b,e=marks.get((kind+'_begin',index)),marks.get((kind+'_end',index))
  if b and e:brackets.append(dict(transition=kind,index=index,variant=e['variant'],begin_host_ns=b['host_ns'],end_host_ns=e['host_ns'],host_bracket_ms=(e['host_ns']-b['host_ns'])/1e6,guest_bracket_ms=(e['guest_monotonic_ns']-b['guest_monotonic_ns'])/1e6 if e['guest_monotonic_ns']is not None and b['guest_monotonic_ns']is not None else None))
b,e=marks.get(('bootstrap_begin',0)),marks.get(('bootstrap_restore_begin',0))
if b and e:brackets.insert(0,dict(transition='cold_publication',index=0,variant='upstream',begin_host_ns=b['host_ns'],end_host_ns=e['host_ns'],host_bracket_ms=(e['host_ns']-b['host_ns'])/1e6,guest_bracket_ms=None))

def client_gaps(path):
    samples=json.loads(gzip.decompress(path.read_bytes()));completions=[x[1]for x in samples]
    identity=path.name[len('latencies-'):-len('.json.gz')];rows=[]
    for bracket in brackets:
        b,e=bracket['begin_host_ns'],bracket['end_host_ns'];lo=max(0,bisect.bisect_left(completions,b)-1);hi=min(len(samples),bisect.bisect_right(completions,e)+1)
        gaps=[samples[i][1]-samples[i-1][1]for i in range(max(1,lo),hi)if samples[i-1][1]<=e and samples[i][1]>=b]
        latency=[end-start for start,end in samples[lo:hi]if start<=e and end>=b]
        before=bisect.bisect_right(completions,b)-1;after=bisect.bisect_left(completions,e)
        rows.append(dict(client=identity,transition=bracket['transition'],index=bracket['index'],begin_host_ns=b,end_host_ns=e,max_inter_response_gap_ms=max(gaps)/1e6 if gaps else None,max_inflight_request_ms=max(latency)/1e6 if latency else None,completion_before_ns=completions[before]if before>=0 else None,completion_after_ns=completions[after]if after<len(completions)else None,requests_observed=len(samples)))
    return rows
paths=sorted(a.source.glob('latencies-*.json.gz'))
with ThreadPoolExecutor(max_workers=4)as pool:gaps=[row for group in pool.map(client_gaps,paths)for row in group]
csvout('transition-brackets.csv',brackets);csvout('client-switch-gaps.csv',gaps)
transitions=[]
for b in brackets:
    selected=[r for r in gaps if r['transition']==b['transition']and r['index']==b['index']]
    row=dict(b)
    for key in ('max_inter_response_gap_ms','max_inflight_request_ms'):
        values=[r[key]for r in selected if r[key]is not None];row[key]=max(values)if values else None
    row['clients_with_observations']=sum(r['max_inter_response_gap_ms']is not None for r in selected);transitions.append(row)
csvout('switch-gaps.csv',transitions)
primary=[r for r in pairs if r['application']=='http'and r['side']=='selected'];differences=[r['p99_ms_difference_upstream_minus_baseline']for r in primary if r['p99_ms_difference_upstream_minus_baseline']is not None]
complete=len(differences)==5 and bool(source)and len(segments)==44
outcomes=source.get('passed')is True and controller.get('detach_returncode')==0 and len(controller.get('transitions',[]))==10 and all(r['returncode']==0 for r in controller.get('transitions',[]))
median=statistics.median(differences)if differences else None
decision='KEEP'if complete and outcomes and median<0 else'WITHDRAW'if complete else'INCOMPLETE'
receipts=[]
for entry in source.get('transactions',[]):
 r=entry['receipt'];receipts.append(dict(file=entry['file'],**{k:r.get(k)for k in ('returncode','loaded_programs','linked_entries','restored_entries','linked_operations','restored_operations','publication_error','restoration_error')}))
outcomes=outcomes and source.get('upgrade_executed')is True and bool(receipts) and all(r.get('returncode')==0 and r.get('publication_error')==0 and r.get('restoration_error')==0 for r in receipts)
complete=complete and bool(receipts) and all(all(r.get(k)is not None for k in ('returncode','publication_error','restoration_error'))for r in receipts)
decision='KEEP'if complete and outcomes and median<0 else'WITHDRAW'if complete else'INCOMPLETE'
summary=dict(decision=decision,complete=complete,primary='selected-interface HTTP p99',paired_differences_ms=differences,median_difference_ms=median,original_outcomes_passed=outcomes,segments=len(segments)//4,pairs=5,client_timestamp_files=len(paths),transaction_receipts=receipts,controller={k:controller.get(k)for k in ('functions','operations','transitions','selections','component_loads','policy_loads','segments','detach_returncode','detach_errno','resident_during_baseline')},keys_checked=host.get('keys_checked'),mismatched_keys=host.get('mismatched_keys'),client_errors=host.get('errors'),http_continuity_failures=host.get('http_continuity_failures'),switches=transitions,scope='five disjoint B-U pairs in one boot; same time-ordered sequence, not independent boot replicates; received UART brackets include observation/scheduling latency; response gaps are not isolated kernel pauses')
for name,data in [('summary.json',summary),('source-result.json',source)]: (a.out/name).write_text(json.dumps(data,indent=2)+'\n')
# Small groups retain the entire original run without a single oversized file.
allfiles=[p for p in a.source.rglob('*')if p.is_file()or p.is_symlink()]
groups={}
for path in allfiles:
 rel=path.relative_to(a.source);name=rel.parts[0]
 group='clients-'+name.rsplit('-',1)[-1].split('.')[0]if name.startswith(('latencies-','worker-'))else'metadata'
 groups.setdefault(group,[]).append(path)
def archive(item):
 group,files=item;target=a.out/(group+'.raw.tar.gz')
 with tarfile.open(target,'w:gz',compresslevel=1)as out:
  for path in sorted(files):out.add(path,arcname=str(path.relative_to(a.source)),recursive=False)
 return dict(path=target.name,bytes=target.stat().st_size,files=len(files))
with ThreadPoolExecutor(max_workers=4)as pool:manifest=list(pool.map(archive,groups.items()))
(a.out/'raw-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:summary[k]for k in ('decision','complete','paired_differences_ms','median_difference_ms','original_outcomes_passed','segments','client_timestamp_files')}))
