"""Read the common named-link client's workload and command timing tables."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics,zipfile

def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def table(out,name,data,fields=None):
 if not data and not fields:return
 fields=fields or list(data[0]);stream=io.StringIO()
 writer=csv.DictWriter(stream,fields,lineterminator='\n');writer.writeheader()
 header=stream.getvalue().encode();chunks=[];current=bytearray(header)
 for row in data:
  stream.seek(0);stream.truncate();writer.writerow(row);encoded=stream.getvalue().encode()
  if len(header)+len(encoded)>1_000_000:raise ValueError('measurement CSV row exceeds 1 MB: '+name)
  if len(current)+len(encoded)>1_000_000:chunks.append(bytes(current));current=bytearray(header)
  current.extend(encoded)
 chunks.append(bytes(current))
 paths=[]
 for index,chunk in enumerate(chunks,1):
  path=out/(name+(''if len(chunks)==1 else f'-{index:02d}')+'.csv')
  path.write_bytes(chunk);paths.append(path)
 # A shorter replay must not leave rows from the preceding longer extraction.
 for path in out.iterdir():
  if path not in paths and re.fullmatch(re.escape(name)+r'(?:-\d+)?\.csv',path.name):path.unlink()

def table_rows(out,name):
 """Read a plain extract or its numbered parts in their original row order."""
 csv.field_size_limit(max(csv.field_size_limit(),1_000_000))
 single=out/(name+'.csv')
 paths=[single]if single.exists()else sorted((p for p in out.iterdir()if re.fullmatch(re.escape(name)+r'-\d+\.csv',p.name)),key=lambda p:int(p.stem.rsplit('-',1)[1]))
 return [r for path in paths for r in csv.DictReader(io.StringIO(path.read_text()))]

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 if plan.get('resident_reuse') and (plan.get('scope')!='task' or 'phases'in plan or plan.get('evolution')):
  raise ValueError('resident reuse requires the single-candidate task protocol')
 if plan.get('resident_versions')and(not plan.get('phases')or plan.get('resident_reuse')):
  raise ValueError('resident versions require explicit task phases')
 if 'phases'in plan or plan.get('scope')=='task':
  plan.setdefault('phases',[{'name':'native'},{'name':'compiled','catalog':'initial'},{'name':'native'}])
  return report_versions(raw,out,plan)
 clock=plan.get('clock','CLOCK_MONOTONIC_RAW')
 jobs=[];commands=[];summaries=[];phases=[];contrasts=[];command_groups=[]
 for b in sorted((raw/'kvm').iterdir()):
  if not b.is_dir():continue
  assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0,b
  for n in ['clock-before','clock-after']:assert gzip.decompress((b/(n+'.gz')).read_bytes()).strip()==b'tsc'
  summary=rows(b/'measurement-summary.csv.gz')[0];native=summary['native']=='1'
  assert summary['errors']=='0'and summary['clock']==clock
  local=rows(b/'measurement-jobs.csv.gz');expected=plan['rounds']*3*len(plan['workloads'])*(plan['warmups']+plan['samples'])
  assert int(summary['jobs'])==len(local)==expected
  assert [int(r['job'])for r in local]==list(range(expected))
  for r in local:
   assert r['exit_status']=='0'and r['clock']==clock
   assert int(r['end_ns'])-int(r['begin_ns'])==int(r['elapsed_ns'])>0
   assert int(r['linked'])==(not native and r['phase']=='1')
  jobs.extend(dict(arm=b.name,**r)for r in local);summaries.append(dict(arm=b.name,**summary))
  for workload in plan['workloads']:
   name=workload['name'];by_phase={}
   for phase in range(3):
    pop=[r for r in local if r['workload']==name and int(r['phase'])==phase and r['warmup']=='0'];assert len(pop)==plan['rounds']*plan['samples']
    by_phase[phase]=pop;values=[int(r['elapsed_ns'])for r in pop]
    phases.append(dict(arm=b.name,workload=name,phase=phase,linked=int(not native and phase==1),jobs=len(pop),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='full subprocess/application wall; warmups excluded'))
   before=[int(r['elapsed_ns'])for r in by_phase[0]];middle=[int(r['elapsed_ns'])for r in by_phase[1]];after=[int(r['elapsed_ns'])for r in by_phase[2]]
   ratios=[c/min(a,z)for a,c,z in zip(before,middle,after)]
   contrasts.append(dict(arm=b.name,workload=name,middle_is_compiled=int(not native),paired_jobs=len(ratios),paired_ratio_median=statistics.median(ratios),ratio_of_medians=statistics.median(middle)/statistics.median([min(a,z)for a,z in zip(before,after)]),scope='same argv; middle versus faster native neighbors; subprocess wall,not binding-only cost'))
  if not native:
   cc=rows(b/'command-times.csv.gz');assert len(cc)==2+plan['rounds']*3
   replies=[json.loads(l)for l in gzip.decompress((b/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()]
   assert len(replies)==len(cc);last=set()
   for i,(c,r)in enumerate(zip(cc,replies)):
    assert c['clock']==clock and c['errno']=='0'and c['partial']=='0'and c['recovery_pending']=='0'and c['active_matches']=='1'
    assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
    active=set(r['active']);assert active in [set(),set(plan['functions'])]
    kind='cold_verify_link'if i==0 else'warm_link'if active and not last else'restore'if last and not active else'native_noop'
    commands.append(dict(arm=b.name,kind=kind,**c));last=active
   words=rows(b/'server/entry-bytes.csv.gz');assert words and all(r['matched']=='1'for r in words)
 for arm in sorted({r['arm']for r in commands}):
  for kind in sorted({r['kind']for r in commands if r['arm']==arm}):
   v=[int(r['elapsed_ns'])for r in commands if r['arm']==arm and r['kind']==kind]
   command_groups.append(dict(arm=arm,kind=kind,requests=len(v),median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='client IPC plus complete command/journal wall; not isolated switch pause'))
 for name,data in [('measurement-jobs',jobs),('measurement-commands',commands),('measurement-runs',summaries),('measurement-phases',phases),('measurement-contrasts',contrasts),('measurement-command-costs',command_groups)]:table(out,name,data)
 return dict(boots=len(summaries),jobs=len(jobs),commands=len(commands),new_linked_names=0)

def checked_resident_versions(commands,replies,plan,keep=False):
 """Warm phases must select the exact candidates actually loaded in preflight."""
 offered=[p for p in plan['phases']if 'catalog'in p];expected=[]
 for p in offered:expected.extend([('link',p['catalog']),('unlink','')])
 preflight=len(expected)
 for round in range(plan['rounds']):
  order=plan['phases'][::-1]if plan.get('reverse_rounds')and round%2 else plan['phases']
  expected.extend(('link',p['catalog'])if 'catalog'in p else('unlink','')for p in order)
 if plan.get('evolution'):
  choice=next(p for p in plan['phases']if p['name']==plan['evolution']['proposal'])
  expected.extend([('link',choice['catalog'])if keep else('unlink',''),('unlink','')])
 assert len(expected)==len(commands)==len(replies)
 snapshots={};warm=set()
 for index,((operation,catalog),command,reply)in enumerate(zip(expected,commands,replies)):
  assert command['operation']==operation and reply['op']==operation
  if operation!='link':continue
  binding=sorted((r['function'],r['candidate'])for r in reply['bindings'])
  assert [n for n,c in binding]==sorted(plan['functions'])and all(c>=0 for n,c in binding)
  if index<preflight:snapshots[catalog]=binding
  else:
   assert binding==snapshots[catalog],'resident version differs from its preflight candidate'
   assert len(reply['functions'])==len(plan['functions'])and all(r['stage']=='resident'for r in reply['functions']),'warm selection re-offered a candidate'
   warm.add(index)
 return warm

def report_versions(raw,out,plan):
 """Keep candidate selection, measured benefit and charged loop cost separate."""
 clock=plan.get('clock','CLOCK_MONOTONIC_RAW');task=plan.get('scope')=='task';jobs=[];commands=[];runs=[];groups=[];contrasts=[];decisions=[];engagement=[];peers=[]
 from math import isclose
 for boot in sorted((raw/'kvm').iterdir()):
  if not boot.is_dir():continue
  assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
  for n in ['clock-before','clock-after']:assert gzip.decompress((boot/(n+'.gz')).read_bytes()).strip()==b'tsc'
  summary=rows(boot/'measurement-summary.csv.gz')[0];native=summary['native']=='1'
  assert summary['errors']=='0'and summary['clock']==clock
  local=rows(boot/'measurement-jobs.csv.gz');training=plan['rounds']*len(plan['phases'])*len(plan['workloads'])*(plan['samples']+plan['warmups'])
  evolution=plan.get('evolution');future=evolution['future_jobs']if evolution else 0
  assert len(local)==int(summary['jobs'])==training+future
  expected=[]
  for round in range(plan['rounds']):
   order=list(plan['phases']);order=order[::-1]if plan.get('reverse_rounds')and round%2 else order
   for phase,p in enumerate(order):
    for w in plan['workloads']:
     for sample in range(plan['warmups']+plan['samples']):expected.append((round,phase,p['name'],w['name'],int(sample<plan['warmups'])))
  chosen=None
  if evolution:
   d=rows(boot/'measurement-decision.csv.gz')[0];chosen=evolution['proposal']if d['keep']=='1'else'native'
   assert d['clock']==clock and int(d['future_jobs'])==future
   for key in ['proposal','reference','workload']:assert d[key]==evolution[key]
   if 'known_cost_file'in evolution:
    with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:assert int(d['known_cost_ns'])==int(z.read('build/'+evolution['known_cost_file'].lstrip('/')))
   assert int(d['charged_cost_ns'])==int(d['known_cost_ns'])+int(d['predecision_guest_ns'])
   assert d['native']==summary['native']and d['observed']==str(int(boot.name=='counted'))
   expected.extend((plan['rounds'],0,chosen,evolution['workload'],0)for _ in range(future))
  assert [(int(r['round']),int(r['phase']),r['variant'],r['workload'],int(r['warmup']))for r in local]==expected
  for i,r in enumerate(local):
   assert int(r['job'])==i and r['exit_status']=='0'and r['clock']==clock
   assert int(r['end_ns'])-int(r['begin_ns'])==int(r['elapsed_ns'])>0
   assert int(r['linked'])==int(not native and r['variant']!='native')
  jobs.extend(dict(arm=boot.name,**r)for r in local);runs.append(dict(arm=boot.name,**summary))
  for w in plan['workloads']:
   for variant in dict.fromkeys(p['name']for p in plan['phases']):
    pop=[r for r in local[:training]if r['workload']==w['name']and r['variant']==variant and r['warmup']=='0'];values=[int(r['elapsed_ns'])for r in pop]
    groups.append(dict(arm=boot.name,workload=w['name'],variant=variant,jobs=len(pop),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='complete subprocess wall; probe-free pricing is a separate arm'))
  gains=[];credits=[]
  if evolution:
   for round in range(plan['rounds']):
    subset=[r for r in local[:training]if int(r['round'])==round and r['workload']==evolution['workload']and r['warmup']=='0']
    values={v:[int(r['elapsed_ns'])for r in subset if r['variant']==v]for v in ['native',evolution['reference'],evolution['proposal']]}
    for i,p in enumerate(values[evolution['proposal']]):
     n=min(values['native'][i::plan['samples']]);original=values[evolution['reference']][i]
     gain=1-p/min(n,original);gains.append(gain);credits.append(max(0,n-p))
     contrasts.append(dict(arm=boot.name,workload=evolution['workload'],round=round,sample=i,native_ns=n,reference_ns=original,proposal_ns=p,gain=gain,scope='matched full subprocess windows; faster native phase and unchanged candidate required'))
   wins=sum(g>=evolution.get('minimum_gain',.05)for g in gains);gain=statistics.median(gains);credit=statistics.median(credits)*future
   assert int(d['wins'])==wins and int(d['samples'])==len(gains)
   assert isclose(float(d['median_gain']),gain,rel_tol=1e-5,abs_tol=1e-6)
   assert isclose(float(d['projected_credit_ns']),credit,rel_tol=1e-5,abs_tol=1)
   keep=not native and boot.name!='counted'and gain>=evolution.get('minimum_gain',.05)and wins>=evolution.get('minimum_win_fraction',.75)*len(gains)and credit>int(d['charged_cost_ns'])
   assert int(d['keep'])==keep;decisions.append(dict(arm=boot.name,**d))
  if not native:
   cc=rows(boot/'command-times.csv.gz');replies=[json.loads(l)for l in gzip.decompress((boot/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()]
   assert len(cc)==len(replies)==2*sum('catalog'in p for p in plan['phases'])+plan['rounds']*len(plan['phases'])+(2 if evolution else 0)
   last=set();resident_binding=None;reuse=plan.get('resident_reuse',False)
   warm_versions=checked_resident_versions(cc,replies,plan,bool(evolution and d['keep']=='1'))if plan.get('resident_versions')else set()
   for index,(c,r)in enumerate(zip(cc,replies)):
    assert c['clock']==clock and c['errno']=='0'and c['partial']=='0'and c['recovery_pending']=='0'and c['active_matches']=='1'
    assert r['errno']==0 and not r['partial']and not r['recovery_pending']
    active=c['operation']=='link'or(reuse and c['operation']=='rollback')
    assert c['operation']in(['link','unlink','rollback']if reuse else['link','unlink'])
    assert set(r['active'])==(set(plan['functions'])if active else set())
    if reuse and active:
     binding=sorted((v['function'],v['candidate'])for v in r['bindings'])
     if resident_binding is None:resident_binding=binding
     else:assert binding==resident_binding, 'warm selection changed the resident candidate'
    assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
    kind='resident_select'if reuse and c['operation']=='rollback'else'verify_materialize_link'if c['operation']=='link'else('restore'if last else'native_noop')if task else'restore_or_native_noop'
    if index in warm_versions:kind='resident_compose_select'if task else'resident_entry_select'
    commands.append(dict(arm=boot.name,kind=kind,**c));last=set(r['active'])
   if task:
    if reuse:
     assert sum(c['operation']=='link'for c in cc)==1
     assert sum(c['operation']=='rollback'for c in cc)==plan['rounds']
    journal=rows(boot/'server/task-journal.csv.gz');assert journal and all(int(r['result'])>=0 for r in journal)
    selects=[r for r in journal if r['step']=='select'];assert selects and selects[-1]['exports']=='0'and all(r['pending']=='0'for r in selects)
   else:
    words=rows(boot/'server/entry-bytes.csv.gz');assert words and all(r['matched']=='1'for r in words)
  if task:
   stats=checked_task_measurement_boot(boot,plan)
   engagement.extend(dict(arm=boot.name,**r)for r in stats['engagement'])
   peers.extend(dict(arm=boot.name,**r)for r in stats['peers'])
 costs=[]
 for arm in sorted({r['arm']for r in commands}):
  for kind in sorted({r['kind']for r in commands if r['arm']==arm}):
   values=[int(r['elapsed_ns'])for r in commands if r['arm']==arm and r['kind']==kind]
   scope='resident task-view selection plus IPC/journal; no fresh program load; not isolated pause'if plan.get('resident_reuse')and kind=='resident_select'else'actual catalog re-offer/load plus IPC/journal; not warm selection or isolated pause'
   if plan.get('resident_reuse')and kind=='verify_materialize_link':scope='first command including service initialization, verify/materialize/link and IPC/journal; not isolated verifier cost'
   if kind=='resident_compose_select':scope='compose/select a view of already verified resident candidates plus IPC/journal; no fresh program load; not isolated pause'
   if kind=='resident_entry_select':scope='select an already owned verified function version through its entry journal plus IPC/readback; no fresh program load; not isolated pause orordinary-call price'
   if kind in ['restore','native_noop','restore_or_native_noop']:scope='restore native selection or leave it unchanged plus IPC/journal; no fresh program load; not isolated pause'
   costs.append(dict(arm=arm,kind=kind,requests=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope=scope))
 for name,data in [('measurement-jobs',jobs),('measurement-commands',commands),('measurement-runs',runs),('measurement-phases',groups),('measurement-contrasts',contrasts),('measurement-command-costs',costs),('measurement-decisions',decisions),('measurement-task-engagement',engagement),('measurement-peers',peers)]:table(out,name,data)
 result=dict(boots=len(runs),jobs=len(jobs),commands=len(commands),keeps=sum(r['keep']=='1'for r in decisions),new_linked_names=0)
 if task:report_kernel_selection(raw,out,plan)
 else:
  from runtime.link.kernel_switch import report_kernel_switch
  report_kernel_switch(raw,out,plan)
 return result

def report_kernel_selection(raw,out,plan):
 """Read optional cold kfunc spans; never infer a global pause from them."""
 data=[]
 for boot in sorted((raw/'kvm').iterdir()):
  if not boot.is_dir():continue
  path=boot/'server/selection-kernel-times.csv.gz'
  if not path.exists():continue
  for r in rows(path):
   assert r['clock']==plan.get('clock','CLOCK_MONOTONIC_RAW'),'mixed command and kernel timing clocks'
   if r['observed']!='1':
    data.append(dict(arm=boot.name,selection_ns='',clock_pair_ns='',**r));continue
   begin,end=int(r['begin_ns']),int(r['end_ns']);a,b=int(r['clock_begin_ns']),int(r['clock_end_ns'])
   assert 0<a<=b<=begin<=end,'invalid kernel selection clock bracket'
   assert r['control_result']==r['kernel_result'],'kernel selection result differs from command'
   data.append(dict(arm=boot.name,selection_ns=end-begin,clock_pair_ns=b-a,**r))
 if not data:return
 table(out,'measurement-kernel-selections',data)
 costs=[]
 for arm in sorted({r['arm']for r in data}):
  for op in sorted({r['operation']for r in data if r['arm']==arm}):
   pop=[r for r in data if r['arm']==arm and r['operation']==op and r['observed']=='1'and r['control_result']=='0']
   if not pop:continue
   for field in ['selection_ns','clock_pair_ns']:
    values=sorted(int(r[field])for r in pop)
    costs.append(dict(arm=arm,operation=op,window=field,samples=len(values),median_ns=statistics.median(values),p95_ns=values[min(len(values)-1,(95*len(values)+99)//100-1)],min_ns=min(values),max_ns=max(values),clock=pop[0]['clock'],scope='cold in-kernel view-selection kfunc bracket or separate clock-pair control; includes measurement overhead; not a global pause or ordinary-call price'))
 table(out,'measurement-kernel-selection-costs',costs)

def task_observed_versions(boot,plan):
 """New services name each offered execution version; old receipts omit it."""
 offered=[p for p in plan.get('phases',[])if 'catalog'in p]
 if not offered:return {}
 replies=[json.loads(line)for line in gzip.decompress((boot/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()]
 selected=[replies[2*i]for i in range(len(offered))]
 bindings=[b for r in selected for b in r.get('bindings',[])]
 if not any('version'in b for b in bindings):return {}
 assert all('version'in b for b in bindings)
 versions={}
 for phase,reply in zip(offered,selected):
  assert reply['op']=='link'and reply['errno']==0
  current={b['function']:int(b['version'])for b in reply['bindings']}
  assert set(current)==set(plan['functions'])and all(v>0 for v in current.values())
  assert len(current)==len(reply['bindings'])
  if phase['name']in versions:assert current==versions[phase['name']]
  versions[phase['name']]=current
 return versions

def job_interval_counts(boot,job,peer,clock,slots,previous_end):
 """A serial exec interval disambiguates reused PIDs without resetting counters."""
 from collections import Counter
 observation=json.loads(gzip.decompress((boot/('job-'+job['job']+'-counts.json.gz')).read_bytes()))
 assert observation['complete']is True and str(observation['job'])==job['job']and observation['clock']==clock
 begin,end=int(observation['begin_ns']),int(observation['end_ns'])
 assert previous_end<=begin<=int(job['begin_ns'])<int(job['end_ns'])<=end
 if peer:assert begin<=int(peer['begin_ns'])<int(peer['end_ns'])<=end
 aggregate=Counter();by_pid=Counter();counts={};versions={};seen=set()
 for r in observation['calls']:
  slot=int(r['slot']);assert slot in slots and int(r['calls'])>0 and slot not in seen;seen.add(slot)
  aggregate[slots[slot]]+=int(r['calls'])
 seen=set()
 for r in observation['pids']:
  slot=int(r['slot']);assert slot in slots and int(r['tgid'])>0 and int(r['pid'])>0 and int(r['calls'])>0
  function,version=slots[slot];key=(function,version,int(r['pid']));assert key not in seen;seen.add(key)
  group=(function,int(r['tgid']));counts[group]=counts.get(group,0)+int(r['calls']);versions.setdefault(group,set()).add(int(version));by_pid[function,version]+=int(r['calls'])
 assert aggregate==by_pid
 return counts,versions,aggregate,end

def checked_task_measurement_boot(boot,plan):
 """Join real service descendants and unselected peer PIDs to removable counts."""
 jobs=rows(boot/'measurement-jobs.csv.gz');clock=plan.get('clock','CLOCK_MONOTONIC_RAW')
 native=rows(boot/'measurement-summary.csv.gz')[0]['native']=='1';counted=boot.name=='counted'
 pids=[int(r['pid'])for r in jobs];assert all(p>0 for p in pids)and len({r['job']for r in jobs})==len(jobs)
 job_scoped=counted and plan.get('job_counts',False)
 if counted and not job_scoped:assert len(set(pids))==len(pids)
 assert all(r['scope']=='task'for r in jobs)
 if not native:
  replies=[json.loads(line)for line in gzip.decompress((boot/'workload-replies.jsonl.gz').read_bytes()).decode().splitlines()]
  assert len(replies)==len(jobs)
  for job,reply in zip(jobs,replies):assert reply['op']=='exec'and reply['errno']==0 and reply['pid']==int(job['pid'])and reply['wait_status']==0 and reply['children_drained']
 counts={};version_counts={};names=set(plan['functions'])
 versions=task_observed_versions(boot,plan)if counted and not native else {}
 allowed={(function,str(version))for values in versions.values()for function,version in values.items()}
 if counted:
  from collections import Counter
  aggregate=Counter();by_pid=Counter();seen=set()
  for r in rows(boot/'server/call-counts.csv.gz'):aggregate[r['function'],r['version']]+=int(r['calls'])
  assert all(r['rc']=='0'for r in rows(boot/'server/sample-attachments.csv.gz'))
  assert all(r['recursion_misses']=='0'for r in rows(boot/'server/sample-misses.csv.gz'))
  for r in rows(boot/'server/call-counts-pid.csv.gz'):
   assert r['function']in names and ((r['function'],r['version'])in allowed if versions else r['version']=='1')and int(r['tgid'])>0 and int(r['pid'])>0 and int(r['calls'])>=0
   key=(r['function'],r['version'],int(r['pid']));assert key not in seen;seen.add(key)
   group=(r['function'],int(r['tgid']));counts[group]=counts.get(group,0)+int(r['calls']);by_pid[r['function'],r['version']]+=int(r['calls'])
   if int(r['calls']):version_counts.setdefault(group,set()).add(int(r['version']))
  assert aggregate==by_pid and sum(aggregate.values())>0
 from collections import Counter
 slot_labels={};interval_total=Counter();previous_end=0
 if job_scoped:
  for r in rows(boot/'server/sample-attachments.csv.gz'):
   key=int(r['slot']);value=(r['function'],r['version']);assert r['rc']=='0'and value[0]in names
   assert value in allowed if versions else value[1]=='1'
   assert key not in slot_labels or slot_labels[key]==value
   slot_labels[key]=value
 engagement=[];peers=[]
 for job in jobs:
  peer=None
  if plan.get('native_peer'):
   pp=rows(boot/('job-'+job['job']+'-peer-receipt.csv.gz'));assert len(pp)==1;peer=pp[0]
   assert int(peer['pid'])>0 and int(peer['pid'])!=int(job['pid'])and peer['exit_status']=='0'and peer['clock']==clock
   if counted and not job_scoped:assert int(peer['pid'])not in pids
   assert int(peer['end_ns'])-int(peer['begin_ns'])==int(peer['elapsed_ns'])>0
   peers.append(dict(job=job['job'],**peer))
  local_counts,local_versions=counts,version_counts
  if job_scoped:
   local_counts,local_versions,delta,previous_end=job_interval_counts(boot,job,peer,clock,slot_labels,previous_end);interval_total.update(delta)
  for function in sorted(names):
   hits=local_counts.get((function,int(job['pid'])),0)if counted else''
   peer_hits=local_counts.get((function,int(peer['pid'])),0)if counted and peer else''
   if counted:
    if job['linked']=='0':assert hits==0
    elif versions:
     expected=versions[job['variant']][function]
     assert local_versions.get((function,int(job['pid'])),set())<={expected}
    if peer:assert peer_hits==0
   record=dict(job=job['job'],round=job['round'],variant=job['variant'],workload=job['workload'],linked=job['linked'],function=function,pid=job['pid'],compiled_entries=hits,peer_pid=peer['pid']if peer else'',peer_compiled_entries=peer_hits,scope='counted process-group/TGID membership; probe-free rows have no counters')
   if versions:record['execution_version']=versions[job['variant']][function]if job['linked']=='1'else''
   if plan.get('job_counts'):record['count_scope']='serial job interval delta'if counted else'not observed'
   engagement.append(record)
 if job_scoped:assert all(value<=aggregate[key]for key,value in interval_total.items())
 return dict(engagement=engagement,peers=peers)

def report_object_link(raw,out):
 """Check actual object-session admissions without promoting native comparisons."""
 boot=raw/'object-link'
 if gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()!=b'0':
  raise ValueError('object controller failed')
 for name in ['clock-before','clock-after']:
  if gzip.decompress((boot/(name+'.gz')).read_bytes()).strip()!=b'tsc':
   raise ValueError('object session clock changed')
 kernel=gzip.decompress((boot/'kernel.log.gz').read_bytes())
 if any(marker in kernel for marker in [b'BUG:',b'Oops:',b'Kernel panic']):
  raise ValueError('object session kernel fault')
 commands=[json.loads(line) for line in gzip.decompress((raw/'prepared-session.jsonl.gz').read_bytes()).decode().splitlines() if line.strip()]
 replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines() if line.strip()]
 if not commands or len(commands)!=len(replies):raise ValueError('incomplete object session')
 modes={reply.get('mode') for reply in replies}
 if len(modes)!=1 or not modes <= {'protected','native-comparison','verified-comparison','mixed-comparison'}:raise ValueError('unknown object admission mode')
 mode=next(iter(modes));published=verified_published=refused=prepared=composed=composition_refused=0
 for step,(command,reply) in enumerate(zip(commands,replies),1):
  if reply.get('step')!=step or reply.get('errno')!=command.get('expect_errno',0):
   raise ValueError('unexpected object session result')
  if reply.get('changed_function_verification') is not False or reply.get('guard_fault_rollback') is not False:
   raise ValueError('native comparison cannot claim changed-function verification or guard-fault rollback')
  if command['op']=='prepare':
   prepared+=1
   if mode=='mixed-comparison' and (command.get('backend') not in ['native','verified'] or reply.get('backend')!=command['backend']):
    raise ValueError('mixed comparison lost explicit member backend')
   if mode=='protected':
    if reply.get('errno')!=-95 or reply.get('kernel_publications')!=0 or reply.get('descriptor')!=-1 or reply.get('resident_views')!=0:
     raise ValueError('unproved object change entered the protected path')
   if reply.get('errno'):
    if reply.get('kernel_publications')!=0 or reply.get('descriptor')!=-1:
     raise ValueError('refused object batch published a partial view')
    refused+=1
   else:
    if reply.get('kernel_publications')!=1 or reply.get('descriptor',-1)<0:
     raise ValueError('native comparison omitted its actual publication')
    if mode=='verified-comparison' or (mode=='mixed-comparison' and command.get('backend')=='verified'):
     ids=reply.get('program_ids',[])
     if reply.get('replacement_verified') is not True or len(ids)!=len(command.get('bindings',[])) or not ids or any(type(i) is not int or i<=0 for i in ids):
      raise ValueError('verified comparison omitted replacement admission')
     for index in range(len(ids)):
      log=gzip.decompress((boot/('verifier-'+str(step)+'-'+str(index)+'.log.gz')).read_bytes())
      if b'processed ' not in log:raise ValueError('replacement verifier output missing')
     verified_published+=1
    elif mode=='mixed-comparison' and (reply.get('replacement_verified') is not False or reply.get('program_ids')):
     raise ValueError('native member cannot claim BPF verification')
    published+=1
  if command['op']=='compose':
   if reply.get('errno'):
    if reply.get('kernel_publications')!=0 or reply.get('descriptor')!=-1:raise ValueError('refused composition published a partial view')
    composition_refused+=1
   else:
    if mode=='protected' or reply.get('kernel_publications')!=1 or reply.get('descriptor',-1)<0 or reply.get('functions',0)<=0:raise ValueError('invalid composed publication')
    composed+=1
 result=dict(mode=mode,prepared_batches=prepared,native_publications=published-verified_published,
             verified_publications=verified_published,refused_batches=refused,
             changed_function_verification=0,guard_fault_rollback=0,controller_exit=0)
 if mode=='mixed-comparison':result.update(composed_views=composed,refused_compositions=composition_refused)
 out.mkdir(parents=True,exist_ok=True);table(out,'results',[result]);return result

def report_object_check(raw,out):
 result=report_object_link(raw/'run',out)
 if result['mode']!='verified-comparison' or result['verified_publications']!=2 or result['refused_batches']!=1:
  raise ValueError('unexpected verified object test admissions')
 rows=[]
 for name,version in [('seven',7),('nine',9),('global',0)]:
  rows_in=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'run/object-link'/(name+'.csv.gz')).read_bytes()).decode())))
  if len(rows_in)!=1:raise ValueError('object workload missing')
  row={key:int(value) for key,value in rows_in[0].items()}
  if row!=dict(version=version,calls=131072,worker_existing=version,worker_new_global=0,errors=0):
   raise ValueError('object callback or worker differential failed')
  rows.append(dict(mode='verified-comparison',scope=name,**row))
 fields=['scope',*result.keys(),'version','calls','worker_existing','worker_new_global','errors']
 table(out,'results',[dict(scope='admission',**result),*rows],fields);return result

def report_object_retirement(raw,out,regression=None):
 """Check failed-trial binding rollback and code ownership in the KVM test."""
 result=report_object_link(raw/'run',out)
 if result['mode']!='verified-comparison' or result['verified_publications']!=2 or result['refused_batches']!=1:
  raise ValueError('unexpected object retirement admissions')
 boot=raw/'run/object-link'
 replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 failed=[row for row in replies if row.get('binding_revoked')]
 if len(failed)!=1 or failed[0].get('errno')!=-10 or failed[0].get('rollback_errno')!=0:
  raise ValueError('failed object trial did not revoke its binding')
 if failed[0].get('rollback_scope')!='future_object_dispatch; old callbacks and shared writes are retained':
  raise ValueError('object rollback scope missing')
 if len([row for row in replies if row['errno']==-130])!=1:
  raise ValueError('revoked object view was reused')
 statuses=[(row.get('name'),row.get('programs_alive'),row.get('programs')) for row in replies if row['op']=='status']
 if statuses!=[('seven',1,1),('seven',0,1),('nine',0,1)]:
  raise ValueError('object code lease did not survive queued work or retire after close')
 rows=[]
 for name,version,saved in [('held',0,7),('peer',9,-1),('global',0,-1),('after',0,-1)]:
  values=list(csv.DictReader(io.StringIO(gzip.decompress((boot/(name+'.csv.gz')).read_bytes()).decode())))
  expected=dict(version=version,calls=131072,saved_callback=saved,errors=0)
  if len(values)!=1 or {key:int(value) for key,value in values[0].items()}!=expected:
   raise ValueError('object retirement callback differential failed: '+name)
  rows.append(dict(scope=name,**expected))
 fault=list(csv.DictReader(io.StringIO(gzip.decompress((boot/'fault.csv.gz').read_bytes()).decode())))
 if fault!=[dict(result='-1',errno='14')]:raise ValueError('explicit device fault missing')
 fields=['scope',*result.keys(),'version','calls','saved_callback','errors','programs_alive','programs','binding_revoked','revocation_ns']
 statuses=[dict(scope='held_code' if i==0 else 'released_'+name,programs_alive=alive,programs=count) for i,(name,alive,count) in enumerate(statuses)]
 if regression is not None:
  extracted=regression/'retirement-extract'
  prior=report_object_check(regression,extracted)
  calls=sum(int(row['calls']) for row in table_rows(extracted,'results') if row['calls'])
  rows.append(dict(scope='original_object_test',**prior,calls=calls,errors=0))
 table(out,'results',[dict(scope='admission',**result),dict(scope='failed_trial',binding_revoked=1,revocation_ns=failed[0].get('revocation_ns')),*statuses,*rows],fields)
 return result

def report_mixed_component(raw,out,verified_fields=False,retained_controls=None,additional_runs=(),application_only=False):
 """File component trust, application work and whole-view fault revocation."""
 out.mkdir(parents=True,exist_ok=True)
 records=[];apps=[];all_ratios={};calls=0
 def add(metric,value,unit,scope):records.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 runs=[('initial',raw/'benefit-current/run'),('final',raw/'benefit-repeat/run')] if verified_fields else [('initial',raw/'run'),('final',raw/'run-a/run')]
 runs.extend((f'additional-{i+1}',run)for i,run in enumerate(additional_runs))
 for label,run in runs:
  boot=run/'object-link'
  clocks=[gzip.decompress((boot/(phase+'.gz')).read_bytes()).strip()for phase in ['clock-before','clock-after']]
  assert clocks[0]==clocks[1], 'guest clock changed during application measurement'
  admission=report_object_link(run,raw/('measurement-'+label))
  assert (admission['native_publications'],admission['verified_publications'])==((0,4) if verified_fields else (2,2))
  if not verified_fields:assert admission['refused_compositions']==1
  boot=run/'object-link';replies=[json.loads(l) for l in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
  prepared={r['name']:r for r in replies if r['op']=='prepare'}
  assert prepared['base']['reason']=='shared_state_effects_within_contract' and prepared['base']['backend']==('verified' if verified_fields else 'native') and prepared['base']['replacement_verified']==verified_fields
  assert all(prepared[n]['backend']=='verified' and prepared[n]['replacement_verified'] for n in ['good-code','fault-code'])
  duplicate=next(r for r in replies if r.get('name')=='duplicate');assert duplicate['errno']==-76 and duplicate['kernel_publications']==0
  for n in ['candidate','fault']:
   composed=next(r for r in replies if r['op']=='compose' and r['name']==n);assert composed['functions']==2 and composed['kernel_publications']==1
  for n in (['same','base','good-code','fault-code'] if verified_fields else ['good-code','fault-code']):
   log=gzip.decompress((boot/('verifier-'+str(prepared[n]['step'])+'-0.log.gz')).read_bytes()).decode()
   assert 'limit 1000000' in log
   add('verified_member_processed',int(re.search(r'processed (\d+) insns',log)[1]),'instructions',label+' '+n+('; existing L1 field permissions, unchanged verifier rules and limits' if verified_fields else '; native seek policy is not verifier-proved'))
  if verified_fields:
   for name in ['same','base']:
    fields=rows(boot/('fields-'+str(prepared[name]['step'])+'-0.csv.gz'));assert len(fields)==1 and fields[0]['function']=='1' and fields[0]['offset']=='104' and fields[0]['size']=='8'
    add('source_field_permissions',1,'fields',label+' '+name+'; original source file-position store; active function1 only, offset104/size8')
  held={name:rows(boot/('held-'+name+'.csv.gz')) for name in ['fault','candidate']}
  for name,values in held.items():
   assert len(values)==3 and len({(r['pid'],r['file']) for r in values})==1 and all(r['phase']==str(i) and r['errors']=='0' for i,r in enumerate(values))
   assert [r['seek_before'] for r in values]==(['7','7','0'] if name=='fault' else ['7']*3)
   assert [r['seek_after'] for r in values]==(['7','0','0'] if name=='fault' else ['7']*3)
   assert [r['write_errno'] for r in values]==(['0','40','0'] if name=='fault' else ['0','5','5'])
   assert [r['recovered_write'] for r in values]==(['0','1','1'] if name=='fault' else ['0','-1','-1'])
   calls+=sum(int(r['calls']) for r in values)
  fault=held['fault'][1];peer=held['candidate'][1]
  assert max(int(fault['begin_ns']),int(peer['begin_ns']))<min(int(fault['end_ns']),int(peer['end_ns']))
  add('guard_fault_elapsed_ms',(int(fault['end_ns'])-int(fault['begin_ns']))/1e6,'ms',label+'; held file returns ELOOP and both seek/write slots restore; healthy peer overlaps')
  assert not any(r.get('binding_revoked') for r in replies)
  if not verified_fields:assert rows(boot/'pinned.csv.gz')[0]['module_error']=='-11' and rows(boot/'unload.csv.gz')[0]['module_error']=='0'
  for path in boot.glob('*.csv.gz'):
   for row in rows(path):
    if row.get('phase')=='application':apps.append(dict(boot=label,**row))
  for name in ['native','candidate']:
   trace=gzip.decompress((boot/('trace-'+name+'.txt.gz')).read_bytes()).decode()
   assert trace.count('lseek(1, 64, SEEK_CUR)')==16 and '+++ exited with 0 +++' in trace
  if label=='final':
   statuses=[(r['name'],r['code_units_alive'],r['programs_alive'],r.get('modules_alive',0)) for r in replies if r['op']=='status']
   assert statuses==([('base',1,1,0),('same',2,2,0),('candidate',2,2,0),('fault',2,2,0),('fault',0,0,0),('candidate',0,0,0)] if verified_fields else [('same',2,1,1),('candidate',2,1,1),('fault',2,1,1),('fault',1,0,1),('candidate',1,0,1),('fault',0,0,0),('candidate',0,0,0)])
   registry=json.loads(gzip.decompress((boot/'source-registry.json.gz').read_bytes()))
   assert not registry['leases'] and len(registry['contracts'])==2 and all(r['owner']=='' for r in registry['contracts'])
 assert len(apps)==48*len(runs) and all(r['errors']=='0' for r in apps)
 pairs={}
 for r in apps:pairs.setdefault((r['boot'],r['round']),{})[r['tag']]=r
 for (boot,tag),members in sorted(pairs.items()):
  assert len(members)==2
  left,right=('native','candidate') if 'candidate' in members and 'native' in members else ('native','same') if 'native' in members else ('same','candidate')
  a,b=members[left],members[right]
  assert all(a[k]==b[k] for k in ['jobs','block_bytes','blocks_per_job'])
  assert min(int(a['end_ns']),int(b['end_ns']))>max(int(a['begin_ns']),int(b['begin_ns']))
  ratio=(int(b['end_ns'])-int(b['begin_ns']))/(int(a['end_ns'])-int(a['begin_ns']))
  key=(boot,left,right,int(a['jobs']),int(a['block_bytes']));all_ratios.setdefault(key,[]).append(ratio)
  add('application_pair_ratio',ratio,'right/left wall',f'{boot} {left}/{right}; jobs={a["jobs"]}; block={a["block_bytes"]}; round={tag}; same work, overlapping groups')
 for key,values in sorted(all_ratios.items()):
  assert len(values)==4
  boot,left,right,jobs,block=key
  add('application_ratio_median',statistics.median(values),'right/left wall',f'{boot} {left}/{right}; jobs={jobs}; block={block}; four counterbalanced pairs; '+('all changed members verifier-admitted' if verified_fields else 'native policy trusted'))
 if application_only:
  assert verified_fields
  controls=rows(raw/'entry-controls.csv.gz');retained=rows(raw/'retained-controls.csv.gz')
  assert len(controls)==19 and all(row['complete']=='1' for row in controls)
  assert all(row['passed']=='1' and row['identical']=='1' for row in retained)
  linux=table_rows(raw/'linux-after','pairs')
  assert len(linux)==2 and all(row['allowed']=='1' and row['reference_allowed']=='0' for row in linux)
  add('configured_linux_pairs_allowed',len(linux),'pairs','same full configured Linux source pairs: previous shared reader refused both; refined reader and RT host preflight admit both')
  add('source_entry_controls',len(controls),'controls','current shared reader; unrelated native tables allow entry returns, escaped callbacks and full-source returns remain exact')
  add('retained_effect_fixtures',len(retained),'fixtures','current and previous shared readers produce byte-identical reports and host verdicts')
  jobs=sum(int(row['jobs']) for row in apps)
  add('gnu_dd_jobs',jobs,'jobs','fresh KVM application runs with the current shared effects reader; zero errors')
  add('held_file_calls',calls,'calls','same PID/file through whole-view fault revocation; healthy peer retains its component')
  add('in_call_component_revocations',len(runs),'views','checked I/O loop restores both held-file methods; zero supervisor revocations')
  add('final_programs_alive',0,'programs','overwritten code retires after parent close; final file close releases every source/code lease')
  table(out,'results',records,['metric','value','unit','scope'])
  return dict(gnu_dd_jobs=jobs,held_file_calls=calls,in_call_revocations=len(runs),source_controls=len(controls),retained_fixtures=len(retained))
 if verified_fields:
  control_root=retained_controls or raw
  before=report_object_link(control_root/'before',raw/'measurement-before');assert before['verified_publications']==0 and before['refused_batches']==2
  after_run=control_root/'after-final';after=report_object_link(after_run,raw/'measurement-after');assert after['verified_publications']==2 and after['refused_batches']==0
  for index in [0,1]:assert gzip.decompress((control_root/('before/candidate-'+str(index)+'.o.gz')).read_bytes())==gzip.decompress((after_run/('candidate-'+str(index)+'.o.gz')).read_bytes())
  controls=rows(after_run/'object-link/field-controls.csv.gz');assert len(controls)==7 and all(r['errno']==r['expected_errno'] for r in controls)
  host=json.loads((control_root/'field-consumer.json').read_text());assert host==dict(controls=13,passed=True)
  verification=json.loads((control_root/'verification.json').read_text());assert verification['host_controls']==42 and verification['prior_runtime_controls']==29 and all(r['body_unchanged'] for r in verification['body_checks'])
  protected=report_object_link(control_root/'protected',raw/'measurement-protected');assert protected['prepared_batches']==2 and protected['native_publications']==protected['verified_publications']==0
  range_admission=report_object_link(control_root/'range/run',raw/'measurement-range');assert range_admission['verified_publications']==range_admission['refused_batches']==2
  range_boot=control_root/'range/run/object-link';range_replies=[json.loads(l) for l in gzip.decompress((range_boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
  offers={r['name']:r for r in range_replies if r['op']=='prepare'}
  assert offers['write']['errno']==-91 and offers['write']['reason']=='source_effects_differ' and offers['wrong-producer']['errno']==-13
  assert b'type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_' in gzip.decompress((range_boot/'verifier-2-0.log.gz').read_bytes())
  samples=[r for name in ['held','global-0','same-0','same-1','global-1','after'] for r in rows(range_boot/(name+'.csv.gz'))]
  assert len(samples)==185 and all(r['errors']=='0' and r['calls']=='100000' for r in samples)
  for metric,value,unit,scope in [
   ('gnu_dd_jobs',sum(int(r['jobs'])for r in apps),'jobs',str(len(runs))+' KVM boots; all changed component members verified with existing L1 source permissions; zero application errors'),
   ('held_file_calls',calls,'calls','same PID/file across both-slot fault revocation; healthy peer retains its two verified methods'),
   ('in_call_component_revocations',len(runs),'views','effect-free checked I/O loop revokes the complete component; earlier permitted position writes are retained'),
   ('source_field_consumer_controls',13,'controls','canonical U effects consumed; invalid offsets, type, argument, width, qualifiers and unresolved sources refuse'),
   ('host_controls',42,'controls','13 source-field consumer controls plus29 prior admission, retirement and application-report controls'),
   ('source_bodies_unchanged',3,'functions','LLVM comparison preserves both seek bodies and the I/O body; only the iterator load wrapper return changes'),
   ('kernel_load_controls',7,'loads','six invalid permission/context variants refuse; exact original field declaration admits'),
   ('source_range_refused',-91,'errno','memory-safe field store17 exceeds original range0; refused before load/publication'),
   ('typed_caller_refused',-13,'errno','a field declaration cannot make map storage a typed live file'),
   ('protected_admission_refused',-95,'errno','existing protected policy stays closed'),
   ('field_writer_regression_calls',18500000,'calls','fresh null_lseek original/private/native comparisons; zero errors'),
   ('changed_functions_per_component',2,'functions','only seek policy and I/O callback; every other method stays at its global entry'),
   ('final_programs_alive',0,'programs','copied member leases survive parent-close; unused overwritten graph retires immediately; all release after file close'),
   ('supervisor_revocations',0,'calls','file fault revokes in the verified callback')
  ]:
   if retained_controls and metric in {'source_field_consumer_controls','host_controls','source_bodies_unchanged','kernel_load_controls','source_range_refused','typed_caller_refused','protected_admission_refused','field_writer_regression_calls'}:
    scope='retained controls from '+str(control_root)+'; '+scope
   add(metric,value,unit,scope)
  table(out,'results',records,['metric','value','unit','scope'])
  return dict(gnu_dd_jobs=sum(int(r['jobs'])for r in apps),held_file_calls=calls,in_call_revocations=len(runs),native_members=0,source_controls=13,load_controls=7,regression_calls=18500000)
 preflight=raw/'write-preflight/run';refusal=report_object_link(preflight,raw/'measurement-preflight');assert refusal['refused_batches']==2 and refusal['verified_publications']==0
 for step in [2,3]:assert b'only read is supported' in gzip.decompress((preflight/('object-link/verifier-'+str(step)+'-0.log.gz')).read_bytes())
 protected=raw/'protected';report_object_link(protected,raw/'measurement-protected')
 refusal=json.loads(gzip.decompress((protected/'object-link/object-session.jsonl.gz').read_bytes()).decode());assert refusal['errno']==-95 and refusal['kernel_publications']==0
 tests=json.loads((raw/'verification.json').read_text());assert tests['host_controls']==29 and tests['passed']
 add('gnu_dd_jobs',sum(int(r['jobs']) for r in apps),'jobs','two KVM boots; two-worker benefit/native-private control and one-worker controls; all zero errors')
 add('held_file_calls',calls,'calls','same PID/file across before/fault/after; healthy peer preserves both changed members')
 add('in_call_component_revocations',2,'views','checked I/O fault revokes its entire mixed view; no supervisor revoke')
 add('changed_functions_per_component',2,'functions','one native seek policy and one verified I/O callback; remaining methods use global entries')
 add('duplicate_import_refusal',-76,'errno','kernel refuses duplicate composition before publication; parents remain usable')
 add('protected_composition_refusal',-95,'errno','mixed comparison does not enter protected admission')
 add('direct_policy_store_refusals',2,'versions','original and guarded-policy typed BPF store still refuse; no verifier change or write grant')
 add('final_programs_alive',0,'programs','after held files close; module remains loaded until ordinary unload')
 add('final_code_units_alive',0,'units','after module unload, program and module BTF IDs absent; original source registry owners retire')
 add('host_controls',tests['host_controls'],'controls','admission/retirement/application-report controls; includes six mixed-trust and protected-composition counterexamples')
 regression=raw/'typed-regression/run';admitted=report_object_link(regression,raw/'measurement-typed-regression')
 assert admitted['verified_publications']==2 and admitted['refused_batches']==2
 samples=[r for name in ['held','global-0','same-0','same-1','global-1','after'] for r in rows(regression/('object-link/'+name+'.csv.gz'))]
 assert len(samples)==185 and all(r['errors']=='0' and r['calls']=='100000' for r in samples)
 add('typed_file_regression_calls',sum(int(r['calls']) for r in samples),'calls','fresh legacy verified-comparison workload and enlarged shared request; zero errors')
 table(out,'results',records,['metric','value','unit','scope'])
 return dict(gnu_dd_jobs=sum(int(r['jobs']) for r in apps),held_file_calls=calls,in_call_revocations=2,supervisor_revocations=0,host_controls=tests['host_controls'],regression_calls=18500000)

def report_typed_file_views(raw,prior,out):
 """Actual native file pointers satisfy independently checked source bodies."""
 out.mkdir(parents=True,exist_ok=True);records=[]
 def add(metric,value,unit,scope):records.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 admission=report_object_link(raw/'final/run',out);boot=raw/'final/run/object-link'
 assert admission['mode']=='verified-comparison' and admission['verified_publications']==2 and admission['refused_batches']==2
 replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 prepared={r['name']:r for r in replies if r['op']=='prepare'}
 assert all(prepared[n]['replacement_verified'] and prepared[n]['reason']=='shared_state_effects_equal' for n in ['same','seven'])
 assert prepared['wrong-producer']['errno']==-13 and prepared['wrong-producer']['kernel_publications']==0
 assert prepared['write']['errno']==-91 and prepared['write']['kernel_publications']==0 and prepared['write']['reason']=='source_effects_differ'
 for name in ['same','seven']:
  step=prepared[name]['step'];log=gzip.decompress((boot/('verifier-'+str(step)+'-0.log.gz')).read_bytes()).decode()
  assert "('noop_llseek') is safe for any args that match its prototype" in log and 'limit 1000000' in log
  count=int(re.search(r'processed (\d+) insns',log)[1]);add('stock_verifier_instructions',count,'processed',name+'; independent global body and actual typed file caller; unchanged one-million limit')
 wrong=gzip.decompress((boot/('verifier-'+str(prepared['wrong-producer']['step'])+'-0.log.gz')).read_bytes()).decode()
 assert 'type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_' in wrong
 statuses=[r['programs_alive'] for r in replies if r['op']=='status'];assert statuses==[1,0]
 for index in [0,1]:
  source=json.loads(gzip.decompress((raw/('final/run/source-effect-'+str(index)+'.json.gz')).read_bytes()));assert source['complete']
  events=[event for block in source['definitions']['$entry']['blocks'] for event in block['events']]
  assert len(events)==1 and events[0]['kind']=='read' and events[0]['address'].startswith('field(arg0:%struct.file = ')
 add('verified_views_published',2,'views','same source and changed return; file-position read preserved; no compiler-inserted runtime checks')
 add('wrong_memory_caller_refused',-13,'errno','map value cannot meet the typed native file requirement; zero publication')
 add('added_shared_write_refused',-91,'errno','shared U source checker refuses file-position write before publication')
 add('held_file_programs_alive',statuses[0],'programs','controller views closed and process selection cleared; file retains its code')
 add('after_final_close_programs_alive',statuses[1],'programs','final callback completes; last file closes; no permanent witness pin')
 total=0;prices={}
 for name,count,expected in [('held',80,7),('global-0',21,0),('same-0',21,0),('same-1',21,0),('global-1',21,0),('after',21,0)]:
  samples=rows(boot/(name+'.csv.gz'));assert len(samples)==count
  assert all(r['sample']==str(i) and r['version']==str(expected) and r['errors']=='0' and r['calls']=='100000' and int(r['end_ns'])>int(r['begin_ns']) for i,r in enumerate(samples))
  calls=sum(int(r['calls']) for r in samples);total+=calls
  add('file_calls',calls,'calls',name+'; real /dev/urandom file; ordinary lseek after task selection cleared')
  prices[name]=statistics.median((int(r['end_ns'])-int(r['begin_ns']))/int(r['calls']) for r in samples)
 for round in range(2):
  for arm in ['global','same']:add('lseek_median_ns',prices[arm+'-'+str(round)],'ns/call',arm+' round '+str(round)+'; complete syscall, 21 samples; order counterbalanced; not isolated callback cost')
 assert rows(boot/'unrelated.csv.gz')==[dict(regular_seek='0',regular_read='64',path_seek='-1',path_errno='9')]
 controls=list(csv.DictReader((raw/'controls/controls.csv').open()));assert len(controls)==10 and all(r['passed']=='1' for r in controls)
 add('compiler_layout_controls',len(controls),'controls','host diagnostics; complete layout, offset, member/type identity, explicit source contract and native entry; accepted source body unchanged')
 old=prior/'verified-final/object-link';old_replies=[json.loads(line) for line in gzip.decompress((old/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 assert old_replies[-1]['errno']==-22 and old_replies[-1]['kernel_publications']==0
 add('prior_fixed_memory_refusal',-22,'errno','same kernel and changed source; old compiler lacked typed native entry precondition')
 add('total_file_calls',total,'calls','zero mismatches; no real-fix or application speedup claim')
 table(out,'results',records,['metric','value','unit','scope']);return dict(file_calls=total,verified_publications=2,source_refusals=1,invalid_callers_refused=1,compiler_controls=len(controls))

def report_memory_device_views(raw,prior,out):
 """Memory-device operations bind after driver open; native reads remain shared."""
 records=[]
 def add(metric,value,unit,scope):records.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 before=raw/'before/run/object-link';boot=raw/'memory-current/object-link'
 previous=rows(before/'held.csv.gz');assert len(previous)==1 and previous[0]['errors']==previous[0]['calls']=='100000'
 assert rows(before/'pinned.csv.gz')[0]['module_error']=='0'
 admission=report_object_link(raw/'memory-current',out)
 assert admission['mode']=='native-comparison' and admission['native_publications']==2 and admission['refused_batches']==1
 replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 prepared={r['name']:r for r in replies if r['op']=='prepare'}
 assert [(prepared[n]['errno'],prepared[n]['compared_versions']) for n in ['same','seven','write']]==[(0,1),(0,2),(-91,1)]
 assert prepared['write']['reason']=='source_effects_differ' and prepared['write']['kernel_publications']==0
 for index in [0,1]:
  value=json.loads(gzip.decompress((raw/('memory-current/source-effect-'+str(index)+'.json.gz')).read_bytes()));assert value['complete']
  events=[event for block in value['definitions']['$entry']['blocks'] for event in block['events']]
  assert len(events)==1 and events[0]['kind']=='read' and events[0]['address'].startswith('field(arg0:%struct.file = ')
  add('shared_source_reads',len(events),'events','global' if index==0 else 'private; actual U-derived file-field read; no source write or protocol change')
 total=0
 for name,count,expected in [('held',80,7),('global-0',21,0),('same-0',21,0),('same-1',21,0),('global-1',21,0),('after',21,0)]:
  samples=rows(boot/(name+'.csv.gz'));assert len(samples)==count
  assert all(r['sample']==str(i) and r['version']==str(expected) and r['errors']=='0' and r['calls']=='100000' and int(r['end_ns'])>int(r['begin_ns']) for i,r in enumerate(samples))
  calls=sum(int(r['calls']) for r in samples);total+=calls;add('native_file_calls',calls,'calls',name+'; real /dev/urandom file; selection cleared after open')
 unrelated=rows(boot/'unrelated.csv.gz');assert unrelated==[dict(regular_seek='0',regular_read='64',path_seek='-1',path_errno='9')]
 assert rows(boot/'pinned.csv.gz')[0]['module_error']=='-11' and rows(boot/'unload.csv.gz')[0]['module_error']=='0'
 add('before_selected_mismatches',100000,'calls','same native source/version and device; old image never binds its file operations')
 add('native_views_published',2,'views','source-derived equal effects; native bodies trusted, not verifier-proved')
 add('added_shared_write_refused',-91,'errno','file.f_pos write added to read-only source; zero publication')
 add('unrelated_regular_file_read',64,'bytes','/proc/version seek0/read64 while the noop version is selected')
 add('path_only_seek_refused',-9,'errno','O_PATH remains outside operation binding')
 add('held_module_unload_refused',-11,'errno','controller views closed; file retains native code until final close')
 add('after_file_close_module_unload',0,'errno','ordinary module unload succeeds after worker drain')
 refusal=raw/'verified-final';report_object_link(refusal,out)
 rejected=[json.loads(line) for line in gzip.decompress((refusal/'object-link/object-session.jsonl.gz').read_bytes()).decode().splitlines()][-1]
 log=gzip.decompress((refusal/'object-link/verifier-2-0.log.gz').read_bytes()).decode()
 assert rejected['errno']==-22 and rejected['kernel_publications']==0 and rejected['reason']=='replacement_load_refused'
 assert 'fixed memory cannot erase typed write authority' in log and 'limit 1000000' in log
 add('readonly_bpf_load_refused',-22,'errno','actual typed file argument refuses fixed-memory declaration; unchanged stock check; zero publication')
 regression=report_mixed_file_rollback(raw/'mixed-final',prior,raw/'mixed-measurement')
 add('verified_rollback_regression_calls',regression['file_calls'],'calls','memory dispatcher replaces individual device hooks; two verified versions and native global update')
 add('verified_rollback_supervisor_revocations',regression['supervisor_revocations'],'calls','handled in-call file fault; healthy peer and global fix preserved')
 add('native_total_calls',total,'calls','actual file calls; no throughput or real-fix benefit claim')
 legacy=report_native_objects(raw/'legacy-final',raw/'legacy-measurement')
 add('legacy_native_regression_calls',legacy['native_calls'],'calls','default null_lseek component; existing source and ABI refusals; new owner hook')
 controls=list(csv.DictReader((raw/'owner-controls/results.csv').open()));assert len(controls)==6 and all(r['passed']=='1' for r in controls)
 add('owner_resource_controls',len(controls),'controls','host execution of actual memory_open; bind failure releases final driver state; driver failure does not release twice')
 table(out,'results',records,['metric','value','unit','scope'])
 return dict(native_calls=total,source_refusals=1,readonly_bpf_errno=-22,verified_regression_calls=regression['file_calls'])

def report_file_open_costs(before,after,effects,mixed,prior,out):
 """Price complete file cycles; retain all counterbalanced round medians."""
 records=[];summaries={}
 def add(metric,value,unit,**details):records.append(dict(metric=metric,value=value,unit=unit,**details))
 for arm,raw in [('before',before),('after',after)]:
  run=raw/'run' if (raw/'run').exists() else raw
  admission=report_object_link(run,out)
  assert admission['mode']=='native-comparison' and admission['native_publications']==2 and admission['refused_batches']==2
  boot=run/'object-link'
  replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
  offered={r['name']:r for r in replies if r['op']=='prepare'}
  assert offered['same']['reason']=='shared_state_effects_equal' and offered['write']['reason']=='source_effects_differ'
  assert rows(boot/'pinned.csv.gz')[0]['module_error']=='-11' and rows(boot/'unload.csv.gz')[0]['module_error']=='0'
  source=json.loads(gzip.decompress((run/'source-effect-0.json.gz').read_bytes()));assert source['complete']
  plan=[json.loads(line) for line in gzip.decompress((run/'prepared-session.jsonl.gz').read_bytes()).decode().splitlines()]
  commands=[c for c in plan if c.get('argv',[None,None])[1:2]==['open-cost']]
  assert len(commands)==48
  order=[('open-'+str(calls)+'-'+label+'-'+str(round)+'.csv',label=='same') for round in range(8) for calls in [1,16,256] for label in (['global','same'] if round%2==0 else ['same','global'])]
  assert [(Path(c['stdout']).name,c.get('view')=='same') for c in commands]==order
  total_opens=total_calls=0
  for calls in [1,16,256]:
   pairs=[]
   for round in range(8):
    prices=[]
    for label in ['global','same']:
     samples=rows(boot/('open-'+str(calls)+'-'+label+'-'+str(round)+'.csv.gz'))
     assert len(samples)==11 and all(int(r['sample'])==i and r['opens']=='512' and int(r['calls_per_open'])==calls and r['errors']=='0' and int(r['end_ns'])>int(r['begin_ns']) for i,r in enumerate(samples))
     total_opens+=sum(int(r['opens']) for r in samples);total_calls+=sum(int(r['opens'])*calls for r in samples)
     prices.append(statistics.median((int(r['end_ns'])-int(r['begin_ns']))/int(r['opens']) for r in samples))
    pair=dict(global_ns=prices[0],private_ns=prices[1],delta_ns=prices[1]-prices[0],ratio=prices[1]/prices[0]);pairs.append(pair)
    add('cycle_pair',pair['delta_ns'],'ns/file',arm=arm,calls_per_open=calls,round=round,**pair,scope='median of all 11 samples; complete open/lseek/close cycle; private source identical')
   medians={key:statistics.median(r[key] for r in pairs) for key in pairs[0]};summaries[arm,calls]=medians
   add('cycle_median',medians['delta_ns'],'ns/file',arm=arm,calls_per_open=calls,**medians,scope='eight counterbalanced pairs; ratio is median paired ratio')
   add('paired_ratio_min',min(r['ratio'] for r in pairs),'ratio',arm=arm,calls_per_open=calls)
   add('paired_ratio_max',max(r['ratio'] for r in pairs),'ratio',arm=arm,calls_per_open=calls)
  add('priced_opens',total_opens,'files',arm=arm);add('priced_lseek_calls',total_calls,'calls',arm=arm)
  for name,count,expected in [('held',80,7),('after',21,0)]:
   values=rows(boot/(name+'.csv.gz'));assert len(values)==count and all(r['version']==str(expected) and r['errors']=='0' and r['calls']=='100000' for r in values)
  add('held_and_restored_calls',10100000,'calls',arm=arm,scope='separate unchanged lifetime workload; not included in cycle prices')
 for calls in [1,16,256]:
  add('private_cycle_before_over_after',summaries['before',calls]['private_ns']/summaries['after',calls]['private_ns'],'ratio',calls_per_open=calls,scope='separate KVM boots; complete cycles, not isolated entry or call overhead')
 for name in ['before','fixed']:
  value=json.loads(gzip.decompress((effects/(name+'-effects.json.gz')).read_bytes()));assert not value['complete']
  add('real_zero_fix_unresolved_classes',len(value['unresolved']),'classes',arm=name,scope='fresh source derivation; shared effects tool; no binding or execution credit')
 verdict=json.loads(gzip.decompress((effects/'comparison.json.gz').read_bytes()));assert not verdict['allowed'] and verdict['reason']=='unresolved_source_effects'
 add('real_zero_fix_binding_allowed',0,'bindings',scope='source-effects refusal retained; no bypass for the demonstrated upstream correctness benefit')
 regression=report_mixed_file_rollback(mixed,prior,mixed.parent/'mixed-measurement')
 add('verified_regression_calls',regression['file_calls'],'calls',scope='fresh KVM on optimized image; two private verified versions and native global update')
 add('verified_regression_supervisor_revocations',regression['supervisor_revocations'],'calls',scope='file guard revokes in call; healthy peer and global update survive')
 add('resolved_native_address_storage',8,'bytes/function',scope='one x86_64 native entry address per immutable view member; logical storage, not a slab measurement')
 table(out,'results',records,['metric','value','unit','arm','calls_per_open','round','global_ns','private_ns','delta_ns','ratio','scope'])
 return dict(priced_opens_per_boot=270336,priced_lseek_calls_per_boot=24600576,private_cycle_speedups={str(c):summaries['before',c]['private_ns']/summaries['after',c]['private_ns'] for c in [1,16,256]},real_fix_allowed=False)

def report_native_objects(raw,out,verified=None,journal=None):
 """Read native module bindings, real file calls, ownership and paired prices."""
 admission=report_object_link(raw/'run',out)
 if admission['mode']!='native-comparison' or admission['native_publications']!=2 or admission['refused_batches']!=2:
  raise ValueError('unexpected native object admissions')
 boot=raw/'run/object-link'
 def read(name):return gzip.decompress((boot/(name+'.gz')).read_bytes()).decode()
 replies=[json.loads(line) for line in read('object-session.jsonl').splitlines()]
 prepared={row['name']:row for row in replies if row['op']=='prepare'}
 if prepared['write']['reason']!='source_effects_differ' or prepared['abi']['reason']!='shared_state_effects_equal':
  raise ValueError('native object write/ABI refusal was not observed at its intended stage')
 if any(prepared[name].get('module')!='rt_file_versions' for name in prepared):
  raise ValueError('native object did not use the source module')
 pinned=list(csv.DictReader(io.StringIO(read('pinned.csv'))));unloaded=list(csv.DictReader(io.StringIO(read('unload.csv'))))
 if pinned!=[dict(module_error='-11',attempts='1')] or len(unloaded)!=1 or unloaded[0]['module_error']!='0':
  raise ValueError('native module was not pinned through the last object')
 module=[line.split() for line in read('modules-before.txt').splitlines() if line.startswith('rt_file_versions ')]
 if len(module)!=1:raise ValueError('native module allocation record missing')
 records=[]
 def add(metric,value,unit,scope):records.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 add('native_views_published',2,'views','source effects checked; no replacement verifier proof')
 add('added_write_refusals',1,'batches','source contract differs; zero kernel publications')
 add('wrong_ABI_refusals',1,'batches','source-equal negative control; actual module prototype refuses')
 add('module_allocation',int(module[0][1]),'bytes','proc/modules; all four native bodies and module code/data; excludes BTF')
 symbols=gzip.decompress((raw/'native-symbols.log.gz').read_bytes()).decode().splitlines()[1:]
 bodies={fields[3]:int(fields[1],16) for line in symbols if len(fields:=line.split())==4 and fields[2]=='T' and fields[3].startswith('rt_file_versions_v')}
 if len(bodies)!=4:raise ValueError('native source body extent missing')
 add('native_body_extents',sum(bodies.values()),'bytes','ELF symbol sizes of all four supplied versions; no code-copy baseline')
 add('module_unload_while_object_live',-11,'errno','controller views closed; worker cleared its task selection')
 add('module_unload_after_last_close',0,'errno','final object release drops native module leases')
 def samples(name,expected,number=21):
  rows_in=[{key:int(value) for key,value in row.items()} for row in csv.DictReader(io.StringIO(read(name)))]
  if len(rows_in)!=number or any(row['version']!=expected or row['sample']!=i or row['calls']!=100000 or row['errors'] or row['end_ns']<=row['begin_ns'] for i,row in enumerate(rows_in)):
   raise ValueError('native file differential or timing failed: '+name)
  return rows_in
 held=samples('held.csv',7,80);after=samples('after.csv',0)
 rounds=sorted(int(match[1]) for path in boot.glob('global-*.csv.gz') if (match:=re.fullmatch(r'global-(\d+)\.csv\.gz',path.name)))
 if len(rounds)<2 or rounds!=list(range(len(rounds))):raise ValueError('native paired price rounds missing')
 total=sum(row['calls'] for row in held+after);ratios=[]
 for round_id in rounds:
  native=samples('global-'+str(round_id)+'.csv',0);private=samples('same-'+str(round_id)+'.csv',0)
  total+=sum(row['calls'] for row in native+private)
  if round_id==0:
   for group in [native,private]:
    if group[0]['begin_ns']>=held[-1]['end_ns'] or group[-1]['end_ns']<=held[0]['begin_ns']:
     raise ValueError('private object calls did not overlap the peer groups')
  median=lambda group:statistics.median((row['end_ns']-row['begin_ns'])/row['calls'] for row in group[1:])
  n=median(native);v=median(private);ratios.append(v/n)
  records.append(dict(scope='same-source file syscall; first sample excluded; alternating order',round=round_id,metric='paired_call_price',unit='ns/call',native_ns=n,private_ns=v,ratio=v/n,calls=sum(row['calls'] for row in native+private),errors=0))
 add('matching_file_calls',total,'calls','includes warmups, concurrent private version and native after unload')
 add('private_to_native_paired_ratio_median',statistics.median(ratios),'ratio','paired rounds are observations, not an application benefit')
 add('private_to_native_paired_ratio_min',min(ratios),'ratio','same-source native object versus original global entry')
 add('private_to_native_paired_ratio_max',max(ratios),'ratio','same-source native object versus original global entry')
 if verified is not None:
  report_object_retirement(verified,verified/'native-regression-extract')
  add('verified_object_regression_calls',524288,'calls','BPF callback admission, queued work, binding revocation and code release')
 if journal is not None:
  j=journal/'native-link'
  def jr(name):return gzip.decompress((j/(name+'.gz')).read_bytes()).decode()
  if jr('controller.rc').strip()!='0' or any(jr(name).strip()!='tsc' for name in ['clock-before','clock-after']):
   raise ValueError('native journal regression failed')
  entries=list(csv.DictReader(io.StringIO(jr('entry-bytes.csv'))))
  transactions=list(csv.DictReader(io.StringIO(jr('transactions.csv'))))
  switches=[row for row in transactions if row['step'].startswith('switch-')]
  if len(switches)!=8 or any(row['result']!='0' for row in switches) or len(entries)!=9 or any(row['matched']!='1' for row in entries):
   raise ValueError('native journal module target/restoration failed')
  calls=0
  for window in range(9):
   rows_in=list(csv.DictReader(io.StringIO(jr('workload'+str(window)+'.stdout'))))
   expected=7 if window%4==2 else 0
   if len(rows_in)!=21 or any(int(row['version'])!=expected or int(row['errors']) for row in rows_in):
    raise ValueError('native journal source callback differential failed')
   calls+=sum(int(row['calls']) for row in rows_in)
  add('native_journal_regression_switches',len(switches),'switches','shared module symbol resolver; two complete native journal rounds')
  add('native_journal_regression_calls',calls,'calls','real global null_lseek source versions and restored Linux entry')
 fields=['scope','round','metric','value','unit','native_ns','private_ns','ratio','calls','errors']
 table(out,'results',records,fields)
 return dict(native_calls=total,paired_ratio_median=statistics.median(ratios),replacement_verification=False)

def report_file_trials(raw,out,regression=None,*,loop_fault=False):
 """Check real application failures, same-file recovery and healthy peer I/O."""
 admission=report_object_link(raw/'run',out)
 boot=raw/'run/object-link'
 def read(name):return gzip.decompress((boot/(name+'.gz')).read_bytes()).decode()
 commands=[json.loads(line) for line in gzip.decompress((raw/'run/prepared-session.jsonl.gz').read_bytes()).decode().splitlines()]
 replies=[json.loads(line) for line in read('object-session.jsonl').splitlines()]
 trials=[(command,reply) for command,reply in zip(commands,replies) if command.get('rollback_on_failure')]
 verified=admission['mode']=='verified-comparison'
 publications=admission['verified_publications'] if verified else admission['native_publications']
 if not trials or publications!=len(trials) or admission['refused_batches']!=(2 if verified else 1):
  raise ValueError('file application trial admissions incomplete')
 if admission['mode'] not in ['native-comparison','verified-comparison']:raise ValueError('file application trial trust tier changed')
 peer_request=next(command for command in commands if command.get('id')=='peer' and command['op']=='spawn')
 if 'view' in peer_request:raise ValueError('peer must use the global binding')
 probes=list(csv.DictReader(io.StringIO(read('held-probes.csv'))))
 if len(probes)!=2*len(trials):raise ValueError('shared file recovery probes missing')
 rows=[]
 def add(metric,value,unit,scope):rows.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 def application(name,expected,app):
  samples=list(csv.DictReader(io.StringIO(read(name+'.csv'))))
  if len(samples)!=1:raise ValueError('application result missing: '+name)
  row=samples[0]
  if row['app']!=app or row['tag']!=name or int(row['expected_errno'])!=expected or int(row['probe_errno'])!=expected or int(row['probe_result'])!=(-1 if expected else 1) or int(row['exit_status'])!=(1 if expected else 0) or row['task_global']!='1' or int(row['end_ns'])<=int(row['begin_ns']):
   raise ValueError('application failure or recovery mismatch: '+name)
  stderr=read(name+'.stderr')
  messages={5:'Input/output error',28:'No space left on device',40:'Too many levels of symbolic links'}
  if expected and messages[expected] not in stderr:
   raise ValueError('application did not observe its actual I/O error: '+name)
  if not expected and app=='dd' and '8192+0 records out' not in stderr:
   raise ValueError('healthy dd did not finish its fixed input: '+name)
  rows.append(dict(scope=name,app=app,metric='application_result',value=row['exit_status'],unit='exit status',errno=expected,elapsed_ns=int(row['end_ns'])-int(row['begin_ns'])))
  return row
 for app in ['dd','gzip']:application('baseline_'+app,0,app)
 failed=[]
 for index,(command,reply) in enumerate(trials):
  _,app,tag,error,held=command['argv'];error=int(error)
  if error not in ([40] if loop_fault else [5,28]) or held!='1' or command.get('view')!=tag:
   raise ValueError('trial selection or errno changed')
  if not reply.get('binding_revoked') or reply.get('rollback_errno')!=0 or not reply.get('children_drained') or int(reply.get('revocation_ns',0))<=0:
   raise ValueError('failed application did not revoke its object view')
  row=application(tag,error,app);failed.append(row)
  application('recovered_'+tag,0,app)
  for probe,phase,name,expected in [(probes[2*index],'before',tag,error),(probes[2*index+1],'after','recovered_'+tag,0)]:
   if probe['tag']!=name or probe['phase']!=phase or int(probe['errno'])!=expected or int(probe['result'])!=(-1 if expected else 1) or int(probe['end_ns'])<int(probe['begin_ns']):
    raise ValueError('same open file did not recover: '+tag)
  if int(probes[2*index]['end_ns'])>int(row['begin_ns']) or int(probes[2*index+1]['begin_ns'])<int(row['end_ns']):
   raise ValueError('retained-file probes do not bracket the failed application')
  rows.append(dict(metric='object_binding_revocation',value=reply['revocation_ns'],unit='ns',scope=tag+'; controller bracket; future object dispatch; retains old callbacks'))
 bad=[reply for command,reply in zip(commands,replies) if command['op']=='prepare' and command.get('expect_errno')==-91]
 if len(bad)!=1 or bad[0].get('reason')!='source_effects_differ':raise ValueError('added shared-field write was not refused')
 peer=list(csv.DictReader(io.StringIO(read('peer.csv'))))
 if not peer or any(row['app']!='dd' or row['tag']!='peer' or row['task_global']!='1' or int(row['expected_errno']) or int(row['probe_errno']) or int(row['probe_result'])!=1 or int(row['exit_status']) or int(row['requested_bytes'])!=33554432 or int(row['end_ns'])<=int(row['begin_ns']) for row in peer):
  raise ValueError('unselected peer I/O failed')
 if '8192+0 records out' not in read('peer.stderr'):raise ValueError('last peer job did not finish')
 if int(peer[0]['begin_ns'])>=min(int(row['begin_ns']) for row in failed) or int(peer[-1]['end_ns'])<=max(int(row['end_ns']) for row in failed):
  raise ValueError('global peer did not span the application trials')
 if verified:
  statuses=[reply for reply in replies if reply['op']=='status']
  last=trials[-1][0]['view']
  if [(row.get('name'),row.get('programs_alive'),row.get('programs')) for row in statuses]!=[(last,1,1),(last,0,1)]:
   raise ValueError('verified callback lease did not follow the last open file')
  if bad[0].get('program_ids') or bad[0].get('kernel_publications')!=0:
   raise ValueError('incompatible source reached callback loading or publication')
  missing=[reply for command,reply in zip(commands,replies) if command['op']=='prepare' and command.get('expect_errno')==-2]
  if len(missing)!=1 or missing[0].get('reason')!='replacement_load_refused' or missing[0].get('kernel_publications')!=0:
   raise ValueError('missing callback program was not refused')
  add('verified_object_views_published',len(trials),'views','LLVM-compiled Linux write_null; stock callback admission and shared effects checked')
  add('verified_program_retired_after_last_file',1,'program','retained while global peer holds the exact file; absent after peer closes')
 else:
  for name,expected in [('pinned',-11),('unload',0)]:
   if list(csv.DictReader(io.StringIO(read(name+'.csv'))))!=[dict(module_errno=str(expected))]:
    raise ValueError('module ownership failed: '+name)
  add('native_object_views_published',len(trials),'views','trusted native source-built write_null; shared effects checked')
 add('shared_field_write_refused',1,'binding','file.f_flags write exceeds original source effects; no publication')
 add('application_faults_observed',len(failed),'runs','real BusyBox dd and gzip; compiler loop exhaustion returns ELOOP' if loop_fault else 'real BusyBox dd and gzip; EIO and ENOSPC')
 add('same_open_file_recovered',len(failed),'files','global peer retains each exact object across automatic trial revocation')
 add('application_retries_succeeded',len(failed),'runs','fresh global objects after trial revocation')
 add('global_peer_successful_jobs',len(peer),'jobs','unselected dd; fixed 32 MiB input per successful exit')
 add('global_peer_requested_bytes',sum(int(row['requested_bytes']) for row in peer),'bytes','requested input of successful fixed-count jobs; not direct byte instrumentation')
 add('global_peer_interval',int(peer[-1]['end_ns'])-int(peer[0]['begin_ns']),'ns','first begin to last end; includes idle and protocol time')
 add('replacement_callback_verified',int(verified),'admission tier','stock BPF verification of changed callback; protected guard-fault path remains incomplete' if verified else 'trusted native comparison')
 add('changed_function_verification',0,'protected paths','protected mode remains disabled; callback admission is recorded separately')
 add('compiler_guard_fault_rollback',len(failed) if loop_fault else 0,'measured cases' if loop_fault else 'proofs',
     'effect-free callback loop only; failed application exit triggers supervisor revocation; no in-call revoke or unwinding' if loop_fault else 'application exit triggers revocation; no compiler guard fault')
 if regression is not None:
  baseline=report_native_objects(regression,regression/'file-trial-extract')
  add('native_file_regression_calls',baseline['native_calls'],'calls','existing null_lseek views, source refusals and module ownership')
 table(out,'results',rows,['metric','value','unit','scope','app','errno','elapsed_ns'])
 return dict(application_faults=len(failed),same_file_recoveries=len(failed),peer_jobs=len(peer),replacement_verified=verified,changed_function_verification=False)

def report_file_loop_fault(raw,direct,binding,controls,out):
 """Separate direct rejection, native-context refusal and supervised recovery."""
 import subprocess,tempfile
 def receipt(directory):
  boot=directory/'run/object-link'
  assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
  rows=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
  assert len(rows)==2
  return boot,rows[-1]
 boot,row=receipt(direct)
 assert row['name']=='direct-loop' and row['errno']==-22 and row['kernel_publications']==0 and not row['program_ids']
 assert b'infinite loop detected' in gzip.decompress((boot/'verifier-2-0.log.gz').read_bytes())
 boot,row=receipt(binding)
 assert row['name']=='checked-loop' and row['errno']==-91 and row['kernel_publications']==0 and len(row['program_ids'])==1
 assert row['reason']=='shared_state_effects_equal'
 assert b"('write_null') is safe for any args that match its prototype" in gzip.decompress((boot/'verifier-2-0.log.gz').read_bytes())
 check=gzip.decompress((raw/'callback-loop-check.log.gz').read_bytes())
 assert b'checked_loop_backedges write_null edges=1' in check and b'total=1 source_proved=0' in check
 assert not any(json.loads(line).get('op')=='revoke' for line in gzip.decompress((raw/'run/prepared-session.jsonl.gz').read_bytes()).decode().splitlines())
 samples=list(csv.DictReader((controls/'results.csv').open()))
 assert len(samples)==16 and all(r['passed']=='1' for r in samples)
 task_controls=list(csv.DictReader((controls.parent/'task-controls/results.csv').open()))
 assert len(task_controls)==16 and all(r['passed']=='1' for r in task_controls)
 with tempfile.TemporaryDirectory(prefix='rt-file-guard-',dir='/var/tmp') as temporary:
  code=[]
  for name,directory in [('before',binding),('after',raw)]:
   obj=Path(temporary)/(name+'.o');obj.write_bytes(gzip.decompress((directory/'checked-code/checked-loop-0.o.gz').read_bytes()))
   dump=subprocess.check_output(['llvm-objdump-18','-d',obj],text=True)
   code.append(dump[dump.index('Disassembly of section'):])
  assert code[0]==code[1], 'checked instructions changed between refused and admitted bindings'
 result=report_file_trials(raw,out,loop_fault=True)
 boot=raw/'run/object-link'
 replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 processed=[]
 for proposal in replies:
  if proposal['op']=='prepare' and not proposal['errno']:
   log=gzip.decompress((boot/('verifier-'+str(proposal['step'])+'-0.log.gz')).read_bytes())
   assert b"('write_null') is safe for any args that match its prototype" in log
   count=re.search(rb'processed (\d+) insns \(limit (\d+)\)',log)
   assert count and int(count[2])==1000000
   processed.append(int(count[1]))
 rows=list(csv.DictReader((out/'results.csv').open()))
 def add(metric,value,unit,scope):rows.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 add('unguarded_stock_rejection',-22,'errno','actual infinite-loop rejection; zero publications')
 add('checked_old_kernel_binding_refusal',-91,'errno','stock global proof succeeds; pure native context rejects stock loop timer; zero publications')
 add('changed_function_checked_backedges',1,'backedges','only write_null; source loop has no proved bound; one stock timed escape')
 add('checked_instruction_sections_identical',1,'boolean','same disassembled BPF instructions in old-kernel refusal and successful object trials; BTF source paths may differ')
 add('checked_verifier_max_processed',max(processed),'instructions','actual successful loads; each contains an independent write_null global proof')
 add('stock_verifier_instruction_limit',1000000,'instructions','unchanged in actual verifier logs')
 add('callback_scope_controls',len(samples),'controls','refuse source memory/calls and invalid results; preserve providers/default exceptions/source bounds; mode reset')
 add('task_scope_regression_controls',len(task_controls),'controls','task revoke path, default exceptions, source bounds, unchanged providers and mode reset remain intact')
 table(out,'results',rows,['metric','value','unit','scope','app','errno','elapsed_ns'])
 return dict(result,direct_rejected=True,old_binding_refused=True,compiler_guard_fault_rollback='supervised effect-free callback only')

def report_file_direct_fault(raw,direct,controls,out,source_retirement=False):
 """Handled application failures must recover before any supervisor action."""
 admission=report_object_link(raw/'run',out);boot=raw/'run/object-link'
 def read(name):return gzip.decompress((boot/(name+'.gz')).read_bytes()).decode()
 commands=[json.loads(line) for line in gzip.decompress((raw/'run/prepared-session.jsonl.gz').read_bytes()).decode().splitlines()]
 replies=[json.loads(line) for line in read('object-session.jsonl').splitlines()]
 trials=[(c,r) for c,r in zip(commands,replies) if c.get('argv',[None,None])[1:2]==['handled']]
 assert len(trials)==2 and admission['refused_batches']==2
 assert admission['verified_publications']==2+int(source_retirement)
 assert all(c['op']!='revoke' for c in commands) and not any(r.get('binding_revoked') for r in replies)
 records=[]
 def add(metric,value,unit,scope):records.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 refused={r.get('name'):r for r in replies if r['op']=='prepare' and r['errno']}
 assert refused['write']['errno']==-91 and refused['write']['reason']=='source_effects_differ'
 assert refused['missing-program']['errno']==-2
 add('source_write_refused',-91,'errno','added file field write; shared U source-effects comparison; zero publication')
 add('missing_program_refused',-2,'errno','no replacement program; zero publication')
 for command,reply in trials:
  assert reply['errno']==0 and reply['children_drained'] and command['rollback_on_failure']
  app,tag=command['argv'][2:4];samples=list(csv.DictReader(io.StringIO(read(tag+'.csv'))))
  assert len(samples)==2
  for i,sample in enumerate(samples):
   assert sample['app']==app and sample['tag']==tag and int(sample['attempt'])==i
   assert int(sample['exit_status'])==(0 if i else 1) and int(sample['end_ns'])>int(sample['begin_ns'])
   assert all(int(sample[key])==expected for key,expected in [('same_file_result',1),('same_file_errno',0),('other_file_result',1),('other_file_errno',0)])
   add('application_retry_ns' if i else 'guarded_application_failure_ns',int(sample['end_ns'])-int(sample['begin_ns']),'ns',tag)
  assert 'Too many levels of symbolic links' in read(tag+'.fault.stderr')
  if app=='dd':assert '8192+0 records out' in read(tag+'.retry.stderr')
  opened=list(csv.DictReader(io.StringIO(read(tag+'.opens.csv'))));assert len(opened)==1
  opened=opened[0];assert int(opened['opens'])>0 and [int(opened[k]) for k in ['null_result','null_errno','zero_result','zero_errno']]==[1,0,1,0]
  add('concurrent_selected_opens',opened['opens'],'opens',tag+'; same revoked view; final writes global')
  stale=[r for c,r in zip(commands,replies) if c.get('view')==tag and c.get('expect_errno')==-130]
  assert len(stale)==1 and stale[0]['errno']==-130
 held=list(csv.DictReader(io.StringIO(read('held-probes.csv'))));assert len(held)==2
 assert all(r['phase']=='after' and r['result']=='1' and r['errno']=='0' for r in held)
 peers=list(csv.DictReader(io.StringIO(read('peer.csv'))));assert peers and all(r['exit_status']=='0' and r['probe_result']=='1' and r['probe_errno']=='0' for r in peers)
 assert int(peers[0]['begin_ns'])<int(held[0]['begin_ns']) and int(peers[-1]['end_ns'])>int(held[-1]['end_ns'])
 status=[r for r in replies if r['op']=='status'];assert [r['programs_alive'] for r in status]==([1,0,0] if source_retirement else [1,0])
 denied=list(csv.DictReader(io.StringIO(read('denied.csv'))));assert denied==[dict(load_errno='-13',sys_boot_removed='1')]
 assert 'destructive kfunc calls require CAP_SYS_BOOT' in read('denied-verifier.log')
 old=direct/'run/object-link';rows=[json.loads(line) for line in gzip.decompress((old/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 assert rows[-1]['errno']==-22 and rows[-1]['kernel_publications']==0
 assert b'infinite loop detected' in gzip.decompress((old/'verifier-2-0.log.gz').read_bytes())
 add('unguarded_loop_refused',-22,'errno','stock infinite-loop rejection before compiler check; zero publication')
 check=gzip.decompress((raw/'callback-loop-check.log.gz').read_bytes());assert b'edges=1' in check and b'compiler_kfunc_imports calls=1' in check
 for name in ['task','callback','file']:
  tests=list(csv.DictReader((controls/(name+'-controls/results.csv')).open()));assert len(tests)==16 and all(t['passed']=='1' for t in tests)
  add(name+'_scope_controls',len(tests),'controls','effect-free failure exits; no source memory/calls; ordinary modes preserved')
 context=list(csv.DictReader((controls/'context-controls/results.csv').open()))
 assert len(context)==10 and all(t['accepted']==t['expected'] for t in context)
 add('native_context_controls',len(context),'controls','exact resolved core address or retained far BTF ID; other calls refused')
 for row in replies:
  if row['op']=='prepare' and not row['errno']:
   log=read('verifier-'+str(row['step'])+'-0.log');assert "('write_null') is safe for any args that match its prototype" in log
   processed=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert processed and int(processed[2])==1000000
   add('verifier_processed',processed[1],'instructions',row['name'])
 add('handled_faults_recovered',2,'files','same null file and its peer-held reference; no supervisor revocation')
 add('other_operations_table_recovered',1,'tables','dd holds zero file before the null-file fault; gzip races zero-table creation/removal')
 add('global_peer_jobs',len(peers),'jobs','native dd; fixed 32 MiB; successful exits')
 add('supervisor_revocations',0,'calls','outer jobs return success despite handled child failures')
 add('program_id_after_view_close',1,'program','held file retains code after fault and controller close')
 add('program_id_after_last_file_close',0,'program','ID absence after peer drains; no physical page reclamation claim')
 add('destructive_load_refused',-13,'errno','CAP_SYS_BOOT removed only during load; no publication')
 add('stock_verifier_instruction_limit',1000000,'instructions','unchanged')
 table(out,'results',records)
 return dict(handled_faults=2,same_file_recoveries=2,peer_jobs=len(peers),supervisor_revocations=0,scope_controls=48,context_controls=10)

def report_source_retirement(verified,native,controls,prior,out):
 """Code disappearance, rather than descriptor close, releases source contracts."""
 fault=report_file_direct_fault(verified,prior/'direct',prior,out,source_retirement=True)
 records=table_rows(out,'results')
 def add(metric,value,unit,scope):records.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 for row in records:
  if row['metric'].endswith('_controls'):row['scope']+='; retained previous compiler controls, not rerun'
 admission=report_object_link(native/'run',out)
 assert admission['mode']=='native-comparison' and admission['native_publications']==3 and admission['refused_batches']==2
 for label,raw,kind,counts in [('verified',verified,'program',[1,0,0]),('native',native,'module_btf',[1,0,1,0])]:
  boot=raw/'run/object-link'
  replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
  commands=[json.loads(line) for line in gzip.decompress((raw/'run/prepared-session.jsonl.gz').read_bytes()).decode().splitlines()]
  accepted=[r for r in replies if r['op']=='prepare' and not r['errno']]
  assert len(accepted)==3 and [r['compared_versions'] for r in accepted]==[1,2,1]
  status=[r for r in replies if r['op']=='status'];assert [r['code_units_alive'] for r in status]==counts
  assert all(r['code_kind']==kind for r in status)
  active={};closed=set();retired=set();unloaded=0
  for command,reply in zip(commands,replies):
   if command['op']=='prepare' and not reply['errno']:active[reply['name']]=str(reply['step'])
   if command['op']=='close_view':closed.add(active.pop(command['name']))
   if label=='native' and command.get('argv',[None,None])[1:2]==['unload'] and not reply['errno']:unloaded+=1
   for lease in reply['retired_source_views']:
    owner=lease['owner'];assert owner.rsplit(':',1)[-1] in closed and owner not in retired and lease['contracts']==1 and lease['code_kind']==kind
    if label=='native':assert unloaded>0
    retired.add(owner)
  assert len(retired)==3
  if label=='native':
   assert accepted[1]['name']==accepted[2]['name']=='seven' and accepted[1]['step']!=accepted[2]['step']
   assert all(not r['replacement_verified'] and not r['program_ids'] for r in accepted)
  add(label+'_retired_contracts',len(retired),'contracts','only after kernel code lifetime witness disappears; globals retained')
  add(label+'_comparisons_with_held_code',accepted[1]['compared_versions'],'versions','global baseline and co-running private version')
  add(label+'_comparisons_after_code_release',accepted[2]['compared_versions'],'versions','global baseline remains; stale private contracts removed')
 native_boot=native/'run/object-link';timed=0
 for path in [native_boot/'held.csv.gz',native_boot/'after.csv.gz',native_boot/'reloaded.csv.gz',*sorted(native_boot.glob('global-*.csv.gz')),*sorted(native_boot.glob('same-*.csv.gz'))]:
  samples=rows(path);assert len(samples)==(80 if path.name=='held.csv.gz' else 21)
  expected=7 if path.name in ['held.csv.gz','reloaded.csv.gz'] else 0
  assert all(int(r['sample'])==i and int(r['version'])==expected and r['errors']=='0' and int(r['end_ns'])>int(r['begin_ns']) and r['calls']=='100000' for i,r in enumerate(samples))
  timed+=sum(int(r['calls']) for r in samples)
 assert rows(native_boot/'pinned.csv.gz')[0]['module_error']=='-11'
 assert all(rows(native_boot/name)[0]['module_error']=='0' for name in ['unload.csv.gz','reloaded-unload.csv.gz'])
 tests=list(csv.DictReader((controls/'results.csv').open()));assert len(tests)==11 and all(r['passed']=='1' for r in tests)
 add('registry_controls',len(tests),'controls','real shared-reader ranges; resident conflicts, whole batches, globals, overlapping owners and untracked native code')
 add('native_timed_calls',timed,'calls','Linux null_lseek on actual files; includes held and reloaded module versions')
 add('native_module_reloads',1,'reloads','same view name; new lifetime owner; no BPF replacement admission')
 table(out,'results',records)
 return dict(verified_contracts_retired=3,native_contracts_retired=3,native_timed_calls=timed,registry_controls=11,**fault)

def report_global_file(raw,protected,out,private_verified=False):
 """A source-checked global update must reach an unchanged object slot."""
 result=report_object_link(raw/'run',out);assert (result['native_publications'],result['verified_publications'])==((0,1) if private_verified else (1,0)) and result['refused_batches']==0
 boot=raw/'run/object-link'
 replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 commands=[json.loads(line) for line in gzip.decompress((raw/'run/prepared-session.jsonl.gz').read_bytes()).decode().splitlines()]
 prepared=[r for r in replies if r['op']=='prepare_global'];assert len(prepared)==2
 bad,good=prepared
 assert bad['errno']==-91 and bad['reason']=='source_effects_differ' and bad['kernel_publications']==0 and bad['descriptor']==-1
 assert good['errno']==0 and good['reason']=='shared_state_effects_equal' and good['kernel_publications']==1
 assert not good['replacement_verified'] and good['trust']=='trusted native module'
 private=[r for r in replies if r['op']=='prepare'][0]
 assert private['reason']=='shared_state_effects_equal' and private['replacement_verified']==private_verified
 records=[]
 def add(metric,value,unit,scope,**extra):records.append(dict(metric=metric,value=value,unit=unit,scope=scope,**extra))
 phases=['before','prepared','linked','restored','unloaded'];held=rows(boot/'held.csv.gz')
 assert len(held)==5 and len({r['pid'] for r in held})==len({r['file'] for r in held})==1
 for i,phase in enumerate(phases):
  current=rows(boot/('global-'+phase+'.csv.gz'));assert len(current)==1
  for label,sample,seek in [('private',held[i],7),('global',current[0],0)]:
   error=5 if phase=='linked' else 0;written=-1 if error else 1
   assert sample['phase']==phase and int(sample['private_view'])==int(label=='private') and sample['calls']=='100000' and sample['errors']=='0'
   assert int(sample['seek_result'])==seek and int(sample['write_result'])==written and int(sample['write_errno'])==error
   assert int(sample['end_ns'])>int(sample['begin_ns'])
   add('file_calls',200000,'calls',phase+'; '+label,seek_result=seek,write_result=written,write_errno=error,elapsed_ns=int(sample['end_ns'])-int(sample['begin_ns']))
 switches=[r for r in replies if r['op']=='switch_global'];assert [(r['from'],r['to'],r['errno']) for r in switches]==[(0,1,0),(1,0,0)]
 for row in switches:add('global_switch_ns',row['switch_ns'],'ns',str(row['from'])+' to '+str(row['to']))
 status=[r for r in replies if r['op']=='status'];assert [r['code_units_alive'] for r in status]==[1,0]
 assert all(r['code_kind']==('program' if private_verified else 'module_btf') for r in status)
 # A global module disappears while the private file and its code stay live.
 close=next(r['step'] for r in replies if r['op']=='close_global');assert next(r for r in replies if r['op']=='close_view')['step']<good['step']
 global_release=[r for r in replies if any(v['name']=='global-write' for v in r['retired_source_views'])]
 private_release=[r for r in replies if any(v['name']=='private-seek' for v in r['retired_source_views'])]
 assert len(global_release)==len(private_release)==1 and close<global_release[0]['step']<status[0]['step']<private_release[0]['step']
 for label in ['private','global']:
  if label=='private' and private_verified:
   command=next(r for r in commands if r['op']=='prepare')
   assert len(command['bindings'])==1 and command['bindings'][0]['function']=='null_lseek'
   sizes=private['program_sizes'];assert len(sizes)==1 and sizes[0]['function']=='null_lseek' and sizes[0]['jit_bytes']>0
   fields=rows(boot/('fields-'+str(private['step'])+'-0.csv.gz'));assert len(fields)==1 and fields[0]['function']=='1' and fields[0]['offset']=='104' and fields[0]['size']=='8'
   add('private_changed_functions',1,'functions','only the changed seek body; every other file slot retains its global entry')
   add('private_program_jit_bytes',sizes[0]['jit_bytes'],'bytes','loaded BPF program includes its iterator load wrapper; excludes kernel allocation rounding and BTF')
   add('private_program_translated_bytes',sizes[0]['translated_bytes'],'bytes','kernel-reported BPF instruction bytes, including iterator load wrapper')
   add('private_file_field_permissions',len(fields),'fields','original source permits active function1 to store only file position at offset104/size8')
   continue
  versions=json.loads(gzip.decompress((raw/label/'native-versions.json.gz').read_bytes()))['versions']
  assert len(versions)==1 and len(versions[0]['entries'])==1
  target=versions[0]['entries'][0]['target']
  symbols=gzip.decompress((raw/(label+'-native-symbols.log.gz')).read_bytes()).decode().splitlines()[1:]
  bodies={fields[3]:int(fields[1],16) for line in symbols if len(fields:=line.split())==4 and fields[2]=='T' and fields[3].startswith('rt_file_'+label+'_v')}
  assert set(bodies)=={target}
  add(label+'_changed_functions',1,'functions','one extracted changed body; no unchanged callee or kernel text copies')
  add(label+'_changed_body_bytes',bodies[target],'bytes','ELF symbol extent; excludes module metadata and allocation rounding')
  unload=rows(boot/(label+'-unload.csv.gz'));assert len(unload)==1 and unload[0]['module_error']=='0'
  add(label+'_module_unload_ns',unload[0]['elapsed_ns'],'ns','bounded ordinary nonblocking unload retries; attempts='+unload[0]['attempts'])
 add('added_shared_write_refused',-91,'errno','global source check; zero native journal publications')
 add('global_update_reaches_private_object',1,'observations','write_null returns EIO globally; held private null_lseek remains 7')
 add('global_module_unloaded_while_private_live',1,'unloads','private object and its independent '+('verified program' if private_verified else 'module')+' remain usable')
 report_object_link(protected,out)
 refused=[json.loads(line) for line in gzip.decompress((protected/'object-link/object-session.jsonl.gz').read_bytes()).decode().splitlines()][-1]
 assert refused['op']=='prepare_global' and refused['errno']==-95 and refused['reason']=='native_global_comparison_required'
 assert refused['kernel_publications']==0 and refused['descriptor']==-1 and not refused['replacement_verified']
 add('protected_native_global_refused',-95,'errno','unverified native body cannot enter protected admission; zero publication')
 table(out,'results',records,['metric','value','unit','scope','seek_result','write_result','write_errno','elapsed_ns'])
 return dict(file_calls=2000000,source_refusals=1,global_publications=1,private_publications=1,unchanged_callee_copies=0,trust='verified private seek with existing L1 permissions; trusted native global write' if private_verified else 'trusted native modules; no changed-function verifier proof')

def report_mixed_file_rollback(raw,prior,out):
 """A private guard fault preserves the global entry and a co-running view."""
 run=raw/'run' if (raw/'run').exists() else raw
 admission=report_object_link(run,out);assert admission['verified_publications']==2 and admission['refused_batches']==0
 boot=run/'object-link'
 replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 commands=[json.loads(line) for line in gzip.decompress((run/'prepared-session.jsonl.gz').read_bytes()).decode().splitlines()]
 assert all(c['op']!='revoke' for c in commands) and not any(r.get('binding_revoked') for r in replies)
 private={r['name']:r for r in replies if r['op']=='prepare'};assert [private[n]['compared_versions'] for n in ['fault','peer']]==[1,2]
 records=[]
 def add(metric,value,unit,scope,**extra):records.append(dict(metric=metric,value=value,unit=unit,scope=scope,**extra))
 for name in ['fault','peer']:
  reply=private[name];assert reply['errno']==0 and reply['replacement_verified'] and reply['reason']=='shared_state_effects_equal'
  log=gzip.decompress((boot/('verifier-'+str(reply['step'])+'-0.log.gz')).read_bytes()).decode()
  assert "('write_null') is safe for any args that match its prototype" in log
  match=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert match and int(match[2])==1000000
  add('stock_verifier_processed',match[1],'instructions',name+'; independent global function check; unchanged million limit')
 phases=['before','prepared','fault','retry','restored','unloaded'];data={name:rows(boot/('held-'+name+'.csv.gz')) for name in ['fault','peer']}
 assert all(len(r)==6 for r in data.values())
 for samples in data.values():assert len({r['pid'] for r in samples})==len({r['file'] for r in samples})==1
 total=0
 for i,phase in enumerate(phases):
  global_rows=rows(boot/('global-'+phase+'.csv.gz'));assert len(global_rows)==1
  for name,sample in [('fault',data['fault'][i]),('peer',data['peer'][i]),('global',global_rows[0])]:
   seek=7 if phase in ['fault','retry'] else 0;skip=name=='fault' and i<2
   error=40 if name=='fault' and phase=='fault' else 5 if name=='peer' else 0
   written=0 if skip else -1 if error else 1
   count=1 if name=='fault' and i<3 else 3000000 if name=='peer' and phase=='fault' else 100000
   assert sample['phase']==phase and sample['private_view']==str(int(name!='global')) and sample['errors']=='0' and int(sample['calls'])==count
   assert int(sample['seek_result'])==int(sample['seek_after'])==seek and int(sample['write_result'])==written and int(sample['write_errno'])==error
   assert int(sample['seek_calls'])==count+1 and int(sample['write_calls'])==(0 if skip else count) and int(sample['end_ns'])>int(sample['begin_ns'])
   calls=int(sample['seek_calls'])+int(sample['write_calls']);total+=calls
   add('file_calls',calls,'calls',phase+'; '+name,seek_result=seek,seek_after=sample['seek_after'],write_result=written,write_errno=error,elapsed_ns=int(sample['end_ns'])-int(sample['begin_ns']))
 fault=data['fault'][2];peer=data['peer'][2]
 assert int(peer['begin_ns'])<int(fault['end_ns'])<int(peer['end_ns'])
 global_proposals=[r for r in replies if r['op']=='prepare_global'];assert len(global_proposals)==2
 assert [(r['errno'],r['kernel_publications']) for r in global_proposals]==[(-91,0),(0,1)]
 assert [r['reason'] for r in global_proposals]==['source_effects_differ','shared_state_effects_equal']
 assert not global_proposals[1]['replacement_verified'] and global_proposals[1]['trust']=='trusted native module'
 stale=[r for c,r in zip(commands,replies) if c.get('view')=='fault' and c.get('expect_errno')==-130];assert len(stale)==1 and stale[0]['errno']==-130
 status=[(r['name'],r['programs_alive']) for r in replies if r['op']=='status'];assert status==[('fault',1),('peer',1),('fault',0),('peer',1),('peer',0)]
 switches=[r for r in replies if r['op']=='switch_global'];assert [(r['from'],r['to'],r['errno']) for r in switches]==[(0,1,0),(1,0,0)]
 unload=rows(boot/'global-unload.csv.gz');assert len(unload)==1 and unload[0]['module_error']=='0'
 assert gzip.decompress((raw/'verified-fault-source.gz').read_bytes())==gzip.decompress((prior/'trials-resolved/loop.bc.gz').read_bytes())
 direct=prior/'direct/run/object-link';old=[json.loads(line) for line in gzip.decompress((direct/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 assert old[-1]['errno']==-22 and old[-1]['kernel_publications']==0 and b'infinite loop detected' in gzip.decompress((direct/'verifier-2-0.log.gz').read_bytes())
 add('unguarded_source_loop_refused',-22,'errno','retained direct stock rejection of the identical source IR; no budget change')
 add('fault_return_ns',int(fault['end_ns'])-int(fault['begin_ns']),'ns','one ELOOP; file view revoked before return; global seek stays 7')
 add('peer_version_writes',sum(int(r['write_calls']) for r in data['peer']),'calls','EIO body remains selected before/during/after another view fault')
 add('supervisor_revocations',0,'calls','handled error; no explicit revoke operation')
 add('stale_fault_view_refused',-130,'errno','healthy peer view still selectable')
 add('added_global_shared_write_refused',-91,'errno','source proposal refuses before native journal publication')
 add('programs_alive_after_view_close',2,'programs','fault and peer files retain their own code leases')
 add('peer_alive_after_fault_file_close',1,'program','fault program absent; peer version retained')
 add('programs_alive_after_both_file_closes',0,'programs','ID absence only; no physical page reclamation claim')
 add('total_file_calls',total,'calls','actual seek/write counts, including post-write seek observations')
 table(out,'results',records,['metric','value','unit','scope','seek_result','seek_after','write_result','write_errno','elapsed_ns'])
 return dict(file_calls=total,private_verified=2,global_native=1,peer_writes=3500000,fault_ns=int(fault['end_ns'])-int(fault['begin_ns']),supervisor_revocations=0)

def report_shared_sources(raw,controls,prior,out):
 """Independent object controllers share contracts until code disappears."""
 boot=raw/'native-current/object-link';records=[]
 def add(metric,value,unit,scope):records.append(dict(metric=metric,value=value,unit=unit,scope=scope))
 def read(path):return json.loads(gzip.decompress(path.read_bytes()))
 sessions=[]
 for folder in ['', 'concurrent/', 'session-1/', 'session-2/']:
  if folder!='concurrent/':assert int(gzip.decompress((boot/(folder+'controller.rc.gz')).read_bytes()))==0
  sessions.append([json.loads(line) for line in gzip.decompress((boot/(folder+'object-session.jsonl.gz')).read_bytes()).decode().splitlines()])
  assert all(r['errno']==(-91 if r.get('name')=='bad' else 0) for r in sessions[-1])
 accepted=[[r for r in session if r['op']=='prepare' and not r['errno']] for session in sessions]
 assert all(len(r)==1 for r in accepted)
 assert [r[0]['compared_versions'] for r in accepted]==[1,2,3,1]
 assert all(not r[0]['replacement_verified'] and r[0]['kernel_publications']==1 for r in accepted)
 for session in sessions[1:3]:
  bad=[r for r in session if r['op']=='prepare' and r['errno']];assert len(bad)==1 and bad[0]['errno']==-91 and bad[0]['kernel_publications']==0
 retired=[entry for reply in sessions[-1] for entry in reply['retired_source_views']]
 assert len(retired)==3 and len({r['owner'] for r in retired})==3
 assert all(r['contracts']==1 and r['code_kind']=='module_btf' for r in retired)
 for index,count in [(1,2),(2,3)]:
  state=read(boot/('registry-before-'+str(index)+'.json.gz'))
  assert len(state['leases'])==count and len(state['contracts'])==count+1
  assert sum(not r['owner'] for r in state['contracts'])==1
  assert len({r['owner'] for r in state['leases']})==count
 samples={name:rows(boot/(name+'.csv.gz')) for name in ['held','concurrent/second','second','third']};calls=0
 for name,values in samples.items():
  expected=7 if name in ['held','third'] else 0
  assert len(values)==(80 if name=='held' else 21)
  assert all(int(r['sample'])==i and int(r['version'])==expected and r['errors']=='0' and int(r['end_ns'])>int(r['begin_ns']) and r['calls']=='100000' for i,r in enumerate(values))
  calls+=sum(int(r['calls']) for r in values)
 assert int(samples['held'][0]['begin_ns'])<int(samples['concurrent/second'][0]['begin_ns'])<int(samples['concurrent/second'][-1]['end_ns'])<int(samples['held'][-1]['end_ns'])
 assert rows(boot/'pinned.csv.gz')[0]['module_error']=='-11'
 for name in ['unload-original','unload-third']:assert rows(boot/(name+'.csv.gz'))[0]['module_error']=='0'
 tests=list(csv.DictReader((controls/'results.csv').open()));shared=list(csv.DictReader((controls/'shared-results.csv').open()))
 assert len(tests)==11 and len(shared)==7 and all(r['passed']=='1' for r in tests+shared)
 add('independent_controllers',4,'processes','one overlapping pair and two later controllers in the same KVM boot')
 for name,count in zip(['initial','overlapping','after_controller_exit','after_module_unload'],[1,2,3,1]):add(name+'_source_comparisons',count,'versions','one global baseline; live code contracts survive controller exit')
 add('retired_source_contracts',3,'contracts','original module BTF ID absent after ordinary successful module unload')
 add('distinct_same_named_owners',2,'owners','two independent controllers use the name same without overwriting leases')
 add('incompatible_shared_write_refusals',2,'batches','real null_lseek source changes file.f_pos from 0 to 17; zero publication')
 add('unload_with_held_object',-11,'errno','kernel module lease remains owned by the opened file')
 add('native_file_calls',calls,'calls','actual null_lseek; held private return7 and independent same-source return0')
 add('overlapping_timing_intervals',1,'observations','second controller file-call interval lies inside the held version interval; no speed claim')
 add('registry_controls',len(tests)+len(shared),'controls','source-derived ranges, independent-process conflicts, 16 concurrent publications, owner death and corrupt state')
 add('concurrent_host_publications',16,'publications','all contracts and leases survive serialized check/publication; host control only')
 add('dead_lock_owner_recoveries',1,'recoveries','standard robust process-shared mutex; host control, not kernel-code rollback')
 regression=report_mixed_file_rollback(raw/'mixed-current',prior,raw/'mixed-measurement')
 add('verified_mixed_regression_calls',regression['file_calls'],'calls','new KVM; native global update, two verified private versions and independent fault rollback')
 add('verified_regression_supervisor_revocations',regression['supervisor_revocations'],'calls','faulting file revokes in its changed body; healthy peer and global update persist')
 add('changed_kernel_code',0,'changes','same 6aa9c6b58 image; CONFIG_FILE_LOCKING disabled; robust mutex uses existing futex support')
 table(out,'results',records,['metric','value','unit','scope'])
 return dict(controllers=4,native_calls=calls,verified_regression_calls=regression['file_calls'],controls=18)

def report_scheduler_effects(raw,out):
 """Retain scheduler refusals and isolate the one assumption-reader change."""
 from runtime.link.compatibility import compare
 source=raw/'source-rt';records=[];counts={}
 def add(metric,value,unit,**details):records.append(dict(metric=metric,value=value,unit=unit,**details))
 baseline=json.loads(gzip.decompress((source/'original.after.json.gz').read_bytes()))
 for case in ['original','two','write']:
  phases={phase:json.loads(gzip.decompress((source/(case+'.'+phase+'.json.gz')).read_bytes())) for phase in ['before','after']}
  before,after=phases['before'],phases['after'];old=set(before['unresolved']);new=set(after['unresolved'])
  if 'unmodeled_memory_intrinsic:llvm.assume' not in old or new!=old-{'unmodeled_memory_intrinsic:llvm.assume'}:
   raise ValueError('scheduler migration changed another unresolved effect: '+case)
  clean=lambda value:{key:item for key,item in value.items() if key not in ['complete','unresolved']}
  if clean(before)!=clean(after):raise ValueError('scheduler migration changed recorded effects: '+case)
  verdict=compare(baseline,after)
  if before['complete'] or after['complete'] or verdict['allowed'] or verdict['reason']!='unresolved_source_effects':
   raise ValueError('unresolved scheduler source was admitted: '+case)
  for phase,contract in phases.items():
   add('unresolved_classes',len(contract['unresolved']),'classes',case=case,phase=phase,scope='frozen reader pair; source preflight only')
   for reason in contract['unresolved']:add('unresolved_source_class',1,'class',case=case,phase=phase,reason=reason)
  add('source_preflight_allowed',0,'binding',case=case,reason=verdict['reason'],scope='no native scheduler body built or executed')
  add('recorded_effects_unchanged',1,'comparison',case=case,scope='same IR; exact recorded calls, fields, protocols and assumptions')
  counts[case]=len(new)
 controls=list(csv.DictReader((raw/'controls-rt/results.csv').open()))
 expected={'original','return-only','changed-assumption','removed-assumption','changed-store','extra-store','unknown-call','bundled'}
 if {row['case'] for row in controls}!=expected or len(controls)!=len(expected) or any(row['unchanged_events']!='1' or int(row['allowed'])!=(row['case'] in ['original','return-only']) for row in controls):
  raise ValueError('assumption controls incomplete')
 for row in controls:add('assumption_control_passed',1,'control',case=row['case'],reason=row['reason'],allowed=row['allowed'],complete=row['complete'])
 regression=report_native_objects(raw/'native-final',raw/'native-extract')
 add('native_file_regression_calls',regression['native_calls'],'calls',scope='separate real KVM; existing file objects, source refusals and module leases')
 contracts=list(csv.DictReader((raw/'contract-controls/controls.csv').open()))
 if not contracts or any(row['expected']!=row['tool'] or (row['host'] and row['host']!=row['expected']) for row in contracts):
  raise ValueError('existing source contract controls failed')
 add('existing_source_contract_controls',len(contracts),'controls',scope='host source comparisons; no verifier credit')
 tests=gzip.decompress((raw/'host-checks.log.gz').read_bytes()).decode()
 match=re.search(r'Ran (\d+) tests.*?\nOK\s*$',tests,re.S)
 if not match:raise ValueError('runtime host controls failed')
 add('runtime_host_controls',int(match[1]),'controls')
 add('scheduler_versions_published',0,'versions',scope='preflight remains refused; no scheduler binding or performance claim')
 out.mkdir(parents=True,exist_ok=True)
 table(out,'results',records,['metric','value','unit','case','phase','reason','allowed','complete','scope'])
 return dict(scheduler_admissions=0,remaining_unknown_classes=counts['original'],assumption_controls=len(controls),native_file_calls=regression['native_calls'])


def report_scheduler_enums(raw,out):
 """Separate enum-layout source gains from native publication and execution."""
 from runtime.link.compatibility import compare
 records=[]
 def add(metric,value,unit,**details):records.append(dict(metric=metric,value=value,unit=unit,**details))
 def read(path):return json.loads(gzip.decompress(path.read_bytes()))
 roots=sorted(path.name.removesuffix('.after.json.gz') for path in (raw/'cohort').glob('*.after.json.gz'))
 if len(roots)!=10:raise ValueError('scheduler source cohort incomplete')
 totals=dict(before=0,after=0);gained=[]
 for name in roots:
  before=read(raw/('cohort/'+name+'.before.json.gz'));after=read(raw/('cohort/'+name+'.after.json.gz'))
  if set(after['unresolved'])!=set(before['unresolved'])-{'incomplete_source_layout'}:
   raise ValueError('enum reader changed another unresolved source class: '+name)
  if before['complete'] and not after['complete']:raise ValueError('source self-comparison regressed')
  if not before['complete'] and after['complete']:gained.append(name)
  for phase,contract in [('before',before),('after',after)]:
   allowed=compare(contract,contract)['allowed']
   if allowed!=contract['complete']:raise ValueError('unknown scheduler source was accepted')
   totals[phase]+=allowed
   add('source_self_comparison_allowed',int(allowed),'function',function=name,phase=phase,scope='fixed source IR; no verifier or execution credit')
   for reason in contract['unresolved']:add('unresolved_source_class',1,'class',function=name,phase=phase,reason=reason)
 if gained!=['get_rr_interval_fair','preempt_sync']:raise ValueError('unexpected enum source gain: '+str(gained))
 original=read(raw/'policy/original.after.json.gz');receipts=read(raw/'policy/public-preflight.json.gz')
 for name in ['original','policy','write']:
  before=read(raw/('policy/'+name+'.before.json.gz'));after=read(raw/('policy/'+name+'.after.json.gz'))
  result=compare(original,after);expected=name!='write'
  if before['complete'] or not after['complete'] or result['allowed']!=expected or receipts[name]['allowed']!=expected or receipts[name]['errno']!=(0 if expected else -91):
   raise ValueError('scheduler policy source preflight failed: '+name)
  add('policy_source_preflight_allowed',int(expected),'version',function='preempt_sync',case=name,reason=receipts[name]['reason'],scope='public C++ host preflight; no native policy binding')
 controls=list(csv.DictReader((raw/'enum-controls-complete/results.csv').open()))
 if len(controls)!=16:raise ValueError('enum layout controls incomplete')
 for row in controls:add('enum_control_passed',1,'control',case=row['case'],allowed=row['allowed'],reason=row['reason'])
 prior=list(csv.DictReader((raw/'contract-controls/controls.csv').open()))
 if not prior or any(row['expected']!=row['tool'] or (row['host'] and row['host']!=row['expected']) for row in prior):raise ValueError('existing contract control failed')
 add('existing_contract_controls',len(prior),'controls',scope='host source comparison; no verifier credit')
 log=gzip.decompress((raw/'runtime-controls.log.gz').read_bytes()).decode();match=re.search(r'Ran (\d+) tests.*?\nOK\s*$',log,re.S)
 if not match:raise ValueError('runtime controls failed')
 add('runtime_host_controls',int(match[1]),'controls')
 native=report_native_objects(raw/'native-control',raw/'native-extract')
 add('native_file_regression_calls',native['native_calls'],'calls',scope='real KVM; retained native module and original kernel image')
 unit=read(raw/'link-unit/transaction.json.gz')
 if unit['functions']!=['preempt_sync'] or unit['symbols'] or unit['status']!='blocked' or [item['reason'] for item in unit['refusals']]!=['no_surviving_native_copy']:
  raise ValueError('selected inline-unit result changed')
 add('native_policy_unit_prepared',0,'units',function='preempt_sync',reason='no_surviving_native_copy',scope='tested image; source compatibility does not imply an executable update')
 add('scheduler_versions_published',0,'versions',scope='no scheduler binding, verifier gain or performance benefit claimed')
 add('source_complete_before',totals['before'],'functions',scope='ten scoped scheduler source functions')
 add('source_complete_after',totals['after'],'functions',scope='same source IR; enum declarations retained exactly')
 out.mkdir(parents=True,exist_ok=True);table(out,'results',records,['metric','value','unit','function','phase','case','allowed','reason','scope'])
 return dict(source_complete_before=totals['before'],source_complete_after=totals['after'],compatible_policy_source_changes=1,native_file_calls=native['native_calls'],scheduler_publications=0)


def report_file_source_trials(raw,out):
 records=[];faults=peers=0
 for arm in ['public','current']:
  result=report_file_trials(raw/arm,raw/arm/'extract')
  if result['application_faults']!=8 or not result['replacement_verified']:
   raise ValueError('source-compiled callback trials incomplete')
  faults+=result['application_faults'];peers+=result['peer_jobs']
  for row in csv.DictReader((raw/arm/'extract/results.csv').open()):records.append(dict(arm=arm,**row))
  boot=raw/arm/'run/object-link'
  replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
  for reply in replies:
   if reply['op']=='prepare' and not reply['errno']:
    text=gzip.decompress((boot/('verifier-'+str(reply['step'])+'-0.log.gz')).read_bytes()).decode()
    if "('write_null') is safe for any args that match its prototype" not in text:
     raise ValueError('independent callback verification missing')
 visibility=json.loads(gzip.decompress((raw/'visibility.json.gz').read_bytes()))
 if [row['visibility'] for row in visibility]!=['HIDDEN','DEFAULT'] or visibility[0]['body_bytes']!=visibility[1]['body_bytes']:
  raise ValueError('visibility correction changed callback bytecode')
 def add(metric,value,unit,scope,arm='controls'):records.append(dict(arm=arm,metric=metric,value=value,unit=unit,scope=scope))
 add('unchanged_callback_bytecode',len(bytes.fromhex(visibility[0]['body_bytes'])),'bytes','same EIO callback before and after public ELF visibility')
 old=json.loads(gzip.decompress((raw/'loaded-abi-check.json.gz').read_bytes()))
 if old['entries'] or old['refused'][0]['status']!='emitted_native_contract_function':raise ValueError('loaded hidden ABI refusal missing')
 add('hidden_export_publications',0,'views','loaded BTF was static; independent-global native contract refused')
 native=report_native_objects(raw/'native-final',raw/'native-final/extract')
 add('native_file_regression_calls',native['native_calls'],'calls','same updated controller; retained native module and original kernel image')
 controls=gzip.decompress((raw/'context-controls.log.gz').read_bytes()).decode()
 for label,count in [('pure object context closure',16),('native context closure',20),('native RCU graph path comparisons',375000)]:
  if not re.search(re.escape(label)+': '+str(count)+r'\b',controls):raise ValueError('cold closure controls incomplete')
  add(label.replace(' ','_'),count,'host comparisons','actual kernel closure implementation; no scheduler admission claim')
 runtime=gzip.decompress((raw/'runtime-controls-final.log.gz').read_bytes()).decode()
 if not re.search(r'Ran 29 tests\b',runtime) or '\nOK\n' not in runtime:raise ValueError('runtime controls incomplete')
 add('runtime_controls',29,'tests','application evidence, refusal tiers, retirement and native linking')
 out.mkdir(parents=True,exist_ok=True);table(out,'results',records,['arm','metric','value','unit','scope','app','errno','elapsed_ns'])
 return dict(application_faults=faults,same_file_recoveries=faults,global_peer_jobs=peers,verified_callback_views=16,native_control_calls=native['native_calls'],scheduler_publications=0)


def report_scheduler_policy(raw,out,*,run_name='run2',verified=False,extras=True,return_rows=False):
 run=raw/run_name;guest=run/'scheduler-policy'
 def read(path):return gzip.decompress(path.read_bytes()).decode()
 assert read(guest/'controller.rc.gz').strip()=='0'
 assert read(guest/'clock-before.gz').strip()==read(guest/'clock-after.gz').strip()=='tsc'
 assert not re.search(r'BUG:|Kernel panic|Oops:|WARNING:',read(guest/'kernel.log.gz'))
 receipt=json.loads(read(guest/'effects.json.gz'))
 assert receipt['allowed'] and receipt['extension_used'] and receipt['kernel_slot_validated']
 assert receipt['original_effects_complete'] is False and receipt['unresolved_old']
 assert receipt.get('replacement_verified',False)==verified
 original=json.loads(read(run/'original.json.gz'));candidate=json.loads(read(run/'policy.json.gz'))
 assert original['complete'] is False and candidate['complete']
 assert candidate['definitions']['$entry']['effect_free_integer_entry']
 assert not candidate['definitions']['$entry']['blocks']
 assert json.loads(read(run/'declaration.json.gz'))==dict(format=1,closed_syscall_no_effects=True)
 data=rows(guest/'policy.csv.gz');preflight={r['phase']:int(r['result']) for r in data if r['kind']=='preflight'}
 assert set(preflight)=={'undeclared','internal_function','global_write','declared_empty_syscall'}
 assert preflight['declared_empty_syscall']==0 and all(preflight[n]<0 for n in preflight if n!='declared_empty_syscall')
 bindings=[r for r in data if r['kind']=='binding'];assert len(bindings)==1 and bindings[0]['iterations']=='1'
 retired=[r for r in data if r['kind']=='retirement'];assert len(retired)==1 and retired[0]['result']=='0'
 phases=[r for r in data if r['kind']=='phase'];assert len(phases)==15
 assert len({r['checksum'] for r in phases})==1
 assert all(r['result']=='0' and r['iterations']=='400' and int(r['elapsed_ns'])>0 for r in phases)
 grouped={name:sorted([r for r in phases if r['phase']==name],key=lambda r:int(r['round'])) for name in ['native','private','restored']}
 assert all([int(r['round']) for r in group]==list(range(5)) for group in grouped.values())
 output=[]
 def add(kind,phase,metric,value,unit,scope,round=''):
  output.append(dict(kind=kind,round=round,phase=phase,metric=metric,value=value,unit=unit,scope=scope))
 for row in phases:
  for metric,unit in [('elapsed_ns','ns'),('select_ns','ns'),('voluntary','switches'),('involuntary','switches'),('peer_blocks','blocks')]:
   add('sample',row['phase'],metric,row[metric],unit,'same worker; fixed 400 yields and 1638400 loop iterations',row['round'])
 for phase,group in grouped.items():
  for metric,unit in [('elapsed_ns','ns'),('select_ns','ns'),('voluntary','switches'),('involuntary','switches'),('peer_blocks','blocks')]:
   add('median',phase,metric,statistics.median(int(r[metric]) for r in group),unit,'five rounds; scheduling policy tradeoff')
 ratios=[min(int(n['elapsed_ns']),int(r['elapsed_ns']))/int(p['elapsed_ns']) for n,p,r in zip(grouped['native'],grouped['private'],grouped['restored'])]
 add('summary','private','median_paired_speedup',statistics.median(ratios),'ratio','faster native/restored time divided by private time; not linking overhead')
 add('control','','successful_yields',sum(int(r['iterations']) for r in phases),'calls','all return zero; equal fixed-work checksum')
 add('control','','source_refusals',3,'cases','undeclared replacement; ordinary function boundary; global write')
 add('control','','original_effects_complete',0,'boolean','unknown original effects retained; explicit declared closed-syscall removal only')
 if verified:
  proof=receipt['proof'];assert proof['global_export'] and proof['revocable_binding'] and proof['verified_insns']>0 and proof['jited_bytes']>0
  assert 'is safe for any args that match its prototype' in read(guest/'verifier.log.gz')
  assert retired[0]['phase']=='program'
  for metric in ['program_id','program_type','verified_insns','xlated_bytes','jited_bytes']:add('proof','',metric,proof[metric],'count' if metric not in ['xlated_bytes','jited_bytes'] else 'bytes','actual stock-admitted program; loaded global BTF; native callable contract')
  add('control','','program_retired',1,'program','loader closes before work; view retains code; ID disappears after tasks/views drain')
  add('control','','guard_fault_rollback_shown',0,'boolean','effect-free body needs no inserted checks; explicit restoration measured')
  add('control','','protected_admission_shown',0,'boolean','stock proof covers changed body; general compiler-guard fault rollback remains open')
 else:
  add('control','','native_fault_rollback_shown',0,'boolean','trusted native module; explicit restoration measured')
  add('control','','protected_admission_shown',0,'boolean','no verifier safety or termination claim for this native policy')
  add('control','','module_retired',1,'module','held while view is live; unload after task/view retirement')
 if extras:
  for name,path in [('alias_controls',raw/'alias-controls/results.csv'),('closed_syscall_controls',raw/'closed-controls/results.csv')]:
   controls=list(csv.DictReader(io.StringIO(path.read_text())));add('host','',''+name,len(controls),'cases','host diagnostic; no KVM admission credit')
  controls=rows(raw/'contract-controls.csv.gz');assert len(controls)==97
  add('host','','existing_compatibility_controls',len(controls),'cases','default comparison and host preflight regression')
  types=json.loads(read(raw/'image/table-entry-types.json.gz'))
  retained=[r for r in types['rows'] if r['function']=='__x64_sys_sched_yield' and r['status']=='retained']
  assert len(retained)==1 and retained[0]['table']=='sys_call_table' and retained[0]['index']==24
  add('metadata','','target_table_type_completed',1,'function','actual ELF table slot24; source C ABI; old BTF type/string prefixes preserved')
 summary=dict(rounds=5,phases=len(phases),median_paired_speedup=statistics.median(ratios),original_effects_complete=False,trust='stock verified eBPF' if verified else 'native module',protected=False)
 if return_rows:return summary,output
 out.mkdir(parents=True,exist_ok=True);table(out,'results',output)
 return summary

def report_verified_scheduler_policy(raw,out):
 output=[];summaries={}
 for arm,run_name,verified in [('verified','admitted',True),('native','native',False)]:
  summary,extracted=report_scheduler_policy(raw,out,run_name=run_name,verified=verified,extras=False,return_rows=True)
  summaries[arm]=summary;output.extend(dict(arm=arm,**row) for row in extracted)
 for name,run_name,reason in [('private-scope','run','independent global proof'),('alias-name','run2','actual verified syscall-table binding')]:
  directory=raw/run_name/'scheduler-policy'
  assert gzip.decompress((directory/'controller.rc.gz').read_bytes()).strip()==b'1'
  assert reason in gzip.decompress((directory/'policy.err.gz').read_bytes()).decode()
  data=rows(directory/'policy.csv.gz');assert not any(r['kind'] in ['binding','phase'] for r in data)
  output.append(dict(arm='refusal',kind='control',round='',phase=name,metric='kernel_publications',value=0,unit='bindings',scope='loaded candidate refused before selection; raw diagnostic retained'))
 controls=list(csv.DictReader((raw/'export-final/results.csv').open()));assert len(controls)==4
 assert all(r['private_callee_preserved']=='1' and r['bytecode_unchanged']=='1' for r in controls)
 output.append(dict(arm='host',kind='control',round='',phase='',metric='export_scope_and_code_controls',value=len(controls),unit='cases',scope='public alias/hidden export/private root/Linux syscall; private callees preserved; identical bytecode'))
 out.mkdir(parents=True,exist_ok=True);table(out,'results',output)
 return summaries

def report_scheduler_loop_fault(raw,out):
 run=raw/'run';direct=run/'scheduler-policy';checked=run/'checked/scheduler-policy'
 def read(path):return gzip.decompress(path.read_bytes()).decode()
 for directory in [direct,checked]:
  assert read(directory/'controller.rc.gz').strip()=='0'
  assert read(directory/'clock-before.gz').strip()==read(directory/'clock-after.gz').strip()=='tsc'
  assert not re.search(r'BUG:|Kernel panic|Oops:|WARNING:',read(directory/'kernel.log.gz'))
 refusal=json.loads(read(direct/'direct-loop.json.gz'))
 assert refusal['stock_verifier_attempted'] and refusal['load_errno']<0 and refusal['kernel_publications']==0
 assert 'infinite loop detected' in read(direct/'direct-loop-verifier.log.gz')
 source=json.loads(read(run/'loop.json.gz'));assert source['complete'] and source['definitions']['$entry']['effect_free_integer_entry'] and not source['definitions']['$entry']['blocks']
 data=rows(checked/'policy.csv.gz');faults=[r for r in data if r['kind']=='fault'];assert len(faults)==1
 fault=faults[0];assert fault['result']=='40' and fault['iterations']=='1' and int(fault['elapsed_ns'])>0 and int(fault['peer_blocks'])>0
 phases=[r for r in data if r['kind']=='phase'];assert [r['phase'] for r in phases]==['native','private','automatic_restored']
 assert all(r['iterations']=='400' and r['result']=='0' for r in phases) and len({r['checksum'] for r in phases})==1
 assert phases[-1]['select_ns']=='0'
 isolation={r['phase']:r for r in data if r['kind']=='isolation'};assert isolation['stable_expected_view']['result']=='0'
 retired={r['phase']:r for r in data if r['kind']=='retirement'};assert set(retired)=={'fault_program','stable_program'} and all(r['result']=='0' for r in retired.values())
 peers={r['phase']:r for r in data if r['kind']=='peer'};assert set(peers)=={'global','stable_policy'} and all(r['result']=='0' and int(r['peer_blocks'])>0 for r in peers.values())
 receipt=json.loads(read(checked/'fault-effects.json.gz'));assert receipt['allowed'] and receipt['compared_versions']==2 and receipt['compiler_fault_operation']=='bpf_ebpfos_task_view_revoke'
 proof=receipt['proof'];assert proof['global_export'] and proof['revocable_binding'] and proof['verified_insns']>0
 assert 'is safe for any args that match its prototype' in read(checked/'loop-verifier.log.gz')
 baseline=json.loads(read(checked/'effects.json.gz'));assert baseline['original_effects_complete'] is False and len(baseline['unresolved_old'])==8
 compiler=read(run/'task-loop-check.log.gz');assert '__x64_sys_sched_yield edges=1' in compiler and 'total=1 source_proved=0' in compiler
 controls=list(csv.DictReader((raw/'scope-controls/results.csv').open()));assert len(controls)==15 and all(r['passed']=='1' for r in controls)
 output=[]
 def add(kind,phase,metric,value,unit,scope):output.append(dict(kind=kind,phase=phase,metric=metric,value=value,unit=unit,scope=scope))
 add('direct','','load_errno',refusal['load_errno'],'errno','actual stock rejection; infinite loop; zero publication')
 add('source','','resident_versions_compared',2,'versions','original plus stable version; shared source effects; declared effect removal')
 add('source','','original_unresolved_effects',8,'effects','retained; no complete original scheduler effects claim')
 add('compiler','','inserted_backedge_checks',1,'checks','stock timed may_goto; changed function only; no source termination proof')
 add('compiler','','host_scope_controls',len(controls),'cases','unsafe effects refused; unchanged providers/default exits/source bounds preserved')
 for key in ['program_id','program_type','verified_insns','xlated_bytes','jited_bytes']:add('proof','checked_loop',key,proof[key],'count' if 'bytes' not in key else 'bytes','actual loaded program; independently verified global and native callable contract')
 for row in phases:
  for metric,unit in [('elapsed_ns','ns'),('select_ns','ns'),('involuntary','switches'),('peer_blocks','blocks')]:add('phase',row['phase'],metric,row[metric],unit,'one fixed-work sample; 400 yields; equal checksum; no isolated overhead inference')
 add('fault','loop_budget','elapsed_ns',fault['elapsed_ns'],'ns','actual guarded execution returns ELOOP and revokes calling task')
 add('fault','loop_budget','errno',fault['result'],'errno','one actual source-loop budget failure; original unbounded version never runs')
 add('fault','loop_budget','stable_peer_calls',fault['peer_blocks'],'calls','healthy selected peer progress across the measured fault interval')
 add('isolation','stable_policy','active_view_matches',1,'boolean','cold compare-and-request validates the same existing stable view after other task faults')
 add('isolation','automatic_restored','successful_yields',400,'calls','no manager restore between failure and these native calls')
 add('isolation','fault_program','retired_while_worker_alive',isolation['fault_program_retired_worker_alive']['result'],'boolean','program ID absent while faulted process continues native execution')
 for phase,row in peers.items():add('peer',phase,'completed_blocks_or_calls',row['peer_blocks'],'blocks' if phase=='global' else 'calls','healthy global CPU peer or stable selected policy; zero errors')
 for phase,row in retired.items():add('retirement',phase,'polls_until_id_absent',row['iterations'],'polls','loader closed; fault view descriptors closed before execution; selected task held graph')
 add('scope','','stateful_NULL_index_object_faults_shown',0,'boolean','only an effect-free integer-returning task entry is supported here')
 out.mkdir(parents=True,exist_ok=True);table(out,'results',output)
 return dict(fault_errno=40,fault_ns=int(fault['elapsed_ns']),post_fault_native_calls=400,stable_peer_calls=int(peers['stable_policy']['peer_blocks']),scope_controls=len(controls))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path,nargs='+');p.add_argument('--out',type=Path,required=True);p.add_argument('--kind',choices=['named','object-link','object-check','object-retirement','native-objects','mixed-component','verified-fields','verified-applications','typed-file-views','memory-device-views','file-open-costs','file-trials','file-loop-fault','file-direct-fault','source-retirement','shared-sources','global-file','verified-global-file','mixed-file-rollback','file-source-trials','scheduler-effects','scheduler-enums','scheduler-policy','verified-scheduler-policy','scheduler-loop-fault'],default='named');p.add_argument('--retained-controls',type=Path,help='prior verified-fields controls, identified separately in the CSV');p.add_argument('--additional-run',type=Path,action='append',default=[],help='additional complete component application/rollback runs');a=p.parse_args()
 if a.kind=='verified-applications':
  if len(a.raw)!=1:p.error('verified-applications requires current source-checked component trials')
  print(json.dumps(report_mixed_component(a.raw[0],a.out,verified_fields=True,application_only=True)));return
 if a.kind=='verified-fields':
  if len(a.raw)!=1:p.error('verified-fields requires source-field component trials')
  print(json.dumps(report_mixed_component(a.raw[0],a.out,verified_fields=True,retained_controls=a.retained_controls,additional_runs=a.additional_run)));return
 if a.kind=='mixed-component':
  if len(a.raw)!=1:p.error('mixed-component requires native/verified composition trials')
  print(json.dumps(report_mixed_component(a.raw[0],a.out)));return
 if a.kind=='typed-file-views':
  if len(a.raw)!=2:p.error('typed-file-views requires typed file trials and previous fixed-memory refusal')
  print(json.dumps(report_typed_file_views(*a.raw,a.out)));return
 if a.kind=='memory-device-views':
  if len(a.raw)!=2:p.error('memory-device-views requires native/verified sessions and retained direct-rejection root')
  print(json.dumps(report_memory_device_views(*a.raw,a.out)));return
 if a.kind=='file-open-costs':
  if len(a.raw)!=5:p.error('file-open-costs requires original/optimized KVM sessions, zero-fix source preflight, verified regression and retained direct-rejection root')
  print(json.dumps(report_file_open_costs(*a.raw,a.out)));return
 if a.kind=='shared-sources':
  if len(a.raw)!=3:p.error('shared-sources requires cross-controller KVM root, registry controls and retained direct-rejection root')
  print(json.dumps(report_shared_sources(*a.raw,a.out)));return
 if a.kind=='mixed-file-rollback':
  if len(a.raw)!=2:p.error('mixed-file-rollback requires execution and retained direct-rejection root')
  print(json.dumps(report_mixed_file_rollback(*a.raw,a.out)));return
 if a.kind=='verified-global-file':
  if len(a.raw)!=2:p.error('verified-global-file requires verified-private/global execution and protected-refusal sessions')
  print(json.dumps(report_global_file(*a.raw,a.out,private_verified=True)));return
 if a.kind=='global-file':
  if len(a.raw)!=2:p.error('global-file requires object/global execution and protected-refusal sessions')
  print(json.dumps(report_global_file(*a.raw,a.out)));return
 if a.kind=='source-retirement':
  if len(a.raw)!=4:p.error('source-retirement requires verified/native trials, registry controls and prior compiler controls root')
  print(json.dumps(report_source_retirement(*a.raw,a.out)));return
 if a.kind=='file-direct-fault':
  if len(a.raw)!=3:p.error('file-direct-fault requires trials, direct rejection and controls root')
  print(json.dumps(report_file_direct_fault(*a.raw,a.out)));return
 if a.kind=='file-loop-fault':
  if len(a.raw)!=4:p.error('file-loop-fault requires trials, direct rejection, old binding refusal and callback controls')
  print(json.dumps(report_file_loop_fault(*a.raw,a.out)));return
 if a.kind=='scheduler-loop-fault':
  if len(a.raw)!=1:p.error('scheduler-loop-fault requires one direct/checked fault workflow')
  print(json.dumps(report_scheduler_loop_fault(a.raw[0],a.out)));return
 if a.kind=='verified-scheduler-policy':
  if len(a.raw)!=1:p.error('verified-scheduler-policy requires one paired native/verified run')
  print(json.dumps(report_verified_scheduler_policy(a.raw[0],a.out)));return
 if a.kind=='scheduler-policy':
  if len(a.raw)!=1:p.error('scheduler-policy requires one source/guest/control run')
  print(json.dumps(report_scheduler_policy(a.raw[0],a.out)));return
 if a.kind=='file-source-trials':
  if len(a.raw)!=1:p.error('file-source-trials requires the paired kernel runs and native control')
  print(json.dumps(report_file_source_trials(a.raw[0],a.out)));return
 if a.kind=='scheduler-enums':
  if len(a.raw)!=1:p.error('scheduler-enums requires one completed paired source and KVM control run')
  print(json.dumps(report_scheduler_enums(a.raw[0],a.out)));return
 if a.kind=='scheduler-effects':
  if len(a.raw)!=1:p.error('scheduler-effects requires one completed shared source/regression run')
  print(json.dumps(report_scheduler_effects(a.raw[0],a.out)));return
 if a.kind=='file-trials':
  if len(a.raw) not in [1,2]:p.error('file-trials requires application trials and an optional native-object regression')
  print(json.dumps(report_file_trials(a.raw[0],a.out,a.raw[1] if len(a.raw)==2 else None)));return
 if a.kind=='native-objects':
  if not 1<=len(a.raw)<=3:p.error('native-objects requires native objects, optional verified regression, optional journal regression')
  print(json.dumps(report_native_objects(a.raw[0],a.out,*a.raw[1:])));return
 if a.kind=='object-retirement':
  if len(a.raw) not in [1,2]:p.error('object-retirement requires one raw directory and an optional original-object regression')
  print(json.dumps(report_object_retirement(a.raw[0],a.out,a.raw[1] if len(a.raw)==2 else None)));return
 if a.kind=='object-check':
  if len(a.raw)!=1:p.error('object-check needs one raw directory')
  print(json.dumps(report_object_check(a.raw[0].resolve(),a.out.resolve())));return
 if a.kind=='object-link':
  results=[report_object_link(raw,a.out if len(a.raw)==1 else raw/'report') for raw in a.raw]
  if len(a.raw)>1:a.out.mkdir(parents=True,exist_ok=True);table(a.out,'results',results)
  print(json.dumps(results))
 else:
  if len(a.raw)!=1:p.error('named report takes one raw directory')
  print(json.dumps(report(a.raw[0],a.out)))

if __name__=='__main__':main()
