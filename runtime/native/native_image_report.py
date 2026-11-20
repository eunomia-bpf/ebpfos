"""Read native image switching evidence, frozen plans and remaining classes."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import statistics
from runtime.link.link_units import read, units, transactions
ROOT = Path(__file__).resolve().parents[2]
from runtime.measure.native_trace import body_counts


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--csv',type=Path,required=True)
    args=parser.parse_args(arguments)
    config=json.loads(args.config.read_text());raw=args.raw.resolve()
    inputs=ROOT/config['inputs_raw'] if config.get('inputs_raw') else raw
    versions=raw/config['versions'];run=raw/config['run']/'native-link'
    def unpack(path):return gzip.decompress(path.read_bytes()).decode()
    def table(name):return list(csv.DictReader(io.StringIO(unpack(run/(name+'.gz')))))
    controller_rc=unpack(run/'controller.rc.gz').strip()
    lifecycle = None
    if config.get('require_system_running'):
        lifecycle_rows=table('lifecycle.csv')
        lifecycle=next(iter(lifecycle_rows),None)
    manifest=[line.split() for line in (versions/'functions-ready.tsv').read_text().splitlines()]
    linked={row[0]for row in manifest}
    providers={name for line in (versions/'functions.tsv').read_text().splitlines()
               for name in line.split()[1:]}
    rounds=config.get('rounds',1)
    operations=table('transactions.csv');switches=[r for r in operations if r['step'].startswith('switch-')]
    stale=[r for r in operations if r['step']=='stale-from']
    view_refusals = []
    if config.get('require_view_refusals'):
        view_refusals = table('view-refusals.csv')
        requested = [line.split() for line in
                     (raw/config['view_refusals']).read_text().splitlines()]
    entries=table('entry-bytes.csv');original={r['function']:r for r in entries if r['round']=='-1'}
    oracle=raw/config['oracle'];oracle_rc=unpack(oracle/'controller.rc.gz').strip()
    expected=gzip.decompress((oracle/'workload.stdout.gz').read_bytes())
    outputs=sorted(run.glob('workload*.stdout.gz'))
    matches=sum(gzip.decompress(path.read_bytes())==expected for path in outputs)
    receipts=[json.loads(line)for line in unpack(run/'workloads.jsonl.gz').splitlines()]
    background = config.get('background_workload', False)
    pressure_rounds = 0
    if background:
        pressure=list(csv.reader(unpack(run/'background.stdout.gz').splitlines()))
        pressure_rounds=sum(int(row[1]) for row in pressure)
    after=units(read(raw/config['after_inventory']))
    if config.get('before_plans_csv'):
        saved={}
        for filename in config['before_plans_csv']:
            for row in csv.DictReader((ROOT/filename).open()):
                name=row['function']
                saved[name]=dict(functions=[name],status=row['status'],
                    symbols=json.loads(row['symbols']),refusals=json.loads(row['refusals']))
        def previous_plans(names):return [saved[name]for name in names]
    else:
        before=units(read(ROOT/config['before_inventory']))
        def previous_plans(names):return transactions(before,[[name]for name in names])
    if config.get('cohort_names_csv'):
        reader=csv.DictReader((ROOT/config['cohort_names_csv']).open())
        cohorts={label:[]for label in reader.fieldnames if label!='function'}
        for row in reader:
            for label in cohorts:
                if row[label]=='1':cohorts[label].append(row['function'])
    else:
        cohorts={label:(ROOT/filename).read_text().split()
                 for label,filename in config['cohorts'].items()}
    version_rows=json.loads((versions/'versions.json').read_text())['functions']
    source_status={r['function']:r['status']for r in version_rows}
    resident_origins={r[key]:r['function']for r in version_rows
                      for key in ['first','second']if key in r}
    reservation=json.loads(gzip.decompress((inputs/'image-build/native-entry-reservations.json.gz').read_bytes()))['reservations']
    reserved={r['function']:r['status']for r in reservation['functions']}
    intake={r['function']:r for r in json.loads(gzip.decompress((inputs/'sources.json.gz').read_bytes()))}
    closed={r['function']for r in json.loads((inputs/'callable-roots.json').read_text())['functions']if r['status']!='candidate'}
    def refusal(name):
        if name in switched:return None
        if name in linked:return 'listed_entry_not_observed_matched'
        if name in providers:return 'resident_version_entry_not_switched'
        if name in resident_origins:
            return refusal(resident_origins[name]) or 'resident_version_entry_not_switched'
        if intake.get(name,{}).get('source_error'):return intake[name]['source_error']
        if name in closed:return 'source_requires_closed_call_invariants'
        status=source_status.get(name,'source_unavailable')
        if status=='source_entry_not_reserved':return reserved.get(name,status)
        if status=='compiled_ir':return 'source_btf_absent'
        return status
    rows=[]
    def add(section,cohort,metric,value,unit,detail):rows.append([section,cohort,metric,value,unit,detail])
    add('execution','image','canonical_functions',20965,'functions','fixed denominator; generated versions are excluded')
    if lifecycle:
        add('lifecycle','image','system_running',int(lifecycle['actual']),'kernel enum value',
            'recorded lifecycle: '+json.dumps(lifecycle,sort_keys=True))
    switched={row['function'] for row in entries if row['generation']!='0' and row['matched']=='1'}
    add('execution','image','native_entries_switched',len(switched),'entry bodies','saved matched entry observations; source manifests alone establish no execution')
    add('execution','image','controller_rc',controller_rc,'return code','recorded controller result')
    add('execution','image','oracle_rc',oracle_rc,'return code','recorded separate Native result')
    add('execution','image','source_native_generations',len({r['generation'] for r in entries if r['generation']!='0' and r['matched']=='1'}),'generations','generation labels present in matched entry observations')
    add('execution','image','switches_and_restores',sum(r['result']=='0' and r['state']==r['to'] for r in switches),'operations','successful switch/restoration rows; other recorded outcomes retained')
    add('execution','image','entry_states_checked',len(entries),'entry states','saved entry rows; matched flags remain their recorded values')
    add('execution','image','workload_matches',matches,'windows',
        'matched output bytes against the recorded separate Native output; mismatches retained')
    add('execution','image','workload_observations',len(outputs),'windows','all saved workload outputs')
    add('execution','image','workload_mismatches',len(outputs)-matches,'windows','saved outputs differing from the separate Native output')
    add('execution','image','stale_requests_refused',sum(int(r['result'])<0 for r in stale),'requests','negative results among recorded stale-request rows')
    if config.get('require_direct_target_refusal'):
        add('execution','image','indirect_body_binding_refused',sum(r['step']=='direct-body-view-refused' and int(r['result'])<0 for r in operations),'requests',
            'negative results recorded for direct-body-view requests')
    if view_refusals:
        add('execution','image','indirect_no_landing_pad_provider_refused',sum(int(r['result'])<0 for r in view_refusals),'requests',
            'negative results in saved view requests; ABI fields retain their observed values')
    elapsed=[int(r['end_ns'])-int(r['begin_ns'])for r in switches]
    for label,value in [('minimum',min(elapsed) if elapsed else None),('median',statistics.median(elapsed) if elapsed else None),('maximum',max(elapsed) if elapsed else None)]:
        add('timing','image','switch_'+label,value,'ns',
            'four kernel control intervals including text synchronization; no per-call timing claim' if rounds==1 else
            'all kernel control intervals including text synchronization; no per-call timing claim')
    for r in switches:add('timing','image','switch_'+r['from']+'_to_'+r['to'],int(r['end_ns'])-int(r['begin_ns']),'ns','kernel control interval')
    previous=(ROOT/config['previous_raw'] if config.get('previous_raw') else raw)/config['previous_run']/'native-link'
    old_row=next(csv.DictReader(io.StringIO(unpack(previous/'transactions.csv.gz'))),None)
    old_count=int(old_row['count']) if old_row else None
    comparison=config.get('comparison',{})
    add('execution','image',comparison.get('before_metric','entries_before_prototype_copy'),old_count,'entry bodies',comparison.get('before_detail','saved preceding transaction count'))
    add('execution','image',comparison.get('gain_metric','entries_gained_by_prototype_copy'),len(switched)-old_count if old_count is not None else None,'entry bodies',comparison.get('gain_detail','current matched entries minus the preceding recorded transaction count'))
    final_resolution=versions/'final-link-resolution.json'
    if final_resolution.is_file():
        resolved=json.loads(final_resolution.read_text())
        add('compiler','image','resolved_weak_bodies',sum(bool(row.get('prevailing')) for row in resolved['functions']),'IR bodies','recorded prevailing rows; saved valid='+str(resolved.get('valid')))
        add('execution','image','resolved_weak_entries',sum(row['function']in linked for row in resolved['functions']),'entry bodies','listed resolution functions present in saved entry manifests; no execution inferred from this join')
    add('scope','image','protected_admissions',0,'functions','all replacement bodies are native staged exceptions')
    if config.get('source_type_machine_comparison'):
        machine=json.loads((raw/config['source_type_machine_comparison']).read_text())
        add('compiler','image','source_type_unchanged_code_bytes',machine['unchanged_code_bytes'],
            'bytes','saved unchanged_code_bytes; valid='+str(machine.get('valid')))
        add('compiler','image','source_type_added_data_bytes',machine['additional_allocated_bytes'],
            'bytes','saved additional_allocated_bytes; valid='+str(machine.get('valid')))
        declarations=json.loads((raw/config['source_type_declarations']).read_text())
        add('compiler','image','retained_C_function_declarations',declarations['retained'],
            'declarations','saved declaration count; defined_functions='+str(declarations.get('defined_functions')))
        contracts=json.loads((raw/config['source_type_contracts']).read_text())
        add('compiler','image','source_typed_native_generation_records',contracts['added_functions'],
            'BTF FUNC records','saved added_functions observation; equivalence unassessed')
    if config.get('body_machine_object_comparison'):
        machine=json.loads((raw/config['body_machine_object_comparison']).read_text())
        add('compiler','image','unchanged_native_allocated_bytes',machine['unchanged_allocated_bytes'],
            'bytes','saved unchanged_allocated_bytes; valid='+str(machine.get('valid')))
    elif config.get('machine_object_comparison'):
        machine=json.loads((raw/config['machine_object_comparison']).read_text())
        add('compiler','image','unchanged_native_machine_object_bytes',machine['bytes'],'bytes','saved machine-object bytes; same_machine_object='+str(machine.get('same_machine_object')))
    else:
        text_comparison=json.loads((raw/'text-comparison.json').read_text())
        add('compiler','image','unchanged_native_text_bytes',text_comparison['text_bytes'],'bytes','saved native text bytes; same_native_text='+str(text_comparison.get('same_native_text')))
    for suite,count in config.get('host_controls',{'native':109,'image':5}).items():
        control=unpack(raw/'controls'/(suite+'.log.gz'))
        noun='test' if count==1 else 'tests'
        import re
        observed=re.search(r'Ran (\d+) tests?',control)
        add('host_controls',suite,'recorded_suite_count',int(observed[1]) if observed else None,'tests','saved suite terminal OK='+str(control.rstrip().endswith('OK'))+'; configured count='+str(count))
    classes=Counter();class_symbols=Counter();canonical_plans=None
    full_before=(units(read(ROOT/config['full_input_before_inventory']))
                 if config.get('full_input_before_inventory') else None)
    native_before = None
    if config.get('native_coverage_before_manifest'):
        native_before = {line.split()[0] for line in
                         (ROOT/config['native_coverage_before_manifest']).read_text().splitlines()}
    for label,names in cohorts.items():
        old=previous_plans(names);new=transactions(after,[[name]for name in names])
        if full_before is not None:
            full_old=transactions(full_before,[[name]for name in names])
            if native_before is not None:
                old_complete = {name for name,plan in zip(names,full_old)
                                if plan['status']=='prepared' and set(plan['symbols'])<=native_before}
                new_complete = {name for name,plan in zip(names,new)
                                if plan['status']=='prepared' and set(plan['symbols'])<=switched}
                losses = old_complete-new_complete
                for metric,value in [('before_complete',len(old_complete)),('after_complete',len(new_complete)),
                                     ('gained',len(new_complete-old_complete)),('lost',len(losses))]:
                    add('matched_native_coverage',label,metric,value,'source selections',
                        'complete units compared with the preceding accepted KVM entry manifest')
                for name in sorted(losses):
                    add('matched_native_coverage_loss',label,name,1,'source selection',
                        config.get('native_coverage_loss_reason','unrecorded reason'))
            full_lost=[name for name,a,b in zip(names,full_old,new)
                       if a['status']=='prepared'and b['status']!='prepared']
            for metric,value in [
                ('before_prepared',sum(r['status']=='prepared'for r in full_old)),
                ('after_prepared',sum(r['status']=='prepared'for r in new)),
                ('lost',len(full_lost)),
                ('gained',sum(a['status']!='prepared'and b['status']=='prepared'
                              for a,b in zip(full_old,new)))]:
                add('full_input_plans',label,metric,value,'source selections',
                    config.get('full_input_comparison_detail',
                        'same full source IR and retained inlining records; original and resident providers included'))
            for name in full_lost:
                add('full_input_plan_loss',label,name,1,'source selection',
                    config.get('full_input_plan_loss_reason','unrecorded reason'))
        lost=[name for name,a,b in zip(names,old,new)if a['status']=='prepared'and b['status']!='prepared']
        for metric,value in [('names',len(names)),('before_prepared',sum(r['status']=='prepared'for r in old)),('after_prepared',sum(r['status']=='prepared'for r in new)),('lost',len(lost)),('gained',sum(a['status']!='prepared'and b['status']=='prepared'for a,b in zip(old,new)))]:
            add('frozen_plans',label,metric,value,'source selections','source-unit plans; not verifier admission counts')
        if lost:
            reason=config.get('plan_loss_reason')
            for name,plan in zip(names,new):
                if name in lost:
                    add('source_plan_loss',label,name,1,'source selection',
                        (reason or 'unrecorded reason')+'; '+json.dumps(plan['refusals'],sort_keys=True))
        coverage=new if config.get('coverage_plans')=='current' else old
        complete=[r for r in coverage if r['status']=='prepared'and set(r['symbols'])<=switched]
        add('native_coverage',label,'complete_recorded_entry_sets',len(complete),'source selections','every listed entry has a saved matched observation; body invocation remains unassessed')
        if config.get('coverage_plans')=='current':
            rows[-1][-1]='every current entry has a saved matched observation; body invocation remains unassessed'
            historical=sum(a['status']=='prepared'and b['status']=='prepared'and
                set(b['symbols'])<=switched for a,b in zip(old,new))
            add('native_coverage',label,'historical_prepared_selections_rechecked_complete',
                historical,'source selections','fixed earlier prepared selections checked against current complete units')
        add('native_coverage',label,'prepared_selections_not_covered',sum(r['status']=='prepared'for r in coverage)-len(complete),'source selections','at least one native entry remains unsupported')
        if label=='canonical-20965':
            canonical_plans=coverage
            if config.get('prepared_failures_csv'):
                failures=[];remaining_classes=Counter()
                for name,a,b in zip(names,old,new):
                    if a['status']!='prepared':continue
                    reasons=(b['refusals'] if b['status']!='prepared' else
                        [dict(symbol=symbol,reason=refusal(symbol))for symbol in
                         sorted(set(b['symbols'])-switched)])
                    remaining_classes.update({r['reason']for r in reasons})
                    failures.extend([name,b['status'],r.get('symbol',''),r['reason']]
                                    for r in reasons)
                destination=args.csv.parent/config['prepared_failures_csv']
                with destination.open('w')as stream:
                    writer=csv.writer(stream,lineterminator='\n')
                    writer.writerow(['function','current_unit_status','missing_or_refused_symbol','reason'])
                    writer.writerows(failures)
                for rank,(reason,count)in enumerate(remaining_classes.most_common(),1):
                    add('remaining_prepared_class',label,reason,count,'source selections',
                        f'rank={rank}; fixed historical prepared denominator; overlapping classes')
    for plan in canonical_plans or []:
        reasons=({r['reason']for r in plan['refusals']}if plan['status']!='prepared'else{refusal(name)for name in plan['symbols']}-{None})
        classes.update(reasons)
    for name in intake:
        reason=refusal(name)
        if reason:class_symbols[reason]+=1
    for rank,(reason,count)in enumerate(classes.most_common(),1):
        add('failure_class','canonical-20965',reason,count,'source selections',f'rank={rank}; classes overlap; native entry bodies={class_symbols[reason]}')
    syscall_table={}
    for line in (ROOT/config['syscall_table']).read_text().splitlines():
        fields=line.split()
        if len(fields)>=4 and fields[0].isdigit()and fields[1]in ['common','64']:syscall_table[int(fields[0])]='__x64_'+fields[3]
    witnessed=set()
    for path in sorted(run.glob('syscalls-generation-*.csv.gz')):
        generation=path.name.split('-')[-1].split('.')[0]
        data=list(csv.DictReader(io.StringIO(unpack(path))))
        exits=[r for r in data if r['event']=='exit'and int(r['syscall'])>=0]
        observed=sorted({syscall_table.get(int(r['syscall']))for r in exits}&switched)
        plans=previous_plans(observed)
        observed={name for name,plan in zip(observed,plans)if plan['status']=='prepared'and set(plan['symbols'])<=switched}
        add('syscall_observation',generation,'completed_syscalls',len(exits),'returns','stock ptrace; registers are never modified')
        add('syscall_observation',generation,'paths_with_complete_patched_entry_sets',len(observed),'syscall handlers','syscall-table declarations joined to checked entry sets; not per-body counters')
        if generation!='0':witnessed.update(observed)
    add('syscall_observation','replaced','distinct_paths',len(witnessed),'syscall handlers','completed syscall paths in generations one and two; each recorded entry is patched')
    if config.get('body_aliases'):
        # Stock Linux function tracing records actual body entries. Join exact
        # ELF-checked alias/provider names, never names guessed from a suffix.
        alias_rows=(line.split()for line in (raw/config['body_aliases']).read_text().splitlines())
        aliases={row[0]:row[3]for row in alias_rows if row}
        origins={provider:row[0]for line in (versions/'functions.tsv').read_text().splitlines()
                 for row in [line.split()]for provider in row[1:]}
        all_bodies=set();all_sources=set()
        for path in sorted(run.glob('executed-generation-*.trace.gz')):
            generation=path.name.split('-')[-1].split('.')[0]
            records,bodies=body_counts(path,aliases)
            sources={origins[name]for name in bodies}
            for metric,value in [('retained_body_entry_records',records),
                                 ('distinct_native_bodies',len(bodies)),
                                 ('distinct_source_function_bodies',len(sources))]:
                add('stock_function_trace',generation,metric,value,'observations',
                    'existing Linux function tracer; entry observations, not completed calls or per-call timings; buffer loss can reduce coverage')
            if generation!='0':all_bodies.update(bodies);all_sources.update(sources)
        add('stock_function_trace','replaced','distinct_native_bodies',len(all_bodies),
            'native bodies','observed resident generation bodies; aliases verified against actual ELF entry instructions')
        add('stock_function_trace','replaced','distinct_source_function_bodies',len(all_sources),
            'source bodies','actual retained native entry observations; invocation of every prepared body is not established')
    args.csv.parent.mkdir(parents=True,exist_ok=True)
    if background:
        add('concurrent_workload','image','integrity_rounds',pressure_rounds,'rounds',
            'file bytes/extent, pipe bytes, mapped bytes and child status checked while the full journal switches')
        add('concurrent_workload','image','children_drained',int(bool(receipts and receipts[-1].get('children_drained'))),'process tree',
            'saved final workload receipt children_drained flag')
    if (run/'control-transport.csv.gz').is_file():
        transport=table('control-transport.csv')[0]
        for metric in ['capacity','request_size','header_size','manager_calls',
                       'request_payload_bytes','response_payload_bytes','readback_ns','controller_ns']:
            add('cold_control_transport',transport['mode'],metric,int(transport[metric]),
                'ns' if metric.endswith('_ns') else 'bytes' if metric.endswith(('size','bytes')) else 'count',
                'host-side diagnostic transport; logical payload or elapsed control work, not replacement call cost')
    with args.csv.open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(['section','cohort','metric','value','unit','detail']);writer.writerows(rows)
    print(json.dumps(dict(entries=len(linked),entry_checks=len(entries),workload_matches=matches,observed_syscall_paths=len(witnessed))))


if __name__=='__main__':main()
