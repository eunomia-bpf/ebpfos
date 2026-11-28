"""Summarize and retain the completed original lifecycle cohort, without rerunning it."""
import argparse,collections,csv,gzip,json,math,statistics,tarfile,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
source=json.loads((a.source/'result.json').read_text());rows=source['rows']
NAMES={'nohook_stat_base_main_ns':('native','stat'),'nohook_readdir_base_ns':('native','readdir'),'nohook_lifecycle_ns':('native','lifecycle'),'nohook_open_base_ns':('native','open'),'nohook_access_base_ns':('native','access'),'nohook_exec_base_ns':('native','exec'),'namei_ext_lifecycle_ns':('view','lifecycle'),'namei_ext_stat_main_ns':('view','stat'),'namei_ext_open_main_ns':('view','open'),'namei_ext_access_main_ns':('view','access'),'namei_ext_exec_tool_ns':('view','exec'),'namei_ext_readdir_ws_ns':('view','readdir')}
def quantile(values,p):
 values=sorted(values);position=(len(values)-1)*p;lo=math.floor(position);hi=math.ceil(position);weight=position-lo
 return values[lo]*(1-weight)+values[hi]*weight

def one(row):
 out=Path(row['out']);run=out/'run';events=[json.loads(l)for l in gzip.decompress((run/'observations.jsonl.gz').read_bytes()).splitlines()];groups=collections.defaultdict(list)
 for x in events:
  if x['event']in ['agent-workspace-sample','agent-workspace-lifecycle-sample']:groups[x['metric']].append(x['value'])
 wall={x['metric']:x['value']for x in events if x['event']=='agent-workspace-metric'and x['metric'].endswith('_wall')}
 contention=json.loads((out/'contention.json').read_text());serial=gzip.decompress((out/'run-serial.log.gz').read_bytes());boot=[]
 for name,values in groups.items():
  scope,metric=NAMES[name];wall_ns=wall.get(name+'_wall');boot.append(dict(repetition=row['repetition'],boot_condition=row['condition'],condition='native'if scope=='native'else row['condition'],scope=scope,metric=metric,samples=len(values),p50_ns=quantile(values,.5),p99_ns=quantile(values,.99),mean_inner_ns=statistics.mean(values),minimum_ns=min(values),maximum_ns=max(values),wall_ns=wall_ns,lifecycle_rate_per_second=len(values)*1e9/wall_ns if wall_ns else None,host_samples=contention['host_samples'],host_load1_max=contention['host_load1_max'],host_vcpu_runqueue_wait_ms=contention['host_vcpu_runqueue_wait_ms']))
 detail=dict(row,case_rows=sum(x['event']=='agent-workspace-rq2'for x in events),manifest_rows=sum(x['event']=='agent-workspace-manifest'for x in events),contention=contention,serial_start_marker=b'CASE_REALTIME_START'in serial,serial_end_marker=b'CASE_REALTIME_END'in serial,host_samples_file=(out/'host-contention.jsonl').exists())
 with tarfile.open(a.out/(out.name+'.raw.tar.gz'),'w:gz')as archive:archive.add(out,arcname=out.name)
 return boot,detail
with ThreadPoolExecutor(max_workers=4)as pool:results=list(pool.map(one,rows))
boots=[x for batch,detail in results for x in batch];details=[detail for batch,detail in results]
def csv_write(name,items):
 with (a.out/name).open('w')as stream:
  writer=csv.DictWriter(stream,fieldnames=list(items[0]));writer.writeheader();writer.writerows(items)
csv_write('per-boot.csv',boots)

metrics=['lifecycle','stat','open','access','readdir','exec'];aggregates=[];pairs=[]
for metric in metrics:
 for condition in ['native','ebpfos','overlay']:
  group=[x for x in boots if x['condition']==condition and x['metric']==metric]
  rates=[x['lifecycle_rate_per_second']for x in group if x['lifecycle_rate_per_second']is not None]
  aggregates.append(dict(condition=condition,metric=metric,boots=len(group),samples=sum(x['samples']for x in group),median_boot_p50_ns=statistics.median(x['p50_ns']for x in group),median_boot_p99_ns=statistics.median(x['p99_ns']for x in group),median_lifecycle_rate_per_second=statistics.median(rates)if rates else None))
 for repetition in range(10):
  group={x['condition']:x for x in boots if x['scope']=='view'and x['repetition']==repetition and x['metric']==metric};e,o=group['ebpfos'],group['overlay']
  er,orr=e['lifecycle_rate_per_second'],o['lifecycle_rate_per_second']
  pairs.append(dict(repetition=repetition,first_condition='ebpfos'if repetition%2==0 else'overlay',metric=metric,ebpfos_p50_ns=e['p50_ns'],overlay_p50_ns=o['p50_ns'],ebpfos_p99_ns=e['p99_ns'],overlay_p99_ns=o['p99_ns'],p50_delta_ebpfos_minus_overlay_ns=e['p50_ns']-o['p50_ns'],p99_delta_ebpfos_minus_overlay_ns=e['p99_ns']-o['p99_ns'],p50_ratio_overlay_over_ebpfos=o['p50_ns']/e['p50_ns'],p99_ratio_overlay_over_ebpfos=o['p99_ns']/e['p99_ns'],ebpfos_lifecycle_rate=er,overlay_lifecycle_rate=orr,rate_ratio_ebpfos_over_overlay=er/orr if er and orr else None))
csv_write('summary.csv',aggregates);csv_write('pairs.csv',pairs)
paired=[]
for metric in metrics:
 group=[x for x in pairs if x['metric']==metric]
 paired.append(dict(metric=metric,median_p50_delta_ns=statistics.median(x['p50_delta_ebpfos_minus_overlay_ns']for x in group),median_p99_delta_ns=statistics.median(x['p99_delta_ebpfos_minus_overlay_ns']for x in group),median_p50_ratio_overlay_over_ebpfos=statistics.median(x['p50_ratio_overlay_over_ebpfos']for x in group),median_p99_ratio_overlay_over_ebpfos=statistics.median(x['p99_ratio_overlay_over_ebpfos']for x in group),median_rate_ratio_ebpfos_over_overlay=statistics.median(x['rate_ratio_ebpfos_over_overlay']for x in group)if metric=='lifecycle'else None,order_medians={first:statistics.median(x['p50_ratio_overlay_over_ebpfos']for x in group if x['first_condition']==first)for first in ['ebpfos','overlay']}))
from tools.jobs import HOME,task_states,_owned_processes
trial=HOME/'job-2208/trials/1795848230230121400';receipt=json.loads((trial/'receipt.json').read_text());memory=[json.loads(l)for l in (trial/'memory-limit.jsonl').read_text().splitlines()][-1]
resource={k:memory[k]for k in ['budget_bytes','declared_budget_bytes','returncode','sampled_tree_rss_peak_bytes','sampled_tree_pss_peak_bytes','pss_fallback_processes','aggregate_budget_exceeded']if k in memory};resource['owned_live_members']=len(_owned_processes(json.loads((trial/'owned-processes.json').read_text())))
summary=dict(job=2208,trial='1795848230230121400',queue_state=task_states(HOME)['2208']['status'],receipt_returncode=receipt['returncode'],expected_arms=20,completed_arms=len(rows),nonzero_arms=sum(x['returncode']!=0 for x in rows),failed_observation_rows=sum(len(x.get('failures',[]))for x in rows),case_rows=sum(x['case_rows']for x in details),manifest_rows=sum(x['manifest_rows']for x in details),policy_counter_not_applicable=sum(x['not_applicable']for x in details),host_metadata_missing_arms=sum(x['contention']['host_samples']==0 for x in details),quantile_method='retained analyze.py linear interpolation at (n-1)*p; summary is median of boot quantiles, not pooled p99',lifecycle_rate_definition='sample count / whole loop wall seconds, including pre/postconditions and per-sample JSON logging',native_reference_definition='physical base before view, 20 boots; no HIDE/REDIRECT capability and different phase from view',conditions=aggregates,paired=paired,resource=resource,fuse_available=False,same_process_thread_view_passed=False,complete_four_way_comparison=False,performance_keep_decision=None)
(a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');(a.out/'arms.json').write_text(json.dumps(details,indent=2)+'\n');(a.out/'source-result.json').write_text((a.source/'result.json').read_text())
job=json.loads((a.out/'job.json').read_text());job.update(final_queue_state=summary['queue_state'],completed_arms=len(rows));(a.out/'job.json').write_text(json.dumps(job,indent=2)+'\n')
print(json.dumps(dict(arms=len(rows),failed=summary['failed_observation_rows'],conditions=[x for x in aggregates if x['metric']=='lifecycle'],resource=resource)))
