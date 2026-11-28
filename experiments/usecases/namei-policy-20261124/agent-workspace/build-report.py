"""Retain the original five real-build pairs and their prewritten decision."""
import argparse,csv,gzip,hashlib,json,statistics,sys,tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from tools.jobs import HOME,task_states,_owned_processes
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
data=json.loads((a.source/'result.json').read_text());pairs=data['rows'];arms=[];pair_rows=[]
for pair in pairs:
 lower={x['condition']:x for x in pair['guest']['rows']};order=pair['guest']['order']
 for condition in ['ebpfos','overlay']:
  arm=pair['arms'][condition];b,w,h,l,pub=arm['build'],arm['worker'],arm['host'],arm['lifecycle'],arm.get('publication');guest=(h.get('guest_cpu_counters')or{}).get('cpu',{})
  arms.append(dict(pair=pair['pair'],order_index=order.index(condition),condition=condition,build_seconds=b['wall_ns']/1e9,build_returncode=b['returncode'],elf_returncode=b['validation_returncode'],library_bytes=b['library_bytes'],library_sha256=w['product']['sha256'],cgroup=w['cgroup'].strip(),inside_before=w['inside_before']['pass_'],inside_after=w['inside_after']['pass_'],lower_unchanged=lower[condition]['lower_before']==lower[condition]['lower_after'],source_input_sha256=lower[condition]['source_input_sha256'],host_samples=h['host_samples'],host_load1_max=h['host_load1_max'],host_runqueue_wait_ms=h['host_vcpu_runqueue_wait_ms'],host_observed_span_seconds=h.get('host_window_seconds'),guest_steal_fraction=guest.get('steal_fraction'),first_sample_minus_start_ns=h['boundaries'].get('first_sample_minus_start_ns'),last_sample_minus_end_ns=h['boundaries'].get('last_sample_minus_end_ns'),setup_seconds=l['setup_ns']/1e9,total_arm_seconds=l['total_ns']/1e9,remaining_cgroup_pids=len(l['remaining_build_cgroup_pids']),actual_trusted=pub['loaded_programs'].get('trusted',0)if pub else None,actual_verified=pub['loaded_programs'].get('verified',0)if pub else None,linked_entries=pub['linked_entries']if pub else None,restored_entries=pub['restored_entries']if pub else None,publication_error=pub['publication_error']if pub else None,restoration_error=pub['restoration_error']if pub else None))
 e,o=pair['arms']['ebpfos']['build'],pair['arms']['overlay']['build'];pair_rows.append(dict(pair=pair['pair'],first_condition=order[0],ebpfos_seconds=e['wall_ns']/1e9,overlay_seconds=o['wall_ns']/1e9,delta_ebpfos_minus_overlay_seconds=pair['delta_ns']/1e9,ratio_ebpfos_over_overlay=e['wall_ns']/o['wall_ns'],required_outcomes_passed=pair['required_outcomes_passed'],first_arm_slower=pair['arms'][order[0]]['build']['wall_ns']>pair['arms'][order[1]]['build']['wall_ns']))
def write_csv(name,rows):
 with(a.out/name).open('w')as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
write_csv('arms.csv',arms);write_csv('pairs.csv',pair_rows)
def archive(pair):
 source=Path(pair['out']);path=a.out/(source.name+'.raw.tar.gz')
 with tarfile.open(path,'w:gz')as out:out.add(source,arcname=source.name)
 return dict(path=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
with ThreadPoolExecutor(max_workers=4)as pool:manifest=list(pool.map(archive,pairs))
trial=HOME/'job-2211/trials/1795851374357487390';resource=[json.loads(l)for l in(trial/'memory-limit.jsonl').read_text().splitlines()][-1];resource={k:resource[k]for k in ['budget_bytes','returncode','sampled_tree_rss_peak_bytes','sampled_tree_pss_peak_bytes','pss_fallback_processes','aggregate_budget_exceeded']if k in resource};resource['owned_live_members']=len(_owned_processes(json.loads((trial/'owned-processes.json').read_text())))
summary=dict(job=2211,trial='1795851374357487390',queue_state=task_states(HOME)['2211']['status'],pairs=len(pairs),arms=len(arms),same_guest_per_pair=True,same_cgroup=sorted({x['cgroup']for x in arms}),paired_differences_seconds=[x['delta_ebpfos_minus_overlay_seconds']for x in pair_rows],median_difference_seconds=data['median_difference_ns']/1e9,decision=data['decision'],required_outcomes_passed=all(x['required_outcomes_passed']for x in pairs),ebpfos_faster_pairs=sum(x['delta_ebpfos_minus_overlay_seconds']<0 for x in pair_rows),first_arm_slower_pairs=sum(x['first_arm_slower']for x in pair_rows),unique_library_sha256=sorted({x['library_sha256']for x in arms}),unique_source_input_sha256=sorted({x['source_input_sha256']for x in arms}),host_samples_min=min(x['host_samples']for x in arms),host_samples_max=max(x['host_samples']for x in arms),resource=resource,rule='median(eBPFOS minus Overlay build wall_ns)<0 and existing successful build/ELF/view/lower/publication/restoration; no all-five gate',causal_limit='first arm slower in every pair; label difference and order association do not isolate view cost; no rerun')
for name,value in [('summary.json',summary),('raw-manifest.json',manifest),('source-result.json',data)]: (a.out/name).write_text(json.dumps(value,indent=2)+'\n')
print(json.dumps(summary))
