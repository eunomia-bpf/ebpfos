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
from runtime.link.pipeline import ROOT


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
    assert unpack(run/'controller.rc.gz').strip()=='0'
    lifecycle = None
    if config.get('require_system_running'):
        lifecycle, = table('lifecycle.csv')
        assert lifecycle['result']=='0' and lifecycle['actual']==lifecycle['required']
    manifest=[line.split() for line in (versions/'functions-ready.tsv').read_text().splitlines()]
    linked={row[0]for row in manifest};assert len(linked)==len(manifest)
    providers={name for line in (versions/'functions.tsv').read_text().splitlines()
               for name in line.split()[1:]}
    rounds=config.get('rounds',1)
    assert isinstance(rounds,int) and rounds>0
    operations=table('transactions.csv');switches=[r for r in operations if r['step'].startswith('switch-')]
    assert [(int(r['from']),int(r['to']))for r in switches]==[(0,1),(1,2),(2,1),(1,0)]*rounds
    assert all(int(r['result'])==0 and r['state']==r['to']for r in switches)
    assert any(r['step']=='invalid-last-member'and int(r['result'])<0 and r['state']=='-1'for r in operations)
    stale=[r for r in operations if r['step']=='stale-from']
    assert len(stale)==2*rounds and all(r['result']=='-116'and r['state']=='1'for r in stale)
    if config.get('require_direct_target_refusal'):
        assert any(r['step']=='ordinary-native-view'and int(r['result'])>=0 for r in operations)
        assert any(r['step']=='direct-body-view-refused'and r['result']=='-91'and r['state']=='0'for r in operations)
    view_refusals = []
    if config.get('require_view_refusals'):
        view_refusals = table('view-refusals.csv')
        assert view_refusals
        assert all(r['result']=='-91' and r['abi_equal']=='1' and
                   r['type_ids_distinct']=='1' for r in view_refusals)
        requested = [line.split() for line in
                     (raw/config['view_refusals']).read_text().splitlines()]
        assert {(r['source'],r['target']) for r in view_refusals} == {
            (row[0],row[1]) for row in requested}
    entries=table('entry-bytes.csv');original={r['function']:r for r in entries if r['round']=='-1'}
    assert set(original)==linked and len(entries)==len(linked)*(1+4*rounds)
    for r in entries:
        assert r['matched']=='1'
        if r['generation']=='0':assert r['actual']==original[r['function']]['actual']
        else:
            instruction=bytes.fromhex(r['actual']);assert instruction[0]==0xe9
            assert int(r['site'],16)+5+int.from_bytes(instruction[1:],'little',signed=True)==int(r['expected_target'],16)
    oracle=raw/config['oracle'];assert unpack(oracle/'controller.rc.gz').strip()=='0'
    expected=gzip.decompress((oracle/'workload.stdout.gz').read_bytes())
    outputs=sorted(run.glob('workload*.stdout.gz'));assert len(outputs)==1+4*rounds
    assert all(gzip.decompress(path.read_bytes())==expected for path in outputs)
    receipts=[json.loads(line)for line in unpack(run/'workloads.jsonl.gz').splitlines()]
    background = config.get('background_workload', False)
    assert len(receipts)==1+4*rounds+(2 if background else 0) and all(not r.get('errno')for r in receipts)
    pressure_rounds = 0
    if background:
        assert receipts[0]['op']=='spawn' and receipts[0]['ready']
        assert receipts[-1]['op']=='join' and receipts[-1]['children_drained']
        pressure, = list(csv.reader(unpack(run/'background.stdout.gz').splitlines()))
        assert pressure[0]=='native-pressure' and int(pressure[1])>0 and pressure[2]=='0'
        pressure_rounds = int(pressure[1])
    after=units(read(raw/config['after_inventory']))
    if config.get('before_plans_csv'):
        saved={}
        for filename in config['before_plans_csv']:
            for row in csv.DictReader((ROOT/filename).open()):
                name=row['function']
                if name in saved:raise ValueError('duplicate reference source selection: '+name)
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
        if name in linked:return None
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
            'actual kernel state equals CO-RE-resolved SYSTEM_RUNNING; checked again before journal preparation')
    add('execution','image','native_entries_switched',len(linked),'entry bodies','same-source native code; not eBPF admissions')
    add('execution','image','source_native_generations',2,'generations','compiled IR bodies share original globals and call original entries')
    add('execution','image','switches_and_restores',len(switches),'operations','one journal; stock text patcher; all results zero')
    add('execution','image','entry_states_checked',len(entries),'entry states','all JMP targets decoded independently; originals restored exactly')
    add('execution','image','workload_matches',len(outputs),'windows',
        'all five outputs equal separate native Linux' if rounds==1 else 'every output equals separate native Linux')
    add('execution','image','stale_requests_refused',len(stale),'requests','active generation remains one')
    if config.get('require_direct_target_refusal'):
        add('execution','image','indirect_body_binding_refused',1,'requests',
            'ordinary native-view control succeeds; direct-only body alias is refused before an indirect task/object binding can be created')
    if view_refusals:
        add('execution','image','indirect_no_landing_pad_provider_refused',len(view_refusals),'requests',
            'first generation provider of each recorded direct-only source keeps its ABI and has a distinct prototype; indirect view creation refuses it')
    elapsed=[int(r['end_ns'])-int(r['begin_ns'])for r in switches]
    for label,value in [('minimum',min(elapsed)),('median',statistics.median(elapsed)),('maximum',max(elapsed))]:
        add('timing','image','switch_'+label,value,'ns',
            'four kernel control intervals including text synchronization; no per-call timing claim' if rounds==1 else
            'all kernel control intervals including text synchronization; no per-call timing claim')
    for r in switches:add('timing','image','switch_'+r['from']+'_to_'+r['to'],int(r['end_ns'])-int(r['begin_ns']),'ns','kernel control interval')
    previous=(ROOT/config['previous_raw'] if config.get('previous_raw') else raw)/config['previous_run']/'native-link'
    old_count=int(next(csv.DictReader(io.StringIO(unpack(previous/'transactions.csv.gz'))))['count'])
    comparison=config.get('comparison',{})
    add('execution','image',comparison.get('before_metric','entries_before_prototype_copy'),old_count,'entry bodies',comparison.get('before_detail','separate successful KVM run; different-prototype candidates omitted'))
    add('execution','image',comparison.get('gain_metric','entries_gained_by_prototype_copy'),len(linked)-old_count,'entry bodies',comparison.get('gain_detail','completed source prototypes retained on IR-identical native bodies'))
    final_resolution=versions/'final-link-resolution.json'
    if final_resolution.is_file():
        resolved=json.loads(final_resolution.read_text());assert resolved['valid']
        assert all(row['prevailing']for row in resolved['functions'])
        add('compiler','image','resolved_weak_bodies',len(resolved['functions']),'IR bodies','stock linker selects the same final source definitions before and after native version generation; weak linkage retained')
        add('execution','image','resolved_weak_entries',sum(row['function']in linked for row in resolved['functions']),'entry bodies','typed native bindings passed KVM publication and restore')
    add('scope','image','protected_admissions',0,'functions','all replacement bodies are native staged exceptions')
    if config.get('source_type_machine_comparison'):
        machine=json.loads((raw/config['source_type_machine_comparison']).read_text())
        assert machine['valid']
        add('compiler','image','source_type_unchanged_code_bytes',machine['unchanged_code_bytes'],
            'bytes','every original executable section remains byte-identical before final relocation')
        add('compiler','image','source_type_added_data_bytes',machine['additional_allocated_bytes'],
            'bytes','constant C function-pointer declarations; no function body or call-path instruction added')
        declarations=json.loads((raw/config['source_type_declarations']).read_text())
        assert declarations['defined_functions']==0
        add('compiler','image','retained_C_function_declarations',declarations['retained'],
            'declarations','actual C pointer types matched to original source types and physical ABI')
        contracts=json.loads((raw/config['source_type_contracts']).read_text())
        add('compiler','image','source_typed_native_generation_records',contracts['added_functions'],
            'BTF FUNC records','identical native IR bodies retain their source declaration prototypes and ABI attributes')
    if config.get('body_machine_object_comparison'):
        machine=json.loads((raw/config['body_machine_object_comparison']).read_text())
        assert machine['valid']
        add('compiler','image','unchanged_native_allocated_bytes',machine['unchanged_allocated_bytes'],
            'bytes','all allocated code and data sections of the machine aggregate remain byte-identical; ELF aliases added; final relocations may differ')
    elif config.get('machine_object_comparison'):
        machine=json.loads((raw/config['machine_object_comparison']).read_text())
        assert machine['same_machine_object']
        add('compiler','image','unchanged_native_machine_object_bytes',machine['bytes'],'bytes','same aggregate native object; final symbol relocations may differ')
    else:
        text_comparison=json.loads((raw/'text-comparison.json').read_text())
        assert text_comparison['same_native_text']
        add('compiler','image','unchanged_native_text_bytes',text_comparison['text_bytes'],'bytes','BTF prototype completion changes no native text bytes')
    for suite,count in config.get('host_controls',{'native':109,'image':5}).items():
        control=unpack(raw/'controls'/(suite+'.log.gz'))
        noun='test' if count==1 else 'tests'
        assert f'Ran {count} {noun}' in control and control.rstrip().endswith('OK')
        add('host_controls',suite,'passed',count,'tests','compiler diagnostics; execution claims use KVM evidence separately')
    classes=Counter();class_symbols=Counter();canonical_plans=None
    full_before=(units(read(ROOT/config['full_input_before_inventory']))
                 if config.get('full_input_before_inventory') else None)
    native_before = None
    if config.get('native_coverage_before_manifest'):
        assert full_before is not None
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
                                if plan['status']=='prepared' and set(plan['symbols'])<=linked}
                losses = old_complete-new_complete
                if losses and not config.get('native_coverage_loss_reason'):
                    raise RuntimeError('complete native coverage losses: '+', '.join(sorted(losses)))
                for metric,value in [('before_complete',len(old_complete)),('after_complete',len(new_complete)),
                                     ('gained',len(new_complete-old_complete)),('lost',len(losses))]:
                    add('matched_native_coverage',label,metric,value,'source selections',
                        'complete units compared with the preceding accepted KVM entry manifest')
                for name in sorted(losses):
                    add('matched_native_coverage_loss',label,name,1,'source selection',
                        config['native_coverage_loss_reason'])
            full_lost=[name for name,a,b in zip(names,full_old,new)
                       if a['status']=='prepared'and b['status']!='prepared']
            if full_lost and not config.get('full_input_plan_loss_reason'):
                raise RuntimeError('full-input source plan losses: '+', '.join(full_lost))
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
                    config['full_input_plan_loss_reason'])
        lost=[name for name,a,b in zip(names,old,new)if a['status']=='prepared'and b['status']!='prepared']
        for metric,value in [('names',len(names)),('before_prepared',sum(r['status']=='prepared'for r in old)),('after_prepared',sum(r['status']=='prepared'for r in new)),('lost',len(lost)),('gained',sum(a['status']!='prepared'and b['status']=='prepared'for a,b in zip(old,new)))]:
            add('frozen_plans',label,metric,value,'source selections','source-unit plans; not verifier admission counts')
        if lost:
            reason=config.get('plan_loss_reason')
            if not reason:raise RuntimeError('source plan losses: '+', '.join(lost))
            for name,plan in zip(names,new):
                if name in lost:
                    add('source_plan_loss',label,name,1,'source selection',
                        reason+'; '+json.dumps(plan['refusals'],sort_keys=True))
        coverage=new if config.get('coverage_plans')=='current' else old
        complete=[r for r in coverage if r['status']=='prepared'and set(r['symbols'])<=linked]
        add('native_coverage',label,'complete_recorded_entry_sets',len(complete),'source selections','every entry in the earlier recorded unit was switched; invocation of every body is not established')
        if config.get('coverage_plans')=='current':
            rows[-1][-1]='every entry in the current source unit was switched; invocation of every body is not established'
            historical=sum(a['status']=='prepared'and b['status']=='prepared'and
                set(b['symbols'])<=linked for a,b in zip(old,new))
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
                         sorted(set(b['symbols'])-linked)])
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
    for plan in canonical_plans:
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
        observed=sorted({syscall_table.get(int(r['syscall']))for r in exits}&linked)
        plans=previous_plans(observed)
        observed={name for name,plan in zip(observed,plans)if plan['status']=='prepared'and set(plan['symbols'])<=linked}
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
            records=[]
            for line in unpack(path).splitlines():
                if line.startswith('#')or ': ' not in line:continue
                event=line.split(': ',1)[1].split(' <-',1)[0].strip()
                if event in aliases:records.append(aliases[event])
            bodies=set(records);sources={origins[name]for name in bodies}
            for metric,value in [('retained_body_entry_records',len(records)),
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
        add('concurrent_workload','image','children_drained',1,'process tree',
            'ready-acknowledged workload joined after original entries were restored')
    if (run/'control-transport.csv.gz').is_file():
        transport, = table('control-transport.csv')
        for metric in ['capacity','request_size','header_size','manager_calls',
                       'request_payload_bytes','response_payload_bytes','readback_ns','controller_ns']:
            add('cold_control_transport',transport['mode'],metric,int(transport[metric]),
                'ns' if metric.endswith('_ns') else 'bytes' if metric.endswith(('size','bytes')) else 'count',
                'host-side diagnostic transport; logical payload or elapsed control work, not replacement call cost')
    with args.csv.open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(['section','cohort','metric','value','unit','detail']);writer.writerows(rows)
    print(json.dumps(dict(entries=len(linked),entry_checks=len(entries),workload_matches=len(outputs),observed_syscall_paths=len(witnessed))))


if __name__=='__main__':main()
