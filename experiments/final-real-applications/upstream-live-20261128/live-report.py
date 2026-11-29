"""Read the original live windows and request timestamps; run no application."""
import argparse,bisect,csv,gzip,json,lzma,statistics,tarfile
import sys
from importlib import import_module
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
receipt_loads=import_module('experiments.usecases.component-composition.high-frequency-20261123.controller').receipt_loads
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--primary',choices=['http','postgres'],default='http');p.add_argument('--switching-only',action='store_true',help='report the existing high-frequency diagnostic without a benefit verdict');p.add_argument('--switches',type=int,default=10);p.add_argument('--m10',action='store_true',help='read the existing four-family M10 phase observations');p.add_argument('--stream-plan',type=Path,help='report ordered versions, failures and their application windows');p.add_argument('--producer-failures',type=Path,help='existing per-commit producer report, joined only for absent packages');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
if a.stream_plan:
    stream_plan=json.loads(a.stream_plan.read_text());a.switching_only=True;a.switches=len(stream_plan['records'])+1
def read_json(path,default=None):
 for ext,reader in [('',lambda p:p.read_bytes()),('.gz',lambda p:gzip.decompress(p.read_bytes())),('.gz.gz',lambda p:gzip.decompress(gzip.decompress(p.read_bytes()))),('.xz',lambda p:lzma.decompress(p.read_bytes()))]:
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
host=read_json(a.source/'host-results.json',{});controller=source.get('controller')or read_json(a.source/'guest/segment-controller.json',{})or read_json(a.source/'stream-progress.json',{})
kinds=[('http','selected'),('http','peer'),('redis','selected'),('redis-get','selected')]+([('postgres','selected')]if a.primary=='postgres'else[])
segments=[];f=a.source/'segments.csv'
recovered_host_windows=False
if a.stream_plan and (not f.exists()or not host) and events:
    # A fault after the live windows can prevent final guest export and the
    # host's final Redis readback. The workers already retained their exact
    # samples. Reuse the original window computation, leaving guest-only
    # populations and final integrity unavailable.
    network=import_module('experiments.perf.driver-upgrade.network')
    clients=[];worker_errors=[];http_failures=0
    for path in sorted(a.source.glob('worker-*.json.gz')):
        worker=read_json(path.with_suffix(''),{})
        clients.append({key:worker[key]for key in ('kind','side','segment_samples')if key in worker})
        worker_errors.extend(worker.get('errors',[]))
        http_failures+=worker.get('kind')=='http' and bool(worker.get('errors'))
    if clients:
        network.within_boot_results(a.source,clients,events,a.switches,stream_plan.get('segment_seconds',30))
        network.within_boot_guest_results(a.source,events,include_build=False)
        recovered_host_windows=True
        if not host:host=dict(errors=worker_errors,http_continuity_failures=http_failures)
    del clients
if f.exists():segments=list(csv.DictReader(f.open()))
pairs=[]
for pair in range(0 if a.switching_only else 5):
 for kind,side in kinds:
  chosen={int(r['segment']):r for r in segments if r['application']==kind and r['side']==side}
  base,up=chosen.get(2*pair,{}),chosen.get(2*pair+1,{})
  row=dict(pair=pair,application=kind,side=side,baseline_segment=2*pair,upstream_segment=2*pair+1,baseline_requests=number(base,'requests'),upstream_requests=number(up,'requests'))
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
for kind,indexes in [('update',range(1,a.switches+1)),('bootstrap_restore',[0]),('prepared_graph',[0]),('detach',[a.switches+1])]:
 for index in indexes:
  b,e=marks.get((kind+'_begin',index)),marks.get((kind+'_end',index))
  if b and e:brackets.append(dict(transition=kind,index=index,variant=e['variant'],begin_host_ns=b['host_ns'],end_host_ns=e['host_ns'],host_bracket_ms=(e['host_ns']-b['host_ns'])/1e6,begin_guest_ns=b['guest_realtime_ns'],end_guest_ns=e['guest_realtime_ns'],guest_bracket_ms=(e['guest_monotonic_ns']-b['guest_monotonic_ns'])/1e6 if e['guest_monotonic_ns']is not None and b['guest_monotonic_ns']is not None else None))
b,e=marks.get(('bootstrap_begin',0)),marks.get(('bootstrap_restore_begin',0))
if b and e:brackets.insert(0,dict(transition='cold_publication',index=0,variant='upstream',begin_host_ns=b['host_ns'],end_host_ns=e['host_ns'],host_bracket_ms=(e['host_ns']-b['host_ns'])/1e6,guest_bracket_ms=None))

def observed_gaps(samples,identity,clock='host'):
    samples=sorted(samples,key=lambda x:x[1]);completions=[x[1]for x in samples];rows=[]
    for bracket in brackets:
        b,e=(bracket.get('begin_guest_ns'),bracket.get('end_guest_ns'))if clock=='guest_realtime'else(bracket['begin_host_ns'],bracket['end_host_ns'])
        if b is None or e is None:
            rows.append(dict(client=identity,clock=clock,transition=bracket['transition'],index=bracket['index'],max_inter_response_gap_ms=None,max_inflight_request_ms=None,unavailable='no guest clock bracket for cold publication'));continue
        lo=max(0,bisect.bisect_left(completions,b)-1);hi=min(len(samples),bisect.bisect_right(completions,e)+1)
        gaps=[samples[i][1]-samples[i-1][1]for i in range(max(1,lo),hi)if samples[i-1][1]<=e and samples[i][1]>=b]
        latency=[end-start for start,end in samples[lo:hi]if start<=e and end>=b]
        before=bisect.bisect_right(completions,b)-1;after=bisect.bisect_left(completions,e)
        rows.append(dict(client=identity,clock=clock,transition=bracket['transition'],index=bracket['index'],begin_ns=b,end_ns=e,max_inter_response_gap_ms=max(gaps)/1e6 if gaps else None,max_inflight_request_ms=max(latency)/1e6 if latency else None,completion_before_ns=completions[before]if before>=0 else None,completion_after_ns=completions[after]if after<len(completions)else None,requests_observed=len(samples)))
    return rows
def client_gaps(path):
    return observed_gaps(json.loads(gzip.decompress(path.read_bytes())),path.name[len('latencies-'):-len('.json.gz')])

paths=sorted(a.source.glob('latencies-*.json.gz'))
with ThreadPoolExecutor(max_workers=4)as pool:gaps=[row for group in pool.map(client_gaps,paths)for row in group]
pg_rows=0;pg_errors=[]
if a.primary=='postgres':
    grouped={}
    for path in a.source.glob('guest/segment-pgbench.*.gz'):
        parts=path.name[len('segment-pgbench.'):-len('.gz')].split('.')
        if not all(x.isdecimal()for x in parts):continue
        with gzip.open(path,'rt')as stream:
            for lineno,line in enumerate(stream,1):
                fields=line.split()
                try:
                    client=int(fields[0]);end=int(fields[4])*10**9+int(fields[5])*1000;elapsed=round(float(fields[2])*1000)
                except(ValueError,IndexError):pg_errors.append(dict(file=path.name,line=lineno,text=line.rstrip()));continue
                grouped.setdefault(client,[]).append((end-elapsed,end));pg_rows+=1
    with ThreadPoolExecutor(max_workers=4)as pool:
        for rows in pool.map(lambda item:observed_gaps(item[1],'postgres-selected-'+str(item[0]),'guest_realtime'),grouped.items()):gaps.extend(rows)
csvout('transition-brackets.csv',brackets);csvout('client-switch-gaps.csv',gaps)
transitions=[]
for b in brackets:
    selected=[r for r in gaps if r['transition']==b['transition']and r['index']==b['index']]
    row=dict(b)
    for key in ('max_inter_response_gap_ms','max_inflight_request_ms'):
        values=[r[key]for r in selected if r[key]is not None];row[key]=max(values)if values else None
    row['clients_with_observations']=sum(r['max_inter_response_gap_ms']is not None for r in selected);transitions.append(row)
csvout('switch-gaps.csv',transitions)
primary=[r for r in pairs if r['application']==a.primary and r['side']=='selected'];metric='p99_ms'if a.primary=='http'else'throughput';differences=[r[metric+'_difference_upstream_minus_baseline']for r in primary if r[metric+'_difference_upstream_minus_baseline']is not None]
complete=len(differences)==5 and bool(source)and len(segments)==11*len(kinds)and all((r['baseline_requests']or 0)>0 and(r['upstream_requests']or 0)>0 for r in primary)
outcomes=source.get('passed')is True and controller.get('detach_returncode')==0 and len(controller.get('transitions',[]))==a.switches and all(r['returncode']==0 for r in controller.get('transitions',[]))
median=statistics.median(differences)if differences else None
decision='KEEP'if complete and outcomes and (median<0 if a.primary=='http'else median>0) else'WITHDRAW'if complete else'INCOMPLETE'
receipts=[]
for entry in source.get('transactions',[]):
 r=entry['receipt'];receipts.append(dict(file=entry['file'],**{k:r.get(k)for k in ('returncode','loaded_programs','linked_entries','restored_entries','linked_operations','restored_operations','publication_error','restoration_error')}))
outcomes=outcomes and source.get('upgrade_executed')is True and bool(receipts) and all(r.get('returncode')==0 and r.get('publication_error')==0 and r.get('restoration_error')==0 for r in receipts)
complete=complete and bool(receipts) and all(all(r.get(k)is not None for k in ('returncode','publication_error','restoration_error'))for r in receipts)
decision='KEEP'if complete and outcomes and (median<0 if a.primary=='http'else median>0) else'WITHDRAW'if complete else'INCOMPLETE'
summary=dict(decision=decision,complete=complete,primary='selected-interface HTTP p99'if a.primary=='http'else'PostgreSQL TPS',paired_differences_ms=differences if a.primary=='http'else None,median_difference_ms=median if a.primary=='http'else None,paired_throughput_differences=differences if a.primary=='postgres'else None,median_throughput_difference=median if a.primary=='postgres'else None,original_outcomes_passed=outcomes,segments=len(segments)//len(kinds),pairs=5,client_timestamp_files=len(paths),transaction_receipts=receipts,controller={k:controller.get(k)for k in ('functions','operations','transitions','selections','component_loads','policy_loads','segments','detach_returncode','detach_errno','resident_during_baseline','retained_version','selection_scope')},pg_transaction_rows=pg_rows,pg_log_parse_errors=pg_errors,keys_checked=host.get('keys_checked'),mismatched_keys=host.get('mismatched_keys'),client_errors=host.get('errors'),http_continuity_failures=host.get('http_continuity_failures'),switches=transitions,scope='five disjoint B-U pairs in one boot; same time-ordered sequence, not independent boot replicates; network gaps use received UART brackets including observation/scheduling latency; PG gaps use logged guest realtime; response gaps are not isolated kernel pauses')
if a.switching_only:
    summary.update(decision='OBSERVATIONS_ONLY',primary=None,pairs=0,
        paired_differences_ms=None,median_difference_ms=None,
        complete=bool(source) and len(segments)==(a.switches+1)*len(kinds)
            and len(controller.get('transitions',[]))==a.switches,
        scope='one boot, repeated upstream/image selection under unchanged continuous clients; received UART brackets include scheduling/observation delay; no new benefit verdict')
    memory=[]
    memory_path=a.source/'guest/update-memory.jsonl.gz'
    if memory_path.exists():
        for line in gzip.decompress(memory_path.read_bytes()).decode().splitlines():
            row=json.loads(line)
            if row.get('index',-1)%10==0:
                values=row.get('meminfo_kib',{})
                memory.append({k:v for k,v in row.items() if k!='meminfo_kib'}|values)
    csvout('memory-every-ten-switches.csv',memory)
    summary['memory_every_ten_switches']=memory
    summary['m10_guarantees']={name:dict(status='UNOBSERVED',qualifying_population=None,reason=reason) for name,reason in [
        ('no_operation_version_mix','The unchanged virtio package has no M10V1 operation entry/inner/exit markers.'),
        ('zero_other_scope_execution','The existing virtio selection is global, including both NICs; the peer is not an untreated scope.'),
        ('deferred_work_completed','No M10 operation-to-deferred-work identity trace is present in this unchanged harness.'),
        ('zero_dispatch_into_withdrawn_code','Prepared program graphs remain referenced across image-selected windows; withdrawal is not physical reclamation and no callback invalidation join is captured.') ]}
    errors=host.get('errors')
    summary['switch_error_evidence']='whole-run client error arrays are empty' if errors==[] else 'retain whole-run errors; no per-switch timestamp attribution is available'
    for row in transitions:
        row['client_errors_during_bracket']=0 if errors==[] else None
        row['client_error_attribution']='whole-run empty error list' if errors==[] else 'unavailable from untimestamped error list'
    csvout('switch-gaps.csv',transitions)
if a.m10:
    m10=source.get('m10')or read_json(a.source/'observations.json',{})
    phases=m10.get('phases',[])
    fields=['phase','component','loader_rc','publication_error','restoration_error','linked_entries','restored_entries','same_processes','methods_observed','methods_executed','other_task_executions','in_flight_at_publication','in_flight_operation','bodies_recorded','in_flight_body_matches_phase','deferred_completed','deferred_crossed_switch','receipt_tier','execution_tier','proof_skipped']
    csvout('m10-phases.csv',[{k:r.get(k)for k in fields}for r in phases])
    memory=[]
    for path in sorted((a.source/'guest').glob('m10-meminfo-*.gz')):
        index=int(path.name[len('m10-meminfo-'):-len('.gz')]);row=dict(index=index)
        for line in gzip.decompress(path.read_bytes()).decode().splitlines():
            parts=line.split()
            if len(parts)>=2 and parts[1].isdigit():row[parts[0].rstrip(':')]=int(parts[1])
        memory.append(row)
    memory.sort(key=lambda r:r['index']);csvout('memory-every-ten-switches.csv',memory)
    publications=[]
    for phase in phases:
        receipt=read_json(a.source/('guest/'+phase['phase']+'.transaction.json'),{})
        publications.append(dict(phase=phase['phase'],**{k:receipt.get(k) for k in
            ('returncode','loaded_programs','linked_entries','restored_entries','publication_error','restoration_error')}))
    summary['transaction_receipts']=publications
    summary['original_outcomes_passed']=(source.get('passed')is True
        and source.get('m10_controller_returncode')==0
        and len(publications)==a.switches
        and all(r.get('returncode')==0 and r.get('publication_error')==0
            and r.get('restoration_error')==0 for r in publications))
    qualified=[r for r in phases if r.get('in_flight_at_publication')is True and r.get('in_flight_body_matches_phase')is not None]
    witnessed=[r for r in phases if r.get('methods_executed',0)>0]
    hardware=[r for r in read_json(a.source/'witness.json',[])if r.get('hardware_hit') and not r.get('retirement_watch')]
    scope_known=[r for r in hardware if r.get('task_matches_application')is not None]
    summary.update(decision='OBSERVATIONS_ONLY',complete=len(phases)==a.switches,
        primary=None,pairs=0,segments=None,m10_controller_returncode=source.get('m10_controller_returncode'),
        memory_every_ten_switches=memory,scope='original four-family M10 probes under continuous nginx/Redis; each phase publishes then restores; hardware witnesses sample body identity, not exhaustive instruction traces',
        m10_guarantees=dict(
            operation_version_consistency=dict(qualified_phases=len(qualified),body_mismatches=sum(r['in_flight_body_matches_phase']is False for r in qualified),multiple_observed_bodies=sum((r.get('bodies_recorded')or 0)>1 for r in qualified),limit='existing in-flight operation interval plus sampled body identity; not exhaustive nested entry/return tracing'),
            other_scope_execution=dict(witnessed_phases=len(witnessed),hardware_hits=len(hardware),hits_with_scope_identity=len(scope_known),scope_unknown_hits=len(hardware)-len(scope_known),other_task_hits=sum(r.get('task_matches_application')is False for r in scope_known),limit='hardware-hit population only; task identity and phase match retain their original scope'),
            deferred_completion=dict(phases=len(phases),completed=sum(r.get('deferred_completed')is True for r in phases),crossed_switch=sum(r.get('deferred_crossed_switch')is True for r in phases),limit='original AIO/timer completion fields; callback version inheritance is separate'),
            withdrawn_code_dispatch=dict(status='UNOBSERVED',limit='post-detach watched-root population is reported separately; physical invalidation must be joined to that observation')))
    watched=[r for r in read_json(a.source/'witness.json',[])if r.get('retirement_watch')]
    coverage=[r for r in watched if r.get('arm_reply')=='OK' and not r.get('observer_error') and r.get('guest_completed')]
    summary['m10_guarantees']['withdrawn_code_dispatch'].update(
        watched_roots=len(watched),completed_watches=len(coverage),
        root_dispatch_hits=sum(r.get('hardware_hit')is True for r in coverage),
        limit='post-detach hardware watch at each recorded program entry through the original3s ID query and subsequent3s vmalloc query; private interior entry points and physical reclamation remain separately bounded')
    csvout('m10-withdrawn-root-watches.csv',[{k:r.get(k)for k in ['composition_phase','program_id','arm_reply','hardware_hit','begin_host_ns','stop_host_ns','after_watch_code_reply','task_comm','observed_cgroup_id','expected_cgroup_id','task_matches_application','observer_error']}for r in watched])
    (a.out/'m10-observations.json.gz').write_bytes(gzip.compress(json.dumps(m10).encode(),compresslevel=1))
if a.stream_plan:
    steps=controller.get('steps',[]);step_rows=[];entry_rows=[];candidate_rows=[];load_rows=[]
    transitions_by_index={r['index']:r for r in controller.get('transitions',[])}
    producer_failures={r['commit']:r for r in csv.DictReader(a.producer_failures.open())}if a.producer_failures else{}
    for index,planned in enumerate(stream_plan['records'],1):
        observed=next((r for r in steps if r['index']==index),{})
        functions=observed.get('functions',[])
        errors=[] if planned.get('package')else[planned.get('cause','no produced package')]
        if not observed:errors.append('step receipt unavailable; final guest export did not complete')
        errors.extend(observed.get('errors',[]))
        errors.extend(str(row['program'])+': '+(row.get('cause')or'load_error='+str(row.get('load_error')))
                      for row in observed.get('load_failures',[]))
        if not planned.get('package')and planned['commit']in producer_failures:
            prior=producer_failures[planned['commit']]
            errors.append('retained current-source producer: '+prior.get('cause',''))
        receipt=read_json(a.source/('guest/stream-'+str(index-1)+'/publication.json'),{})
        detailed_receipt=bool(receipt)
        if not receipt:receipt=observed.get('receipt',{})
        unique_loads={(load.get('object'),load['program']):load for load in receipt_loads(receipt)}
        for (obj,program),load in unique_loads.items():
            load_rows.append(dict(index=index,commit=planned['commit'],object=obj,program=program,
                program_id=load.get('program_id'),load_error=load.get('load_error'),execution_tier=load.get('execution_tier')))
            if load.get('load_error')not in (None,0):
                errors.append(str(obj)+'/'+program+': final load_error='+str(load['load_error']))
                diagnostic=load.get('load_rejection')or load.get('native_rejection')or load.get('rejection')
                if diagnostic:errors.append(program+': '+diagnostic.split('\n',1)[0])
        loads={load['program']:load for load in receipt_loads(receipt)}
        log_path=a.source/('guest/stream-'+str(index-1)+'/loader.log.gz')
        if not log_path.exists()and Path(str(log_path)+'.gz').exists():log_path=Path(str(log_path)+'.gz')
        diagnostics=[]
        if log_path.exists():
            data=gzip.decompress(log_path.read_bytes())
            if log_path.name.endswith('.gz.gz'):data=gzip.decompress(data)
            diagnostics=list(dict.fromkeys(line for line in data.decode(errors='replace').splitlines()
                if 'failed to find BTF for extern' in line or 'failed to find the address for kernel symbol' in line
                or 'variable args is unsupported' in line or 'pipeline bug: load ' in line))
        for member in functions:
            load=loads.get(member['program'],member if not detailed_receipt else{})
            binding=load.get('target_binding')or{}
            entry_rows.append(dict(index=index,commit=planned['commit'],**member,
                receipt_copies_same_name=sum(program==member['program']for _,program in unique_loads),
                final_load_error=load.get('load_error'),final_program_id=load.get('program_id'),
                target_binding_error=binding.get('error'),
                refusal=load.get('load_rejection')or load.get('native_rejection')or load.get('rejection')))
            if not member['table_only']and not member['program_id']:
                errors.append(member['target']+': final load_error='+str(load.get('load_error')))
        errors.extend(diagnostics)
        if observed.get('selection_returncode'):errors.append('policy selection errno '+str(observed.get('selection_errno')))
        text=[r for r in functions if not r['table_only']]
        bound=observed.get('bound_entries',0)
        if functions and not text and not observed.get('applied'):
            errors.append('only table-only programs loaded; no text entry bound: '+
                          ', '.join(r['target']for r in functions))
        requested=planned.get('entries',0)
        if isinstance(requested,list):requested=len(requested)
        transition=transitions_by_index.get(index,{})
        duration=(transition['end_ns']-transition['begin_ns'])/1e6 if transition else None
        cg=[r['max_inter_response_gap_ms']for r in gaps if r['transition']=='update'and r['index']==index and r['max_inter_response_gap_ms']is not None]
        def percentile(values,q):
            values=sorted(values);return values[max(0,__import__('math').ceil(q*len(values))-1)]if values else None
        prefix=planned.get('prefix_complete')
        full=(bool(observed.get('applied'))and bound==len(text)and len(functions)==requested)if observed else None
        row=dict(index=index,stage=planned.get('stage'),commit=planned['commit'],
            aliases=';'.join(x['commit']for x in planned.get('aliases',[])),
            package_present=bool(planned.get('package')),observed=bool(observed),
            any_entry_applied=observed.get('applied'),all_produced_text_entries_applied=full,
            all_produced_entries_loaded=(full and not errors)if observed else None,
            source_prefix_complete=prefix,requested_entries=requested,produced_text_entries=len(text)if observed else None,
            table_only_entries=sum(r['table_only']for r in functions)if observed else None,bound_entries=bound if observed else None,
            cumulative_bound_functions=observed.get('cumulative_bound_functions'),
            loaded_operations_tables=len(observed['operations'])if 'operations'in observed else None,
            operations_applied=observed.get('operations_applied'),
            cumulative_operations=observed.get('cumulative_operations'),
            actual_load_records=len(unique_loads)if detailed_receipt else None,actual_failed_load_records=sum(load.get('load_error')not in(None,0)for load in unique_loads.values())if detailed_receipt else None,
            producer_failed_components=planned.get('repair_producer',{}).get('producer_failures'),
            producer_backend_exceptions=planned.get('repair_producer',{}).get('native_backend_exceptions'),
            named_causes='; '.join(errors),selection_returncode=observed.get('selection_returncode'),
            selection_errno=observed.get('selection_errno'),policy_syscall_ms=duration,
            preparation_ms=observed['staging_ns']/1e6 if 'staging_ns'in observed else None,
            retained_holder_rss_bytes=observed.get('retained_version',{}).get('holder_rss_bytes'),
            client_gap_population=len(cg),client_gap_median_ms=statistics.median(cg)if cg else None,
            client_gap_p95_ms=percentile(cg,.95),client_gap_p99_ms=percentile(cg,.99),
            client_gap_max_ms=max(cg)if cg else None,loader_returncode=observed.get('loader_returncode'))
        step_rows.append(row)
        candidate_rows.append(dict(index=index,commit=planned['commit'],observable_version=planned.get('stage',planned['commit']),
            independent_version=True,any_entry_applied=observed.get('applied'),source_prefix_complete=prefix))
        for alias in planned.get('aliases',[]):
            candidate_rows.append(dict(index=index,commit=alias['commit'],observable_version=planned.get('stage',planned['commit']),
                independent_version=False,any_entry_applied=None,source_prefix_complete=False))
    csvout('stream-steps.csv',step_rows);csvout('stream-entries.csv',entry_rows);csvout('stream-candidates.csv',candidate_rows);csvout('stream-loads.csv',load_rows)
    csvout('stream-windows.csv',[dict(row,version_commit=stream_plan['records'][int(row['segment'])-1]['commit']
        if 1<=int(row['segment'])<=len(stream_plan['records'])else'image')for row in segments])
    summary.update(decision='STREAM_OBSERVATIONS',pairs=0,primary=None,
        distinct_version_records=len(step_rows),candidate_records=len(candidate_rows),
        observed_step_records=len(steps),
        any_entry_applied=sum(r['any_entry_applied']is True for r in step_rows)if steps else None,
        all_produced_text_entries_applied=sum(r['all_produced_text_entries_applied']is True for r in step_rows)if steps else None,
        per_step=step_rows,rollback_returncode=controller.get('rollback_returncode'),
        complete=bool(source)and len(steps)==len(step_rows)and len(segments)==(len(step_rows)+2)*len(kinds),
        original_outcomes_passed=source.get('passed')is True,
        controller=controller,scope='One ordered cumulative entry stream and one final image rollback; aliases are not independent updates. '
            'Per-step syscall has one observation; client-gap quantiles describe clients, not repeated publications. '
            'Incomplete source prefixes, table-only bodies and unexecuted entries do not establish complete patch application. '
            'Host UART and guest PG clock limitations remain; no benefit verdict or physical reclamation claim.')
    summary.pop('m10_guarantees',None)
    summary['recovered_host_windows']=recovered_host_windows
    guest_status={name:read_json(a.source/('guest/'+name))for name in
        ('launch.rc','segment-loader.rc','segment-pgbench.rc','segment-pg-check.rc')}
    summary['guest_application_returncodes']=guest_status
    summary['controller_returncode']=source.get('controller_returncode')
    if not source:
        serial=Path(str(a.source/'guest-serial.log')+'.gz')
        diagnostics=[]
        if serial.exists():
            for line in gzip.decompress(serial.read_bytes()).decode(errors='replace').splitlines():
                if 'Oops:'in line:diagnostics.append('Oops:'+line.split('Oops:',1)[1])
                elif line.startswith('RIP:'):
                    fields=line.split()
                    if len(fields)>1 and '+'in fields[1]:diagnostics.append('fault location '+fields[1].split(':',1)[-1])
        summary['incomplete_run']=dict(host_error=read_json(a.source/'host-error.json'),
            guest_export_present=(a.source/'guest-output.tar.gz').exists(),
            controller_receipt_present=bool(controller),
            serial_fault_diagnostics=list(dict.fromkeys(diagnostics)),
            guest_application_returncodes=guest_status,
            integrity=('PostgreSQL check returned '+str(guest_status['segment-pg-check.rc'])+
                       '; final Redis comparison unavailable; host windows do not establish integrity'
                       if guest_status['segment-pg-check.rc']is not None else
                       'final PostgreSQL/Redis checks unavailable; host windows do not establish integrity'),
            application='host request windows recovered from retained worker samples'if recovered_host_windows else'no recovered host windows')
        if not list((a.source/'guest').glob('segment-pgbench.*.gz')):summary['pg_transaction_rows']=None
supporting=read_json(a.source/'guest/map-create-publication.json')
summary['supporting_dependency_receipt']={k:supporting.get(k)for k in ('returncode','loaded_programs','linked_entries','restored_entries','publication_error','restoration_error')}if supporting else None
# Raw snapshots and split archives stay with the raw tree. The repository
# report contains the computed statistics and a small file/count index only.
archive_root=a.source.parent/(a.source.name+'-report-raw')
archive_root.mkdir(parents=True,exist_ok=True)
if a.stream_plan:
 summary['controller']={k:controller.get(k)for k in ('functions','operations','component_loads','policy_loads','segments','rollback_returncode','detach_returncode','detach_errno')}
summary['raw_directory']=str(archive_root)
(a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(archive_root/'source-result.json.gz').write_bytes(gzip.compress(json.dumps(source).encode(),compresslevel=1))
# Small groups retain the entire original run without a single oversized file.
allfiles=[p for p in a.source.rglob('*')if p.is_file()or p.is_symlink()]
groups={}
for path in allfiles:
 rel=path.relative_to(a.source);name=rel.parts[0]
 group='clients-'+name.rsplit('-',1)[-1].split('.')[0]if name.startswith(('latencies-','worker-'))else'metadata'
 groups.setdefault(group,[]).append(path)
def archive(item):
 group,files=item;target=archive_root/(group+'.raw.tar.gz')
 with tarfile.open(target,'w:gz',compresslevel=1)as out:
  for path in sorted(files):out.add(path,arcname=str(path.relative_to(a.source)),recursive=False)
 return dict(path=str(target),bytes=target.stat().st_size,files=len(files))
with ThreadPoolExecutor(max_workers=4)as pool:manifest=list(pool.map(archive,groups.items()))
(a.out/'raw-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:summary[k]for k in ('decision','complete','paired_differences_ms','median_difference_ms','paired_throughput_differences','median_throughput_difference','original_outcomes_passed','segments','client_timestamp_files')}))
