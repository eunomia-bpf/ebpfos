"""Retain the single original Bazel cohort and its prewritten paired decision."""
import argparse,csv,json,statistics,sys,tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from tools.jobs import HOME,task_states,_owned_processes
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
data=json.loads((a.source/'result.json').read_text());arms=[];samples=[];boots=[];pairs=[];counters=[];capacities=[]
for arm in data['rows']:
 rep,condition=arm['repetition'],arm['condition'];h=arm['host'];pub=arm['publication'];observations=arm['observations']
 for row in observations:
  kind=row.get('event')
  if kind=='build-action-rq2-sample':samples.append(dict(repetition=rep,condition=condition,**{k:v for k,v in row.items()if k not in ('event','condition','repetition')}))
  if kind=='build-action-rq2-policy-counter':counters.append(dict(repetition=rep,condition=condition,counter=row['counter'],value=row['value'],pass_=row['pass']))
  if kind=='build-action-rq2-capacity':capacities.append(dict(repetition=rep,condition=condition,**{k:v for k,v in row.items()if k not in ('event','condition','repetition')}))
 guest=(h.get('guest_cpu_counters')or{}).get('cpu',{})
 arms.append(dict(repetition=rep,condition=condition,order_index=0 if(condition=='ebpfos')==(rep%2==1)else 1,driver_returncode=arm['driver_returncode'],required_outcomes_passed=arm['required_outcomes_passed'],primary_boot_median_action_ms=arm['primary_boot_median_ns']/1e6,host_samples=h['host_samples'],host_load1_max=h['host_load1_max'],host_runqueue_wait_ms=h['host_vcpu_runqueue_wait_ms'],host_observed_span_seconds=h['host_window_seconds'],guest_steal_fraction=guest.get('steal_fraction'),actual_trusted=pub['loaded_programs'].get('trusted',0)if pub else None,actual_verified=pub['loaded_programs'].get('verified',0)if pub else None,linked_entries=pub['linked_entries']if pub else None,restored_entries=pub['restored_entries']if pub else None,publication_error=pub['publication_error']if pub else None,restoration_error=pub['restoration_error']if pub else None))
 for scale in (64,512,2048):
  selected=[x for x in observations if x.get('event')=='build-action-rq2-sample'and x['scale']==scale]
  boots.append(dict(repetition=rep,condition=condition,scale=scale,samples=len(selected),**{metric+'_ms':statistics.median(x[metric+'_ns']for x in selected)/1e6 for metric in ('setup','action','lifecycle')}))
for rep in range(1,11):
 for scale in (64,512,2048):
  e=next(x for x in boots if x['repetition']==rep and x['scale']==scale and x['condition']=='ebpfos');o=next(x for x in boots if x['repetition']==rep and x['scale']==scale and x['condition']=='overlay')
  row=dict(repetition=rep,scale=scale,first_condition='ebpfos'if rep%2 else'overlay')
  for metric in ('setup','action','lifecycle'):
   v,w=e[metric+'_ms'],o[metric+'_ms'];row.update({metric+'_ebpfos_ms':v,metric+'_overlay_ms':w,metric+'_difference_ms':v-w,metric+'_ratio_ebpfos_over_overlay':v/w,metric+'_relative_difference_percent':(v-w)/w*100})
  pairs.append(row)
def csvfile(name,rows):
 with(a.out/name).open('w')as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
for name,rows in [('arms.csv',arms),('samples.csv',samples),('boot-medians.csv',boots),('pairs.csv',pairs),('counters.csv',counters),('capacity.csv',capacities)]:csvfile(name,rows)

trial=HOME/'job-2228/trials/1795853229398915213'
resource=[json.loads(l)for l in(trial/'memory-limit.jsonl').read_text().splitlines()][-1]
resource={k:resource[k]for k in ('budget_bytes','returncode','sampled_tree_rss_peak_bytes','sampled_tree_pss_peak_bytes','pss_fallback_processes','aggregate_budget_exceeded')if k in resource}
resource['owned_live_members']=len(_owned_processes(json.loads((trial/'owned-processes.json').read_text())))
primary=[x for x in pairs if x['scale']==2048];scales=[]
for scale in (64,512,2048):
 selected=[x for x in pairs if x['scale']==scale]
 scales.append(dict(scale=scale,**{metric:dict(ebpfos_median_boot_median_ms=statistics.median(x[metric+'_ebpfos_ms']for x in selected),overlay_median_boot_median_ms=statistics.median(x[metric+'_overlay_ms']for x in selected),median_paired_difference_ms=statistics.median(x[metric+'_difference_ms']for x in selected),median_paired_relative_difference_percent=statistics.median(x[metric+'_relative_difference_percent']for x in selected),median_paired_ratio_ebpfos_over_overlay=statistics.median(x[metric+'_ratio_ebpfos_over_overlay']for x in selected))for metric in ('setup','action','lifecycle')}))
summary=dict(job=2228,trial='1795853229398915213',queue_state=task_states(HOME)['2228']['status'],complete=data['complete'],decision=data['decision'],pairs=10,arms=len(arms),samples=len(samples),bazel_actions=sum(x['actions']for x in samples),all_required_outcomes_passed=all(x['required_outcomes_passed']for x in arms),failed_observations=sum(x.get('pass')is False for r in data['rows']for x in r['observations']),primary_scale=2048,primary_metric='action_ns: release barrier to both actions finished',paired_differences_ms=[x['difference_ns']/1e6 for x in data['pairs']],median_difference_ms=data['median_difference_ns']/1e6,median_paired_relative_difference_percent=statistics.median(x['action_relative_difference_percent']for x in primary),ebpfos_faster_pairs=sum(x['action_difference_ms']<0 for x in primary),published_entries=sum(x['linked_entries']or 0 for x in arms),restored_entries=sum(x['restored_entries']or 0 for x in arms),publication_transactions=sum(x['condition']=='ebpfos'for x in arms),actual_trusted_per_publication=sorted({x['actual_trusted']for x in arms if x['condition']=='ebpfos'}),actual_verified_per_publication=sorted({x['actual_verified']for x in arms if x['condition']=='ebpfos'}),capacity_rows=len(capacities),capacity_all_pass=all(x['pass']for x in capacities),capacity_remaining=sorted({x['remaining']for x in capacities}),counter_rows=len(counters),counter_all_pass=all(x['pass_']for x in counters),host_samples_range=[min(x['host_samples']for x in arms),max(x['host_samples']for x in arms)],host_load1_max_range=[min(x['host_load1_max']for x in arms),max(x['host_load1_max']for x in arms)],host_runqueue_wait_ms_range=[min(x['host_runqueue_wait_ms']for x in arms),max(x['host_runqueue_wait_ms']for x in arms)],resource=resource,scales=scales,rule='median of ten paired differences of primary-scale three-sample boot median action_ns < 0 and retained outcomes; no all-pairs or magnitude gate',limits='native closed-manifest hardlinks/OverlayFS, read-only generated Bazel action; no FUSE or symlink-forest result, no general compile-speed or causal-cost claim; setup/lifecycle secondary, no rerun')
for name,value in [('summary.json',summary),('source-result.json',data)]: (a.out/name).write_text(json.dumps(value,indent=2)+'\n')
# Retain every original arm, including host/guest clocks, output hashes,
# manifests, all publication records and original stdout/stderr.
def archive(arm):
 name=f"repetition-{arm['repetition']:02d}-{arm['condition']}";source=a.source/name;path=a.out/(name+'.raw.tar.gz')
 with tarfile.open(path,'w:gz')as out:out.add(source,arcname=name)
 return dict(path=path.name,bytes=path.stat().st_size)
with ThreadPoolExecutor(max_workers=4)as pool:manifest=list(pool.map(archive,data['rows']))
(a.out/'raw-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(summary))
