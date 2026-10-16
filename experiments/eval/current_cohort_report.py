#!/usr/bin/env python3
"""Extract current-cohort entry coverage, costs and code restoration."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows,text,write,median,percentile
HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    labels={r['function']:r for r in rows(a.raw/'cohort-labels.csv.gz')};count=len(labels)
    completed=[];checks=[];jobs=[];admissions=[];loads=[];requests=[];gaps=[];misses=[];attachments=[];phases=[];spans=[];exclusions=[];outputs=defaultdict(set);job_calls=defaultdict(list)
    images=set();entries={name:dict(function=name,module=r['module'],canonical_BusyBox_member=int(r['canonical_BusyBox_member']),native_fixed_calls=0,first_fixed_calls=0,second_fixed_calls=0,native_busybox_calls=0,first_busybox_calls=0,second_busybox_calls=0)for name,r in labels.items()}
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');root=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        summary=json.loads(text(root/'summary.json.gz'));rc=int(text(root/'controller.rc.gz'))
        assert rc==summary['errors']==0 and summary['functions']==count
        images.add(json.loads(text(command))['image_sha256'])
        assert [text(root/('clock-'+part+'.gz')).strip()for part in ['before','after']]==['tsc','tsc']
        patches=rows(root/'entry-bytes.csv.gz');assert all(r['matched']=='1'and None not in r for r in patches)
        selection=rows(root/'coverage.csv.gz');assert len(selection)==count
        completed.append(dict(**key,functions=count,installed=0 if summary['native']else count,observation_enabled=summary['observed'],selected_span_entries=sum(r['observed_selection']=='1'for r in selection),controller_errors=summary['errors'],entry_checks=len(patches)))
        for r in rows(root/'checks.csv.gz'):
            assert r['passed']=='1',(root,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        work=rows(root/'workloads.csv.gz');assert len(work)==32
        for r in work:
            assert r['rc']=='0';jobs.append(dict(**key,**r));outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
        loads.extend(dict(**key,**r)for r in rows(root/'loads.csv.gz'))
        if not summary['native']:
            assert "invalid mem access 'scalar'"in text(root/'invalid.verifier.gz')
            for function in labels:
                for version,suffix in [('1','first'),('2','second')]:
                    stem=function+'-'+suffix
                    export=next(r for r in rows(root/(stem+'.exports.csv.gz'))if r['function']==function)
                    match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(root/(stem+'.verifier.gz')));assert match
                    admissions.append(dict(**key,function=function,module=labels[function]['module'],version=version,root_jit_bytes=export['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
        observed=rows(root/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(observed),recursion_misses=sum(int(r['recursion_misses'])for r in observed)))
        if arm.endswith('-counted'):
            attached=rows(root/'count-attachments.csv.gz');assert len(attached)==count*(1 if summary['native']else 2)and all(r['rc']=='0'for r in attached)
            attachments.extend(dict(**key,**r)for r in attached)
            grouped=defaultdict(int)
            for r in rows(root/'hits.csv.gz'):grouped[r['function'],r['version'],r['phase']]+=int(r['entries'])
            for (function,version,phase),calls in grouped.items():
                phases.append(dict(**key,function=function,module=labels[function]['module'],version=version,phase=phase,calls=calls))
                if phase=='2':entries[function][('native'if version=='0'else'first'if version=='1'else'second')+'_fixed_calls']+=calls
            calls=rows(root/'workload-calls.csv.gz');assert len(calls)==count*len(work)
            for r in calls:
                assert r['lookup_rc']=='0'and int(r['after'])-int(r['before'])==int(r['calls'])>=0
                if r['workload']=='busybox':entries[r['function']][('native'if r['version']=='0'else'first'if r['version']=='1'else'second')+'_busybox_calls']+=int(r['calls'])
                if int(r['calls'])or r['function']in ['get_next_ino','has_pid_permissions']:job_calls[r['workload']].append(dict(**key,**r))
        durations=defaultdict(list);aggregate=defaultdict(lambda:defaultdict(int))
        for r in rows(root/'spans.csv.gz'):
            identity=r['function'],r['version'];assert r['function']in ['get_next_ino','has_pid_permissions']
            if r['ns']:durations[identity].append(int(r['ns']))
            if r['sample']in ['0','']:
                for field in ['entries','total','omitted','unpaired','migrated','switched','entry_lost']:aggregate[identity][field]+=int(r[field])
        for (function,version),values in aggregate.items():
            residual=values['entries']-sum(values[k]for k in ['total','unpaired','migrated','switched','entry_lost'])
            exclusions.append(dict(**key,function=function,version=version,residual_entries=residual,**values))
            ds=durations[function,version]
            spans.append(dict(**key,function=function,version=version,calls=values['total'],samples=len(ds),minimum_ns=min(ds)if ds else'',median_ns=median(ds),p95_ns=percentile(ds,.95),p99_ns=percentile(ds,.99),maximum_ns=max(ds)if ds else''))
        changes=rows(root/'switch.csv.gz');requests.extend(dict(**key,**r)for r in changes)
        windows=[(int(r['begin_ns']),int(r['end_ns']))for r in changes if r['step'].startswith('loaded-switch-')]
        intervals=defaultdict(list)
        for r in rows(root/'heartbeat.csv.gz'):
            end=int(r['actual_ns']);begin=end-int(r['gap_ns']);intervals['overlaps-switch'if any(begin<hi and end>=lo for lo,hi in windows)else'outside-switch'].append(int(r['gap_ns']))
        for window,values in intervals.items():gaps.append(dict(**key,window=window,samples=len(values),median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)))
    assert len(completed)==8 and len(images)==1
    for workload,values in outputs.items():assert len(values)==1,(workload,'output differs')
    comparisons=[]
    for r in spans:
        if r['version']=='0' or not r['samples']:continue
        baseline=next(b for b in spans if b['function']==r['function']and b['version']=='0')
        if not baseline['samples']:continue
        comparisons.append(dict(function=r['function'],version=r['version'],native_calls=baseline['calls'],compiled_calls=r['calls'],native_samples=baseline['samples'],compiled_samples=r['samples'],native_median_ns=baseline['median_ns'],compiled_median_ns=r['median_ns'],median_difference_ns=r['median_ns']-baseline['median_ns'],native_p99_ns=baseline['p99_ns'],compiled_p99_ns=r['p99_ns']))
    ratios=[]
    for group,workload in sorted({(r['group'],r['workload'])for r in jobs}):
        selected=[r for r in jobs if(r['group'],r['workload'])==(group,workload)]
        native=[int(r['duration_ns'])for r in selected if r['version']=='0']
        for version in ['1','2']:
            compiled=[int(r['duration_ns'])for r in selected if r['version']==version]
            ratios.append(dict(group=group,workload=workload,version=version,native_samples=len(native),compiled_samples=len(compiled),native_median_ns=median(native),compiled_median_ns=median(compiled),compiled_over_native=median(compiled)/median(native)))
    modules=[]
    for module in sorted({r['module']for r in entries.values()}):
        rs=[r for r in entries.values()if r['module']==module];denominator=827 if module=='kernel/sched'else''
        modules.append(dict(module=module,source_functions_fixed_census=denominator,installed=len(rs),installed_percent_of_census=100*len(rs)/denominator if denominator else'',native_fixed_observed=sum(r['native_fixed_calls']>0 for r in rs),compiled_fixed_observed=sum(r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs),native_busybox_observed=sum(r['native_busybox_calls']>0 for r in rs),compiled_busybox_observed=sum(r['first_busybox_calls']+r['second_busybox_calls']>0 for r in rs)))
    publication=[]
    for group,arm in sorted({(r['group'],r['arm'])for r in requests}):
        selected=[r for r in requests if(r['group'],r['arm'])==(group,arm)and r['step'].startswith('loaded-switch-')]
        for kind in ['initial-native-publication','compiled-retarget','unchanged-selection']:
            values=[int(r['duration_ns'])for r in selected if ('initial-native-publication'if r['from']=='0'else'compiled-retarget'if r['from']!=r['to']else'unchanged-selection')==kind]
            if values:publication.append(dict(group=group,arm=arm,kind=kind,requests=len(values),median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)))
    for path,data in [('coverage/current-cohort-entries.csv',list(entries.values())),('coverage/current-cohort-modules.csv',modules),('coverage/current-cohort-phases.csv',phases),('coverage/current-cohort-attachments.csv',attachments),('coverage/current-cohort-misses.csv',misses),('overhead/current-cohort-workloads.csv',jobs),('overhead/current-cohort-ratios.csv',ratios),('overhead/current-cohort-spans.csv',spans),('overhead/current-cohort-comparisons.csv',comparisons),('overhead/current-cohort-exclusions.csv',exclusions),('safety/current-cohort-completions.csv',completed),('safety/current-cohort-checks.csv',checks),('safety/current-cohort-admissions.csv',admissions),('switching/current-cohort-requests.csv',requests),('switching/current-cohort-loads.csv',loads),('switching/current-cohort-summary.csv',publication),('switching/current-cohort-disruption.csv',gaps)]:write(HERE/path,data)
    for workload,data in job_calls.items():write(HERE/('coverage/current-cohort-'+workload+'-calls.csv'),data)
    observed=[r for r in entries.values()if r['first_fixed_calls']+r['second_fixed_calls']>0];busybox=[r for r in entries.values()if r['first_busybox_calls']+r['second_busybox_calls']>0]
    print(json.dumps(dict(image_sha256=next(iter(images)),completions=completed,fixed_jobs=len(jobs),installed_functions=count,installed_canonical=sum(r['canonical_BusyBox_member']for r in entries.values()),observed_compiled=len(observed),observed_compiled_canonical=sum(r['canonical_BusyBox_member']for r in observed),observed_busybox=len(busybox),modules=modules,new_arrivals=[entries[n]for n in ['get_next_ino','has_pid_permissions']],comparisons=comparisons,exclusions=exclusions,ratios=ratios,publications=publication,entry_checks=sum(r['entry_checks']for r in completed),observer_misses=misses),indent=2))


if __name__=='__main__':main()
