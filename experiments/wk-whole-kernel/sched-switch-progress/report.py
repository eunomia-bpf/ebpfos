#!/usr/bin/env python3
"""Read bounded actual syscall pairs;request walls are not global pauses."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics
HERE=Path(__file__).resolve().parent
ARMS=['active-forward','sham-forward','sham-reverse','active-reverse','observed-forward']
def rows(raw,arm,name):return list(csv.DictReader(io.StringIO(gzip.decompress((raw/arm/(name+'.gz')).read_bytes()).decode())))
def contained(pair,window):
 return int(window['start_ns'])<=int(pair['begin_ns'])<int(pair['end_ns'])<=int(window['end_ns'])
def overlaps(pair,window):return int(pair['begin_ns'])<int(window['end_ns'])and int(pair['end_ns'])>int(window['start_ns'])
def span(pair):return int(pair['end_ns'])-int(pair['begin_ns'])
def slow_coverage(summary,events):
 assert int(summary['events'])==len(events)<=int(summary['capacity'])
 assert int(summary['dropped'])>=0
 assert {int(r['index'])for r in events}==set(range(len(events)))
 assert all(span(r)>int(summary['threshold_ns'])for r in events)
 return int(summary['dropped'])==0

def collect(raw):
 tables={n:[]for n in ['arms','requests','workers','pairs','worker-windows','baseline','entry-bytes','execution-counts','loads','per-subprogram']}
 for arm in ARMS:
  kind,order=arm.split('-');primary=kind!='observed';assert gzip.decompress((raw/arm/'controller.rc.gz').read_bytes()).strip()==b'0'
  assert all(gzip.decompress((raw/arm/(n+'.gz')).read_bytes()).strip()==b'tsc'for n in ['clock-before','clock-after'])
  summary=rows(raw,arm,'summary.csv');assert len(summary)==1 and summary[0]['errors']=='0'and int(summary[0]['observed'])==(kind=='observed')and int(summary[0]['sham'])==(kind=='sham')
  assert summary[0]['ordinary_call_cost_measured']==summary[0]['new_distinct_names']=='0'
  windows=rows(raw,arm,'windows.csv');assert len(windows)==6 and [int(r['operation'])for r in windows]==list(range(6))
  active=0
  for w in windows:
   op=int(w['operation']);requested=0 if op%3==2 else (2 if op%3==0 else 1)if order=='reverse'else(1 if op%3==0 else 2)
   assert int(w['requested_copy'])==requested and int(w['to'])==(0 if kind=='sham'else requested)and int(w['from'])==active and w['rc']=='0'
   active=int(w['to']);assert int(w['end_ns'])>int(w['start_ns']);w['request_wall_ns']=int(w['end_ns'])-int(w['start_ns'])
   tables['requests'].append(dict(arm=arm,primary=primary,**w))
  assert active==0
  patches=rows(raw,arm,'entry-bytes.csv');assert len(patches)==13
  native=set()
  for p in patches:
   assert p['matched']=='1'and p['function']=='do_sched_yield'
   if int(p['version']):
    word=int(p['word0']);assert word&255==0xe9;displacement=(word>>8)&0xffffffff
    if displacement&0x80000000:displacement-=1<<32
    assert(int(p['trace_address'])+5+displacement)%(1<<64)==int(p['target'])>0
   else:native.add((p['word0'],p['word1']));assert p['target']=='0'
  assert len(native)==1 and patches[-1]['phase']=='restored'and patches[-1]['version']=='0'
  tables['entry-bytes'].extend(dict(arm=arm,**p)for p in patches)
  targets=[]
  for copy in ['first','second']:
   e=rows(raw,arm,copy+'.exports.csv');targets.append(next(r['address']for r in e if r['function']=='do_sched_yield'))
   load=rows(raw,arm,copy+'.load-attempts.csv');assert load[-1]['load_rc']=='0'
   text=gzip.decompress((raw/arm/(copy+'.verifier.gz')).read_bytes()).decode();assert '(limit 1000000)'in text
   tables['loads'].append(dict(arm=arm,copy=copy,function='do_sched_yield',complete_real_body_load_admitted=True,own_body_admitted=True,all_eBPF_closure_complete='unestablished'))
   tables['per-subprogram'].append(dict(arm=arm,copy=copy,root='do_sched_yield',body='do_sched_yield',verdict='admitted',basis='complete load of real emitted bodies admitted'))
   for _,body in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text):
    if body!='do_sched_yield':tables['per-subprogram'].append(dict(arm=arm,copy=copy,root='do_sched_yield',body=body,verdict='admitted',basis='explicit safe-body message'))
  assert len(set(targets))==2
  lifecycle=rows(raw,arm,'lifecycle.csv');assert len(lifecycle)==2 and {r['worker']for r in lifecycle}=={'0','1'}and len({r['pid']for r in lifecycle})==2 and all(int(r['pid'])>0 and r['wait_status']=='0'for r in lifecycle)
  journal=rows(raw,arm,'journal.csv');assert journal[-1]['step']=='release'and journal[-1]['descriptor']=='-1'and journal[-1]['result']=='0'
  workers=rows(raw,arm,'workers.csv');assert len(workers)==2
  pairs=rows(raw,arm,'pairs.csv');events_by_worker={}
  for worker in workers:
   i=worker['worker'];assert i in ['0','1']and worker['syscall']==('sched_yield'if i=='0'else'gettid')and worker['errors']==worker['affinity_rc']=='0'
   assert int(worker['calls'])>0 and worker['cpu_before']==worker['cpu_after']==i
   assert int(worker['start_ns'])<int(worker['end_ns'])
   events=rows(raw,arm,'events-worker'+i+'.csv');assert all(r['worker']==i and r['kind']in ['1','2']for r in events)
   complete=slow_coverage(worker,events);events_by_worker[i]=events
   for r in events:assert int(worker['start_ns'])<=int(r['begin_ns'])<int(r['end_ns'])<=int(worker['end_ns'])
   for label,k in [('call','1'),('gap','2')]:
    begin,end=int(worker['max_'+label+'_begin']),int(worker['max_'+label+'_end']);assert int(worker['start_ns'])<=begin<end<=int(worker['end_ns'])
    if complete and end-begin>int(worker['threshold_ns']):assert any(r['kind']==k and int(r['begin_ns'])==begin and int(r['end_ns'])==end for r in events)
   tables['workers'].append(dict(arm=arm,primary=primary,**worker,complete_slow_event_coverage=complete))
   for w in windows:
    op=w['operation'];pp=[p for p in pairs if p['worker']==i and p['operation']==op];labels={p['phase_labeled_calls']for p in pp};assert len(labels)<=1
    if pp:assert 0<int(next(iter(labels)))<=int(worker['calls'])
    unique={(int(p['begin_ns']),int(p['end_ns']))for p in pp if contained(p,w)}
    for p in pp:tables['pairs'].append(dict(arm=arm,primary=primary,**p,contained_in_request=contained(p,w)))
    overlap=[r for r in events if overlaps(r,w)]
    selected={k:[r for r in overlap if r['kind']==k]for k in ['1','2']}
    maxima={k:max(selected[k],key=span)if selected[k]else None for k in selected}
    tables['worker-windows'].append(dict(arm=arm,primary=primary,worker=i,syscall=worker['syscall'],operation=op,request_from=w['from'],request_to=w['to'],request_wall_ns=w['request_wall_ns'],phase_labeled_calls=next(iter(labels),'0'),retained_pairs=len(pp),distinct_contained_pairs=len(unique),progress_witnessed=bool(unique),complete_slow_event_coverage=complete,threshold_ns=worker['threshold_ns'],overlapping_slow_calls=len(selected['1']),overlapping_slow_gaps=len(selected['2']),largest_retained_call_ns=span(maxima['1'])if maxima['1']else'',call_begin=maxima['1']['begin_ns']if maxima['1']else'',call_end=maxima['1']['end_ns']if maxima['1']else'',largest_retained_gap_ns=span(maxima['2'])if maxima['2']else'',gap_begin=maxima['2']['begin_ns']if maxima['2']else'',gap_end=maxima['2']['end_ns']if maxima['2']else'',scope='sampled complete pairs;observed intervals,not a global pause bound'))
   baseline=[r for r in events if not any(overlaps(r,w)for w in windows)]
   for k,label in [('1','call'),('2','gap')]:
    rr=[r for r in baseline if r['kind']==k];maximum=max(rr,key=span)if rr else None
    tables['baseline'].append(dict(arm=arm,primary=primary,worker=i,kind=label,events_outside_requests=len(rr),largest_retained_ns=span(maximum)if maximum else'',begin_ns=maximum['begin_ns']if maximum else'',end_ns=maximum['end_ns']if maximum else'',complete_slow_event_coverage=complete,threshold_ns=worker['threshold_ns']))
  if kind=='observed':
   attached=rows(raw,arm,'sample-attachments.csv');assert len(attached)==2 and all(r['rc']=='0'for r in attached)
   counts=rows(raw,arm,'call-counts.csv')
   assert all(sum(int(r['calls'])for r in counts if r['version']==v)>0 for v in ['1','2'])
   tables['execution-counts'].extend(dict(arm=arm,**r)for r in counts)
  else:assert not rows(raw,arm,'sample-attachments.csv')
  tables['arms'].append(dict(arm=arm,primary=primary,controller_rc=0,workers=2,operations=6,entry_byte_checks=13,distinct_resident_copies=2,workers_reaped=True,native_restored=True,clock_before='tsc',clock_after='tsc',new_distinct_names=0))
 # The primary cells intentionally exclude the separately instrumented boot.
 groups={}
 for r in tables['worker-windows']:
  if not r['primary']:continue
  kind=r['arm'].split('-')[0];transition=(r['request_from'],r['request_to'])if kind=='active'else('0','0');key=(kind,r['worker'],*transition);groups.setdefault(key,[]).append(r)
 aggregate=[]
 for (kind,worker,before,after),rr in sorted(groups.items()):
  aggregate.append(dict(kind=kind,worker=worker,request_from=before,request_to=after,cells=len(rr),progress_witnessed=sum(r['progress_witnessed']for r in rr),unresolved=sum(not r['progress_witnessed']for r in rr),request_wall_median_ns=statistics.median(r['request_wall_ns']for r in rr),largest_retained_call_ns=max((r['largest_retained_call_ns']for r in rr if r['largest_retained_call_ns']!=''),default=''),largest_retained_gap_ns=max((r['largest_retained_gap_ns']for r in rr if r['largest_retained_gap_ns']!=''),default=''),all_slow_events_retained=all(r['complete_slow_event_coverage']for r in rr)))
 tables['primary-summary']=aggregate
 tables['scope']=[dict(function='do_sched_yield',distinct_source_functions=1,compiled=1,own_body_admitted=1,complete_real_body_load_admitted=1,all_eBPF_closure_complete='unestablished',new_whole_image_links=0,new_scheduler_links=0,new_BusyBox_links=0,ordinary_call_price='not measured here',global_pause_bound='unmeasured',changed_implementation_benefit='unmeasured',PoC8_accepted=False)]
 return tables

def write(out,tables):
 out.mkdir(parents=True,exist_ok=True)
 for name,data in tables.items():
  with(out/(name+'.csv')).open('w')as f:
   q=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');q.writeheader();q.writerows(data)
  assert(out/(name+'.csv')).stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();tables=collect(a.raw);write(a.out,tables);print(json.dumps({k:len(v)for k,v in tables.items()}))
if __name__=='__main__':main()
