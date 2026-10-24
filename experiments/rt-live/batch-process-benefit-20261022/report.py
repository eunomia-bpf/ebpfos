#!/usr/bin/env python3
"""Check fresh batch publication and matched per-process benefit in the same guests."""
import argparse,csv,gzip,importlib.util,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-batch-process-benefit-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('batch_process_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('batch_process_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
benefit.report(r/'benefit',a.out,observed='receipt-observed',units=(32,400))
with a.out.open()as stream:rows=list(csv.DictReader(stream));columns=list(rows[0])
for row in rows:
 if row['metric']=='checked_queries':row['metric']='checked_page_reads'
 if row['metric']=='new_linked_names':row['value']='2';row['detail']='two priority exports added to this mmap runtime; function names already exercised in earlier RT runs'
 row['detail']=row['detail'].replace('whole SQLite pair','whole page-scan and sparse-read pair')
def add(**values):rows.append({k:values.get(k,'')for k in columns})
pinned.shared_buffers(r/'benefit',add);pinned.pinned_pages(r/'benefit',add)
priority={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'}
comparisons=0
for label in ['receipt-observed','priced-1','priced-2']:
 raw=r/'benefit'/label;plan=value(raw/'plan.json.gz');check_plan(plan,raw);comparisons+=len(plan['compare'])
 replies=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
 assert all(v['errno']==0 for v in replies)
 position=value(r/'benefit'/(label+'-batch-position.json.gz'));assert position['count']==7 and position['publication_before_timed_work']is True
 first=position['first'];before,linked,execution,job,rollback,retired,after=replies[first:first+7]
 assert before['op']=='status'and before['bindings']==[]and before['history_depth']==0
 assert linked['op']=='link'and not linked['partial']and {v['function']for v in linked['functions']}==priority
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in linked['functions'])
 assert {v['function']for v in linked['bindings']}==priority and all(v['version']==1 for v in linked['bindings'])
 assert execution['op']=='exec'and execution['children_drained']and execution['wait_status']==0 and execution['differential']['equal']is True
 assert job['op']=='job_status'and job['running']and job['pid']==next(v['pid']for v in replies if v['op']=='spawn')
 assert rollback['op']=='rollback'and rollback['bindings']==before['bindings']and rollback['history_depth']==before['history_depth']
 assert retired['op']=='retire'and {v['function']for v in retired['retired']}==priority
 old={v['candidate']:v for v in before['programs']};new={v['candidate']:v for v in after['programs']};assert set(old)==set(range(8))and set(new)==set(range(10))
 assert all(v['lookup_errno']==0 for v in old.values())
 for i,v in new.items():assert v['lookup_errno']==(0 if i<8 else -2)and v['resident']is False
 assert replies[first+7]['op']=='offer_view'and replies[first+7]['offered_view']['history']==0
 native=benefit.table(raw,'native','priority.csv');assert benefit.table(raw,'compiled','priority.csv')==native
 assert native==[dict(case=str(i),policy_tests='14',checks='162',attribute_policies='3',normal_threads='1',worker_checks='6',errors='0')for i in range(64)]
 final=[v for v in replies if v['op']=='status'and'programs'in v][-1];assert len(final['programs'])==10 and all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
 named=[]
 for path in(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));names={v['function']for v in exports}&priority
  if not names:continue
  assert len(names)==1;function=next(iter(names));named.append(function)
  log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));text=gzip.decompress(log.read_bytes()).decode();m=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert m
  add(kind='fresh batch',run=label,metric=function+'_verified_instructions',value=m[1],detail='real named load; unchanged verifier limit; evidence='+str(log))
 assert set(named)==priority and len(named)==2
 if label=='receipt-observed':
  counts=benefit.table(raw,'compiled','session-0/call-counts.csv');actual=[v for v in counts if v['function']in priority];assert {v['function']for v in actual}==priority and all(v['version']=='1'for v in actual)
  for function in sorted(priority):
   calls=sum(int(v['calls'])for v in actual if v['function']==function);assert calls>=1792
   add(kind='fresh batch',run=label,metric=function+'_observed_entries',value=calls,detail='all_CPU_rows_summed_including_zero_shards; raw/libc queries, pthread attributes and 64 real worker threads; publication and observers outside timed page work')
  add(kind='report repair',metric='CPU_counter_rows_summed',value=len(actual),detail='raw observed counter table has one row per function and CPU; no extra KVM boot; evidence='+str(raw/'compiled/session-0/call-counts.csv.gz'))
  per_pid=benefit.table(raw,'compiled','session-0/call-counts-pid.csv');assert all(v['version']=='1'and int(v['tgid'])==execution['pid']for v in per_pid if v['function']in priority)
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#7 SMP PREEMPT'in identity
  add(kind='executed kernel',run=label,arm=arm,metric='version',value=identity)
 add(kind='fresh batch',run=label,metric='new_priority_exports_published_and_reclaimed',value=2,detail='two mapping groups retain versions 3/4; producer FDs already closed; publication and priority workload finish before null offer releases timed work')
 assert len(plan['compare'])==52
assert comparisons==156
for label in ['priced-1','priced-2']:
 uniform=min((v for v in rows if v['kind']=='joint completion'and v['run']==label and v['arm']=='compiled'and v['cell']in ['unchanged','eager']and v['metric']=='median_ns'),key=lambda v:float(v['value']))['cell']
 row=next(v for v in rows if v['kind']=='mixed comparison'and v['run']==label and v['metric']=='paired_ratio_median'and v['baseline']==uniform)
 add(kind='current per-process benefit',run=label,arm='compiled',cell='per-process',baseline=uniform,metric='paired_completion_gain_percent',value=100*(1-float(row['value'])),low=100*(1-float(row['high'])),high=100*(1-float(row['low'])),detail='32 matched blocks; 95pct paired bootstrap interval; faster uniform compiled version; publication and priority workload before timed work')
 print(json.dumps(dict(run=label,gain_percent=100*(1-float(row['value'])),low=100*(1-float(row['high'])),high=100*(1-float(row['low'])))))
source_boots=0
for phase in ['pipeline','matched-pipeline','restored-pipeline','layout-pipeline','final-pipeline','explicit-btf-pipeline']:
 summary=r/phase/'summary.json.gz'
 if not summary.exists():continue
 source=value(summary);serials=list((r/phase).rglob('*.serial.gz'));source_boots+=len(serials)
 for serial in serials:assert 'WK_COMPLETE'in gzip.decompress(serial.read_bytes()).decode(errors='replace')
 add(kind='source preparation',metric=phase,value=json.dumps(source,sort_keys=True),detail='recorded_source_KVM_boots='+str(len(serials))+'; evidence='+str(summary))
for key,number in [('native_comparisons',comparisons),('KVM_boots',6+source_boots),('fresh_source_admissions',2),('component_programs_reclaimed_per_guest',10)]:add(kind='combined summary',metric=key,value=number,detail='actual finite source serials plus three separate native/compiled pairs; host input failures have no extra boot credit')
if(r/'pipeline/verified.json.gz').exists():
 for item in value(r/'pipeline/verified.json.gz'):
  assert item['verdict']['verification']==item['verdict']['own_body_verdict']=='not_checked'and item['verdict']['stock_verifier_attempted']is True and item['verdict']['load_verification']=='verifier_failure'
  add(kind='initial source refusal',metric=item['function'],value=item['verdict']['verifier_message'],detail='operation type IDs came from another BTF table; actual verifier attempt refuses operation registration before checking the source body; no admission credit')
assert value(r/'explicit-btf-pipeline/summary.json.gz')==dict(selected=2,compiled=2,admitted=2)
add(kind='framework repair',metric='explicit_BTF_path_honoured',value=1,detail='scoped compiler environment uses the requested filename instead of its directory/vmlinux; regression test also supplies a different neighbouring table')
if(r/'handoff-tests.json.gz').exists():
 tests=value(r/'handoff-tests.json.gz');assert tests['rc']==0
 add(kind='host regression',metric='source_handoff_tests',value='passed',detail='host diagnostics; not execution evidence; evidence='+str(r/'handoff-tests.json.gz'))
metadata=value(r/'source-interface.json.gz')
add(kind='input recovery',metric='kernel_symbols_recovered_in_RAM',value=metadata['restored_symbols'],detail='same boot image; names decoded with vmlinux-to-elf1.2.1; addresses use Linux7.1 PREL32; original allocated sections compared byte for byte; no shared disk image or BTF duplicate')
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==priority
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
