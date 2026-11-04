#!/usr/bin/env python3
"""Keep RQ2 measurement brackets and native comparisons explicit."""
import argparse,collections,csv,gzip,io,json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));rows=[]
 compact=any(r['label']=='scale_cohort'and r['available']for r in plan['sources'])
 sources={r['label']:r for r in plan['sources']};tables={label:list(csv.DictReader(gzip.open(raw/(label+'.csv.gz'),'rt')))for label,fact in sources.items()if fact['available']}
 def add(kind,label,**values):rows.append(dict(kind=kind,source=label if compact else sources[label]['source'],**values))
 for fact in plan['sources']:add('source_status',fact['label'],status='available'if fact['available']else'missing',value=fact.get('rows',0),**(dict(scope='')if compact else{}))
 inherited=tables.get('inherited',[]);traced=set();names={}
 for r in inherited:
  kind=r['kind']
  if kind=='inherited_body_price':
   traced.add(r['function']);add('traced_body_price','inherited',method='historical traced spans',**{k:r[k]for k in ['protocol','function','matched_classes','native_ns','compiled_ns','ratio_native','scope']})
  elif kind=='inherited_probe_free_workload':add('historical_probe_free_workload','inherited',method='historical separate boots',**{k:r[k]for k in ['protocol','workload','repeat','native_ns','compiled_ns','ratio_native','native_samples','compiled_samples','scope']})
  elif kind=='name_coverage':
   names[r['function']]=r;add('name_coverage','inherited',**{k:r[k]for k in ['function','active','sampled','body_matched','suspended_classes','status']})
  elif kind=='remaining_stop':add('traced_remaining_stop','inherited',**{k:r[k]for k in ['function','protocol','status','stage','message']})
 if inherited:
  counts={r['metric']:r['value']for r in inherited if r['kind']=='count'}
  if len(names)!=int(counts['requested'])or len(traced)!=int(counts['inherited_body_matched']):raise ValueError('inherited coverage differs')
 controlled=set();method_groups=collections.defaultdict(list)
 for label in ['tsc','inode','vm','anon_scale','name_scale','vm_tsc','fault_space']:
  table=tables.get(label,[])
  def clock(r):return r.get('clock')or'tsc'
  prices={(clock(r),r['function'],r['copy'],r['arm']):r for r in table if r['kind']=='incremental_price'}
  if len(prices)!=sum(r['kind']=='incremental_price'for r in table):raise ValueError('duplicate controlled source cell')
  marginal_ratios={(clock(r),r['function'],r['copy'],r['arm']):float(r['ratio'])for r in table if r['kind']=='incremental_native_comparison'}
  for key,r in prices.items():
   if r['arm']=='native':continue
   native=prices[key[:3]+('native',)];compiled_ns=float(r['median_ns_per_call']);native_ns=float(native['median_ns_per_call']);ratio=compiled_ns/native_ns
   if not math.isclose(ratio,marginal_ratios[key],rel_tol=1e-12):raise ValueError('controlled native pairing differs')
   controlled.add(r['function']);method_groups[label,key[0],r['function']].append(r)
   add('controlled_per_call',label,method='paired16384-minus4096 windows',function=r['function'],clock=key[0],copy=r['copy'],arm=r['arm'],native_ns=native_ns,compiled_ns=compiled_ns,ratio_native=ratio,scope='includes recipe/readback/loop/test API variance')
  curves={(clock(r),r['function'],r['copy'],r['arm'],r['count']):r for r in table if r['kind']=='request_curve'}
  for r in table:
   if r['kind']!='request_native_comparison'or int(r['count'])not in plan['request_counts']:continue
   key=(clock(r),r['function'],r['copy'],r['arm'],r['count']);value=float(curves[key]['median_request_ns']);native=float(curves[key[:3]+('native',key[4])]['median_request_ns']);ratio=value/native
   if not math.isclose(ratio,float(r['ratio']),rel_tol=1e-12):raise ValueError('request median pairing differs')
   add('controlled_request',label,method='complete request bracket',function=r['function'],clock=key[0],copy=r['copy'],arm=r['arm'],count=r['count'],native_ns=native,compiled_ns=value,ratio_native=ratio,scope='direct native driver versus stock test API')
  # Preserve actual clock refusals, including the exhausted second-copy retry.
  observations=[r for r in table if r['kind']=='clock_guest_outcome']
  if observations:
   for r in observations:add('clock_guest_outcome',label,clock=r['clock'],protocol=r['guest'],status='clock refused'if r['clock_refused']=='True'else'completed',value=r['returncode'],scope='no admissions for clock refusals')
  else:
   for r in table:
    if r['kind']=='clock_refusal':add('clock_guest_outcome',label,clock=clock(r),copy=r['copy'],status='clock refused',message=r['message'],scope='pre-admission refusal retained by source')
 # These fixtures use the original paired controller rather than the curve controller.
 for label in ['anon','name_int']:
  paired=tables.get(label,[]);function=next((r['value']for r in paired if r['kind']=='protocol'and r['metric']=='function'),None)
  clocks={r['copy']:r['clock']for r in paired if r['kind']=='guest_clock'};natives={r['copy']:float(r['ns_per_call'])for r in paired if r['kind']=='call_price'and r['arm']=='native'}
  for r in paired:
   if r['kind']!='call_price'or r['arm']=='native':continue
   c=clocks[r['copy']];value=float(r['ns_per_call']);native=natives[r['copy']]
   controlled.add(function);method_groups[label,c,function].append(r)
   scope='private VMA/list graph preparation,loop and test API variance;original paired controller'if label=='anon'else'private qstr/name preparation,loop and test API variance;original paired controller'
   add('controlled_per_call',label,method='paired16384-minus4096 windows;16-request bursts',function=function,clock=c,copy=r['copy'],arm=r['arm'],native_ns=native,compiled_ns=value,ratio_native=value/native,scope=scope)
 ro=tables.get('ro',[])
 for r in ro:
  if r['kind']!='per_call_price'or r['arm']=='native':continue
  controlled.add('d_op_flags');method_groups['ro','hpet','d_op_flags'].append(r)
  add('controlled_per_call','ro',method='16k-4k',function='d_op_flags',clock='hpet',copy=r['copy'],arm=r['arm'],native_ns=r['native_ns'],compiled_ns=r['median_ns'],ratio_native=r['ratio_native'])
 if ro:add('method_scope','ro',protocol='controlled_per_call',method='16k-4k',scope='16/request;NULL/empty128B;recipe/loop/API;callbacks excluded')
 complete_tsc=set()
 for(label,c,function),group in sorted(method_groups.items()):
  copies={r['copy']for r in group};done=len(copies)==2
  if c=='tsc'and done:complete_tsc.add(function)
  add('controlled_method',label,function=function,clock=c,loaded_instances=len(group),completed_guest_copies=len(copies),clock_complete=done,scope='each copy has three separately admitted instances')
 concurrent=set()
 for label in ['concurrent','stateful','anon_concurrent','name_concurrent','fault_concurrent']:
  for r in tables.get(label,[]):
   if label!='concurrent'and r['kind']!='batch_quantile':continue
   concurrent.add(r['function']);add('controlled_concurrent',label,method='1024 calls/request;128 requests/worker',function=r['function'],clock='hpet',copy=r['copy'],arm=r['arm'],workers=r['workers'],native_ns=r['native_batch_median_ns'],compiled_ns=r['batch_median_ns'],ratio_native=float(r['batch_median_ns'])/float(r['native_batch_median_ns']),paired_ratio_median=r['paired_batch_ratio_native'],paired_ratio_p95=r['paired_batch_ratio_p95_native'],separate_p95_ratio=r['p95_batch_ratio_native'],paired_p05_scaling=r['paired_throughput_p05_vs_one'],scope='ratio_native uses batch medians;paired statistics separate')
 scale_names=set();scale_cells=0;scale_methods=collections.defaultdict(set)
 for scale_label in ['fault_scale','scale_cohort']:
  for r in tables.get(scale_label,[]):
   if r['kind']!='batch_quantile':continue
   scale_names.add(r['function']);scale_cells+=1;scale_methods[scale_label,r['function']].add((r['copy'],r['arm']))
   add('controlled_scale',scale_label,method='8 vCPUs;1024 calls/request;128 requests/caller',function=r['function'],clock='hpet',copy=r['copy'],arm=r['arm'],workers=r['workers'],native_ns=r['native_batch_median_ns'],compiled_ns=r['batch_median_ns'],ratio_native=float(r['batch_median_ns'])/float(r['native_batch_median_ns']),paired_ratio_median=r['paired_batch_ratio_native'],paired_ratio_p95=r['paired_batch_ratio_p95_native'],separate_p95_ratio=r['p95_batch_ratio_native'],paired_p05_scaling=r['paired_throughput_p05_vs_one'],scope='16 callers oversubscribe8 CPUs'if int(r['workers'])==16 else'one private caller per active guest CPU')
 for(label,function),instances in sorted(scale_methods.items()):add('controlled_scale_method',label,function=function,clock='hpet',loaded_instances=len(instances),completed_guest_copies=len({copy for copy,arm in instances}),clock_complete=len(instances)==6,scope='eight guest CPUs;16 callers oversubscribed;copies remain separate')
 for label in ['git_size','git_concurrent','git_delta','git_mixed','git_mixed_scale']:
  for r in tables.get(label,[]):
   if r['kind']=='native_comparison':
    extra=dict(clock='hpet',paired_ratio_median=r['paired_batch_ratio_median'],paired_ratio_p95=r['paired_batch_ratio_p95'],separate_p95_ratio=r['separate_p95_batch_ratio'])if label in ['git_mixed','git_mixed_scale']else{}
    add('application_native_ratio',label,method='ratio of mean Git job/batch times;eight vCPUs;16 callers oversubscribe8 CPUs'if label=='git_mixed_scale'else'ratio of mean Git job/batch times',workload='git-index-pack',fixture=r.get('case')or r.get('fixture'),copy=r['copy'],arm=r['arm'],workers=r.get('workers')or'1',payload_bytes=r.get('source_bytes',''),reference=r['native'],ratio_native=r['ratio'],scope='includes fork/exec/dispatch/wait;warm input',**extra)
   elif r['kind']=='forced_gain':add('application_forced_gain',label,workload='git-index-pack',fixture=r.get('case')or r.get('fixture'),copy=r['copy'],workers=r.get('workers')or'1',value=r['percent'],unit='percent',scope='versus original compiled CRC;eight vCPUs;16 callers oversubscribe8 CPUs;no new selection/credit'if label=='git_mixed_scale'else'versus original compiled CRC;no new selection/credit')
 for label in ['reuse','fresh_reuse','fresh_delta','matched_delta','mixed_reuse','eight_reuse']:
  for r in tables.get(label,[]):
   if r['kind']=='qualification_decision':
    for key in ['realized_savings_ns','accounted_reuse_net_ns']:add('agent_accounting',label,copy=r['copy'],metric=key,value=r[key],unit='ns',scope='retained existing component;bounded episode ledger')
    if label in ['fresh_reuse','fresh_delta','matched_delta','mixed_reuse','eight_reuse']and r['reuse_keep']=='1':
     for field,reference in [('future_ratio_native','native Linux-source'),('future_ratio_zlib','default zlib')]:add('application_native_ratio',label,method='median paired eight-job batch ratio;native audit each16th batch'if label=='eight_reuse'else'median paired Git job ratio;native audit each16th block',workload='git-index-pack',fixture='retained mixed packs;eight callers'if label=='eight_reuse'else'retained50/25/25 mixed packs'if label=='mixed_reuse'else'fresh delta-rich32 objects'if label in ['fresh_delta','matched_delta']else'fresh uniform2MiB',copy=r['copy'],arm='selected retained proposal',workers=8 if label=='eight_reuse'else 1,reference=reference,ratio_native=r[field],scope=('conditional eight-job batches;eight vCPUs;8192 jobs in1024 future batches;fixed retained packs;fork/exec/release/wait'if label=='eight_reuse'else'conditionally retained rollout;premeasured mixed packs and schedule fixed before qualification;fork/exec/dispatch/wait;warm input'if label=='mixed_reuse'else'conditionally retained rollout;fresh future input fixed before qualification;includes fork/exec/dispatch/wait;warm input'))
   elif r['kind']=='calibration_native_ratio':add('application_native_ratio',label,method=r['method'],workload='git-index-pack',fixture='retained mixed calibration packs;eight callers'if label=='eight_reuse'else'retained50/25/25 mixed calibration packs'if label=='mixed_reuse'else'fresh delta-rich calibration32 objects',copy=r['copy'],arm=r['arm'],workers=8 if label=='eight_reuse'else 1,reference='native Linux-source'if r['native']in ['base','native-source']else'default zlib',ratio_native=r['ratio'],scope='qualification only;future execution remains conditional;fork/exec/dispatch/wait included;warm input')
   elif r['kind']=='observed_audit_ledger':
    for key in ['balance_after_observed_audits_ns','balance_after_audits_and_history_ns']:add('agent_accounting',label,copy=r['copy'],metric=key,value=r[key],unit='ns',scope='audit/history balance;later reporting/billing unpriced')
 for label in ['large_eight','long_reuse']:
  for r in tables.get(label,[]):
   if r['kind']=='qualification_decision':
    for key in ['realized_savings_ns','accounted_reuse_net_ns']:add('agent_accounting',label,copy=r['copy'],metric=key,value=r[key],unit='ns',scope='retained component;16MiB uniform eight-caller bounded episode ledger')
    if r['reuse_keep']=='1':
     for field,reference in [('future_ratio_native','native Linux-source'),('future_ratio_zlib','default zlib')]:add('application_native_ratio',label,method='median paired eight-job batch ratio;native audit each16th batch',workload='git-index-pack',fixture='uniform16MiB;eight callers',copy=r['copy'],arm='selected retained proposal',workers=8,payload_bytes=16777216,reference=reference,ratio_native=r[field],scope=('conditional future;16384 jobs in2048 eight-job batches;fork/exec/release/wait;warm input'if label=='long_reuse'else'conditional future;8192 jobs in1024 eight-job batches;fork/exec/release/wait;warm input'))
   elif r['kind']=='calibration_native_ratio':add('application_native_ratio',label,method=r['method'],workload='git-index-pack',fixture='uniform16MiB;eight callers',copy=r['copy'],arm=r['arm'],workers=8,payload_bytes=16777216,reference='native Linux-source'if r['native']=='native-source'else'default zlib',ratio_native=r['ratio'],scope='qualification only;future execution conditional;fork/exec/release/wait;warm input')
   elif r['kind']=='observed_audit_ledger':
    for key in ['balance_after_observed_audits_ns','balance_after_audits_and_history_ns']:add('agent_accounting',label,copy=r['copy'],metric=key,value=r[key],unit='ns',scope='16MiB eight-caller audit/history balance;reporting/billing unpriced')
 for r in tables.get('git_cpu',[]):
  if r['kind']!='cpu_native_comparison'or r['workers']not in ['8','16']:continue
  if not r['paired_batch_ratio_median']:
   add('application_CPU_outcome','git_cpu',workload='git-index-pack',workers=r['workers'],copy=r['copy'],arm=r['arm'],reference=r['native'],status='native counter denominator zero');continue
  add('application_CPU_native_ratio','git_cpu',method='child task-clock;96 paired batches',workload='git-index-pack',fixture='retained50/25/25 mix',copy=r['copy'],arm=r['arm'],workers=r['workers'],reference=r['native'],ratio_native=r['ratio'],paired_ratio_median=r['paired_batch_ratio_median'],paired_ratio_p95=r['paired_batch_ratio_p95'],clock='task-clock')
 if'git_cpu'in tables:add('method_scope','git_cpu',protocol='application_CPU_native_ratio',method='child task-clock;96 paired batches',scope='Git and descendant scheduled time from enable before release until exit;controller CPU excluded;host descheduling can count;ratio_native uses sums;paired statistics separate;forced retained proposal,no agent credit')
 for r in tables.get('matched_git',[]):
  if r['kind']not in ['cpu_native_comparison','native_comparison']or r['arm']!='selected'or r['native']!='native-candidate':continue
  cpu=r['kind']=='cpu_native_comparison'
  add('application_CPU_native_ratio'if cpu else'application_native_ratio','matched_git',method='96 paired Git batches;identical four-byte candidate',workload='git-index-pack',fixture='retained50/25/25 mix',copy=r['copy'],arm=r['arm'],workers=r['workers'],reference=r['native'],ratio_native=r['ratio'],paired_ratio_median=r['paired_batch_ratio_median'],paired_ratio_p95=r['paired_batch_ratio_p95'],clock='task-clock'if cpu else'hpet')
 if'matched_git'in tables:
  for c in ['task-clock','hpet']:add('method_scope','matched_git',clock=c,protocol='application_CPU_native_ratio'if c=='task-clock'else'application_native_ratio',method='96 paired Git batches;identical four-byte candidate',scope='same retained four-byte candidate C++ built natively with clang++18 -O2 -fPIC;same public zlib adapter and8192-byte chunks;compiled objects and inputs unchanged;whole-job CPU and wall,not isolated CRC call;CPU includes descendants and possible host descheduling,excludes controller;wall includes fork/exec/release/wait/counter setup;checking/readout afterward;8vCPUs,16callers oversubscribe;forced proposal,no agent credit')
 for r in tables.get('openssl_cpu',[]):
  if r['kind']!='native_comparison'or r['size']!='67108864'or r['workers']not in ['8','16']:continue
  matched='native-16'if r['arm']=='original'else'native-128'
  if r['native']not in [matched,'openssl-default']:continue
  kind='application_CPU_native_ratio'if r['clock']=='task-clock'else'application_native_ratio'
  add(kind,'openssl_cpu',method='40 paired complete-job batches',workload='openssl-sha256',fixture='64MiB hot file',copy=r['copy'],arm=r['arm'],workers=r['workers'],payload_bytes=r['size'],reference=r['native'],ratio_native=r['ratio'],paired_ratio_median=r['paired_median'],paired_ratio_p95=r['paired_p95'],clock='task-clock'if r['clock']=='task-clock'else'hpet')
 if'openssl_cpu'in tables:
  for c in ['task-clock','hpet']:add('method_scope','openssl_cpu',clock=c,protocol='application_CPU_native_ratio'if c=='task-clock'else'application_native_ratio',method='40 paired complete-job batches',scope='separate OpenSSL processes;matched native batching16/128 and default provider;two concurrent8-vCPU guests;16 callers oversubscribe8 CPUs;CPU includes descendants,excludes controller and can include host descheduling;wall includes counter setup;ratios of sums,empirical paired statistics separate;forced proposal,no agent credit')
 cpu_groups=collections.defaultdict(list);cpu_names=set();cpu_summaries=0
 for r in tables.get('cpu_scale',[]):
  if r['kind']=='batch'and r['calls']=='16384'and r['arm']!='native':cpu_groups[r['function'],r['workers']].append(r)
 for(function,population),group in sorted(cpu_groups.items()):
  if len(group)!=6 or{(r['copy'],r['arm'])for r in group}!={(str(copy),arm)for copy in [1,2]for arm in ['compiled-a','compiled-b','compiled-c']}:
   add('cpu_scale_outcome','cpu_scale',function=function,workers=population,status='incomplete instance population',loaded_instances=len(group));continue
  cpu_names.add(function);cpu_summaries+=1
  add('controlled_cpu_summary','cpu_scale',function=function,workers=population,count=16384,loaded_instances=6,completed_guest_copies=2,clock='task-clock',method='worst-six;16 requests/caller',paired_ratio_median=max(float(r['cpu_native_ratio_median'])for r in group),paired_ratio_p95=max(float(r['cpu_native_ratio_p95'])for r in group))
 if cpu_summaries:add('method_scope','cpu_scale',protocol='controlled_cpu_summary',method='worst-six;16 requests/caller',scope='Maximum of six instance statistics,not pooled;guest task-clock includes API/recipe/loop/counter reads and possible host descheduling;8 guest CPUs;16 callers oversubscribe;full CPU/wall/contrasts in source CSV')
 for r in ro:
  if r['kind']!='CPU_summary'or r['eligible']!='1':continue
  cpu_names.add('d_op_flags');cpu_summaries+=1
  add('controlled_cpu_summary','ro',method='worst6;16k-1k',function='d_op_flags',workers=r['workers'],count=16384,loaded_instances=6,completed_guest_copies=2,clock='task-clock',paired_ratio_median=r['paired_ratio_median'],paired_ratio_p95=r['paired_ratio_p95'])
 if ro:add('method_scope','ro',protocol='controlled_cpu_summary',method='worst6;16k-1k',scope='16/request;signed differences;may include host descheduling;full data in source')
 prior_controlled={r['function']for r in inherited if r['kind']=='controlled_function_outcome'};gained=controlled-prior_controlled;lost=prior_controlled-controlled
 for function in sorted(gained|lost):rows.append(dict(kind='controlled_delta',function=function,status='added price'if function in gained else'no current price',source='inherited'if compact else sources['inherited']['source'],scope='versus earlier controlled intake;not a new admission'))
 vm_copies={c:len({r['copy']for r in method_groups.get(('vm',c,'vm_stat_account'),[])})for c in ['tsc','hpet']}
 vm_tsc_copies=len({r['copy']for r in method_groups.get(('vm_tsc','tsc','vm_stat_account'),[])})
 vm_refusals=sum(r['kind']=='clock_guest_outcome'and r['clock_refused']=='True'for r in tables.get('vm',[]))
 kinds=collections.Counter(r['kind']for r in rows)
 if compact:
  groups=collections.defaultdict(list)
  for row in rows:
   if row['kind']in ['controlled_per_call','controlled_request','controlled_concurrent','controlled_method']and row.get('scope'):groups[row['kind'],row['source'],row.get('method','')].append(row)
  for(kind,label,method),group in groups.items():
   notes={row['scope']for row in group}
   if len(notes)==1:
    rows.append(dict(kind='method_scope',source=label,protocol=kind,method=method,scope=next(iter(notes))))
    for row in group:row.pop('scope',None)
 counts=dict(witnessed_names=len(names),traced_body_names=len(traced),controlled_names=len(controlled),prior_controlled_names=len(prior_controlled),controlled_gained=len(gained),controlled_lost=len(lost),controlled_overlap_traced=len(controlled&traced),controlled_complete_TSC_names=len(complete_tsc),controlled_concurrent_names=len(concurrent),traced_function_protocol_prices=kinds['traced_body_price'],historical_workload_ratios=kinds['historical_probe_free_workload'],controlled_per_call_cells=kinds['controlled_per_call'],controlled_request_cells=kinds['controlled_request'],concurrent_cells=kinds['controlled_concurrent'],controlled_scale_names=len(scale_names),controlled_scale_cells=scale_cells,application_native_ratios=kinds['application_native_ratio'],application_forced_gains=kinds['application_forced_gain'],new_KVM_boots=0,new_agent_credit_ns=0)
 if'cpu_scale'in tables:counts.update(controlled_cpu_scale_names=len(cpu_names),controlled_cpu_scale_summaries=cpu_summaries)
 if'git_cpu'in tables or'openssl_cpu'in tables or'matched_git'in tables:counts.update(application_CPU_native_ratios=kinds['application_CPU_native_ratio'])
 if'matched_git'in tables:counts.update(matched_Git_CPU_comparisons=sum(r['kind']=='application_CPU_native_ratio'and r['source']=='matched_git'for r in rows),matched_Git_wall_comparisons=sum(r['kind']=='application_native_ratio'and r['source']=='matched_git'for r in rows))
 rows.extend(dict(kind='count',metric=key,value=value)for key,value in counts.items())
 text=f'RQ2 now rejoins {len(controlled)}/279 controlled function names (+{len(gained)}/−{len(lost)} versus the earlier {len(prior_controlled)}; {len(complete_tsc)} have both TSC guest copies) alongside {len(traced)}/279 historical traced names. Their {len(controlled&traced)} overlapping names do not establish equivalent input states or combined coverage. CSV retains {kinds["traced_body_price"]} traced function/protocol prices, {kinds["historical_probe_free_workload"]} historical probe-free workload ratios, {kinds["controlled_per_call"]} controlled per-call cells, {kinds["controlled_request"]} zero/one/1,024/16,384-call request comparisons and {kinds["controlled_concurrent"]} concurrent batch cells for {len(concurrent)} names. The separate eight-vCPU scale cohort retains {scale_cells} cells for {len(scale_names)} functions, including 16 callers sharing eight CPUs. {kinds["application_native_ratio"]} Git native comparisons and {kinds["application_forced_gain"]} forced-replacement gains stay separate from agent accounting; bounded reuse gains do not repay observed audits/history. Earlier VM accounting has {vm_copies["tsc"]} valid TSC/{vm_copies["hpet"]} HPET guest copies and {vm_refusals} clock refusals; the fresh TSC follow-up has {vm_tsc_copies} valid copies. Controlled windows include recipe/readback/loop/test API costs; traced spans include observer effects and exclude entry binding. This snapshot rejoin adds no KVM runs, compiler changes or savings credit. Whole compiled-kernel overhead remains unmeasured; source studies retain generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT) if raw.is_relative_to(ROOT) else raw}/`.\n'
 if cpu_summaries:text=text.replace('This snapshot rejoin adds',f'Guest task-clock demand adds {cpu_summaries} worst-instance summaries for {len(cpu_names)} names at 16,384 calls/request; CPU and wall costs stay separate. This snapshot rejoin adds')
 if kinds['application_CPU_native_ratio']:text=text.replace('This snapshot rejoin adds',f"Git task-clock adds {kinds['application_CPU_native_ratio']} native comparisons, separate from wall prices. This snapshot rejoin adds")
 if'openssl_cpu'in tables:
  text=f'RQ2 joins {len(controlled)}/279 controlled names and {len(traced)}/279 historical traced names; their {len(controlled&traced)} overlaps do not establish equivalent inputs or combined coverage. CSV retains {kinds["controlled_per_call"]} per-call cells, {kinds["controlled_request"]} request comparisons, {kinds["controlled_concurrent"]} concurrent cells and {scale_cells} eight-vCPU scale cells; {cpu_summaries} task-clock summaries cover {len(cpu_names)} controlled names. Complete Git/OpenSSL jobs add {kinds["application_native_ratio"]} wall and {kinds["application_CPU_native_ratio"]} CPU comparisons; OpenSSL uses matched native16/128 batching and default-provider baselines. CPU demand can include host descheduling; wall includes process,provider and test-API work. Empirical paired tails and clocks remain separate;16 callers share8 guest CPUs. Forced gains stay separate from bounded agent ledgers,audit/history unpaid. This rejoin adds zero KVM runs,compiler changes or savings credit. Whole compiled-kernel overhead remains unmeasured;generic verifier extensions/cap2048 versus upstream256. [CSV](results.csv);raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n'
 if'matched_git'in tables:
  def matched_span(workers):
   values=[float(r['paired_ratio_median'])for r in rows if r['kind']=='application_CPU_native_ratio'and r['source']=='matched_git'and r['workers']==str(workers)];return f'{min(values):.3f}–{max(values):.3f}'
  text=f'RQ2 joins {len(controlled)}/279 controlled names and {len(traced)}/279 historical traced names; their {len(controlled&traced)} overlaps do not establish equivalent inputs or combined coverage. CSV retains {kinds["controlled_per_call"]} per-call cells, {kinds["controlled_request"]} request comparisons, {kinds["controlled_concurrent"]} concurrent cells, {scale_cells} scale cells and {cpu_summaries} task-clock summaries for {len(cpu_names)} controlled names. Complete jobs add {kinds["application_native_ratio"]} wall/{kinds["application_CPU_native_ratio"]} CPU comparisons. Ten new CPU and ten wall cells use the identical CRC candidate built natively: Git CPU is {matched_span(8)}x native at eight callers and {matched_span(16)}x at sixteen. Earlier Linux-source/default-zlib references stay separately labeled; OpenSSL retains matched native batching/default-provider baselines. Recipes, loops, test API and whole-job costs remain in their respective brackets; guest CPU can include host descheduling. Forced gains stay separate from bounded agent ledgers; measured audits/history remain unpaid. This snapshot rejoin adds zero execution, compiler changes or savings credit. Sixteen callers share eight guest CPUs; generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n'
 if ro:
  text=f'RQ2 joins {len(controlled)}/279 controlled names and {len(traced)}/279 historical traced names; their {len(controlled&traced)} overlaps do not establish equivalent inputs or combined coverage. CSV retains {kinds["controlled_per_call"]} per-call cells and {cpu_summaries} task-clock summaries for {len(cpu_names)} names. New d_op_flags cells cover NULL/complete empty128-byte operations tables only: paired16,384-minus4,096 call windows and separate signed CPU16,384-minus1,024 windows at eight/sixteen callers. Non-NULL callbacks remain unmeasured. All earlier price cells remain; source paths stay in the raw snapshot plan instead of repeated availability rows. Complete jobs retain {kinds["application_native_ratio"]} wall/{kinds["application_CPU_native_ratio"]} CPU comparisons. Recipes,loops,test API and accounting remain in their brackets; guest CPU may include host descheduling. Sixteen callers share eight guest CPUs. This rejoin adds no execution or agent credit; full agent net and whole compiled-kernel overhead remain unmeasured. Generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv);raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError(f'CSV exceeds1MB:{len(data)}')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
