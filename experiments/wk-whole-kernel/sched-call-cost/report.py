#!/usr/bin/env python3
"""Validate actual scoped exports and retain matched whole-syscall contrasts."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics,zipfile
ARMS=['active-forward','sham-forward','sham-reverse','active-reverse','observed-forward']
HERE=Path(__file__).resolve().parent

def rows(raw,arm,name):return list(csv.DictReader(io.StringIO(gzip.decompress((raw/arm/(name+'.gz')).read_bytes()).decode())))
def checked_trials(data,kind,order):
 assert len(data)==155
 expected=[0,2 if order=='reverse'else 1,0,1 if order=='reverse'else 2,0]
 for phase,copy in enumerate(expected):
  rr=[r for r in data if int(r['phase'])==phase];assert len(rr)==31 and {int(r['trial'])for r in rr}==set(range(31))
  for r in rr:
   assert int(r['requested_copy'])==copy and int(r['active_copy'])==(0 if kind=='sham'else copy)
   assert int(r['calls'])==8192 and int(r['errors'])==int(r['return_sum'])==0
   assert int(r['cpu_before'])==int(r['cpu_after'])==0
   assert int(r['end_ns'])>int(r['start_ns'])
 return data

def checked_patch(r):
 assert r['matched']=='1'and r['function']=='do_sched_yield'
 if int(r['version']):
  word=int(r['word0']);assert word&255==0xe9
  displacement=(word>>8)&0xffffffff
  if displacement&0x80000000:displacement-=1<<32
  assert (int(r['trace_address'])+5+displacement)%(1<<64)==int(r['target'])>0
 else:assert int(r['target'])==0

def collect(raw):
 tables={n:[]for n in ['arms','trials','phases','contrasts','switches','entry-bytes','execution-counts','loads']}
 for arm in ARMS:
  kind,order=arm.split('-');assert gzip.decompress((raw/arm/'controller.rc.gz').read_bytes()).strip()==b'0'
  assert all(gzip.decompress((raw/arm/(n+'.gz')).read_bytes()).strip()==b'tsc'for n in ['clock-before','clock-after'])
  summary=rows(raw,arm,'summary.csv');assert len(summary)==1;s=summary[0]
  assert int(s['errors'])==0 and int(s['observed'])==(kind=='observed')and int(s['sham'])==(kind=='sham')
  rr=checked_trials(rows(raw,arm,'trials.csv'),kind,order)
  pp=rows(raw,arm,'phases.csv');assert len(pp)==5
  phases={}
  for p in pp:
   phase=int(p['phase']);tt=[t for t in rr if int(t['phase'])==phase];assert len(tt)==31
   assert int(p['errors'])==0 and int(p['warm_calls'])==2048 and int(p['measured_calls'])==253952
   assert all(p[k]==tt[0][k]for k in ['requested_copy','active_copy'])
   costs=[(int(t['end_ns'])-int(t['start_ns']))/int(t['calls'])for t in tt]
   median=statistics.median(costs);phases[phase]=median
   tables['phases'].append(dict(arm=arm,**p,primary=kind!='observed',median_ns_per_syscall=median,p95_trial_average_ns=sorted(costs)[29],minimum_trial_average_ns=min(costs),maximum_trial_average_ns=max(costs)))
  patches=rows(raw,arm,'entry-bytes.csv');assert len(patches)==16
  for p in patches:checked_patch(p)
  restored=[p for p in patches if p['phase']=='restored'];assert len(restored)==1
  native=[p for p in patches if int(p['version'])==0]
  assert len({(p['word0'],p['word1'])for p in native})==1
  exports=[rows(raw,arm,p+'.exports.csv')for p in ['first','second']]
  targets=[next(int(r['address'])for r in e if r['function']=='do_sched_yield')for e in exports];assert len(set(targets))==2
  switches=rows(raw,arm,'switches.csv');assert len(switches)==5
  for sw in switches:
   assert int(sw['rc'])==0 and int(sw['end_ns'])-int(sw['start_ns'])==int(sw['transport_and_switch_ns'])>0
  journal=rows(raw,arm,'journal.csv');assert int(journal[0]['result'])<0 and int(journal[0]['descriptor'])<0
  assert all(int(r['transport_rc'])==0 for r in journal)
  assert journal[-1]['step']=='release'and journal[-1]['result']=='0'and journal[-1]['descriptor']=='-1'
  for copy in ['first','second']:
   ll=rows(raw,arm,copy+'.load-attempts.csv');assert ll and ll[-1]['load_rc']=='0'
   log=gzip.decompress((raw/arm/(copy+'.verifier.gz')).read_bytes()).decode()
   match=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert match and int(match[2])==1000000
   tables['loads'].append(dict(arm=arm,copy=copy,function='do_sched_yield',load_rc=0,processed_insns=int(match[1]),limit=int(match[2]),own_body_admitted=True,complete_real_body_load_admitted=True,all_eBPF_closure_complete='unestablished'))
  if kind!='observed':
   for phase in [1,3]:
    req=next(r['requested_copy']for r in pp if int(r['phase'])==phase);before,after=phases[phase-1],phases[phase+1];reference=(before+after)/2
    tables['contrasts'].append(dict(arm=arm,requested_copy=req,actual_copy=0 if kind=='sham'else req,native_before_ns=before,selected_ns=phases[phase],native_after_ns=after,native_neighbor_mean_ns=reference,delta_ns=phases[phase]-reference,ratio=phases[phase]/reference,measurement='whole sched_yield syscall; not isolated binding'))
  else:
   attachments=rows(raw,arm,'sample-attachments.csv');assert len(attachments)==2 and all(r['rc']=='0'for r in attachments)
   counts=rows(raw,arm,'call-counts.csv')
   for version in ['1','2']:
    total=sum(int(r['calls'])for r in counts if r['version']==version);assert total==256000,(version,total)
   tables['execution-counts']=[dict(arm=arm,**r)for r in counts]
  for label,data in [('trials',rr),('switches',switches),('entry-bytes',patches)]:tables[label].extend(dict(arm=arm,**r)for r in data)
  tables['arms'].append(dict(arm=arm,controller_rc=0,primary=kind!='observed',copies_resident=2,distinct_JIT_targets=len(set(targets)),measured_calls=sum(int(t['calls'])for t in rr),warm_calls=10240,entry_byte_checks=len(patches),restored=True,clock_before='tsc',clock_after='tsc',function='do_sched_yield',new_distinct_linked_names=0))
 tables['scope']=[dict(function='do_sched_yield',module='kernel/sched',compiled=1,own_body_admitted=1,complete_real_body_load_admitted=1,all_eBPF_closure_complete='unestablished',new_whole_image_links=0,new_scheduler_links=0,new_BusyBox_links=0,BusyBox_trace_member=False,PoC8_accepted=False,isolated_binding_cost='unmeasured',changed_implementation_benefit='unmeasured',machine_wide_switching_pause='unmeasured')]
 return tables

def write(out,tables):
 out.mkdir(parents=True,exist_ok=True)
 for name,data in tables.items():
  with(out/(name+'.csv')).open('w')as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert(out/(name+'.csv')).stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();tables=collect(a.raw);write(a.out,tables)
 print(json.dumps({k:len(v)for k,v in tables.items()}))
if __name__=='__main__':main()
