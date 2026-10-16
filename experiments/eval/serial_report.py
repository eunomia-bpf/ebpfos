#!/usr/bin/env python3
"""Extract bounded UART coverage, call costs and I/O across publication."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows,text,write,median,percentile
from serial_run import FUNCTIONS
HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    complete=[];checks=[];jobs=[];cases=[];concurrent=[];request_io=[];recovery=[];calls=[];phases=[];attachments=[];admissions=[];loads=[];requests=[];publication=[];gaps=[];spans=[];excluded=[];misses=[];peers=[]
    images=set();outputs=defaultdict(set)
    entries={n:dict(function=n,module='drivers/tty',installed=1,native_fixed_calls=0,first_fixed_calls=0,second_fixed_calls=0,native_serial_calls=0,first_serial_calls=0,second_serial_calls=0)for n in FUNCTIONS}
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');root=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']
        assert cmd['argv'].count('-serial')==2 and 'stdio'in cmd['argv'] and any(s.startswith('unix:')for s in cmd['argv'])
        summary=json.loads(text(root/'summary.json.gz'));assert int(text(root/'controller.rc.gz'))==summary['errors']==0 and summary['functions']==4
        assert [text(root/('clock-'+s+'.gz')).strip()for s in ['before','after']]==['tsc','tsc']
        patches=rows(root/'entry-bytes.csv.gz');assert all(r['matched']=='1'and None not in r for r in patches)
        complete.append(dict(**key,functions=4,installed=0 if summary['native']else 4,controller_errors=0,entry_checks=len(patches)))
        for r in rows(root/'checks.csv.gz'):
            assert r['passed']=='1',(root,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        peer=json.loads(text(command.parent/(arm+'-peer.json.gz')));assert not peer['errors']and peer['received']==peer['sent']and peer['sent']>0
        peers.append(dict(**key,received=peer['received'],sent=peer['sent'],errors=len(peer['errors'])))
        work=rows(root/'workloads.csv.gz');assert len(work)==40
        for r in work:
            assert r['rc']=='0';r=dict(r);rawname=r['workload'];r['workload']='serial-echo'if rawname=='memory-mappings'else rawname
            jobs.append(dict(**key,**r));outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+rawname+'.log.gz')))
            if rawname=='memory-mappings':
                data=rows(root/('extra-'+r['sequence']+'-serial.csv.gz'));assert len(data)==2
                for c in data:
                    assert c['data_ok']=='1'and c['packets']=='64'and int(c['packet_bytes'])in [16,256]and int(c['bytes_checked'])==64*int(c['packet_bytes'])
                    assert int(c['end_ns'])-int(c['begin_ns'])==int(c['duration_ns'])>0
                    cases.append(dict(**key,sequence=r['sequence'],version=r['version'],**c))
        changes=rows(root/'switch.csv.gz');requests.extend(dict(**key,**r)for r in changes)
        windows=[r for r in changes if r['step'].startswith('loaded-switch-')]
        concurrent_bytes=0
        for path in sorted(root.glob('concurrent-extra-*-serial.csv.gz')):
            for r in rows(path):
                assert r['data_ok']=='1'and r['packets']=='64'and int(r['bytes_checked'])==64*int(r['packet_bytes'])
                overlap=[w for w in windows if int(r['begin_ns'])<int(w['end_ns'])and int(r['end_ns'])>int(w['begin_ns'])]
                concurrent.append(dict(**key,block=path.name,overlapping_requests=len(overlap),**r))
                concurrent_bytes+=int(r['bytes_checked'])
        for r in windows:
            overlap=[c for c in concurrent if c['group']==group and c['arm']==arm and int(c['begin_ns'])<int(r['end_ns'])and int(c['end_ns'])>int(r['begin_ns'])]
            request_io.append(dict(**key,step=r['step'],begin_ns=r['begin_ns'],end_ns=r['end_ns'],overlapping_io_cases=len(overlap),all_overlapping_data_checks_pass=int(all(c['data_ok']=='1'for c in overlap))))
        if not summary['native']:
            data=rows(root/'recovery-extra-serial.csv.gz');assert len(data)==2
            assert 'EV_SERIAL_OK'in text(root/'recovery-extra.log.gz')
            for r in data:
                assert r['data_ok']=='1'and r['packets']=='64'and int(r['bytes_checked'])==64*int(r['packet_bytes'])
                recovery.append(dict(**key,**r))
            assert "invalid mem access 'scalar'"in text(root/'invalid.verifier.gz')
            assert "prog 'invalid': BPF program load failed: -EACCES"in text(root/'controller.log.gz')
            for name in FUNCTIONS:
                for version,suffix in [('1','first'),('2','second')]:
                    stem=name+'-'+suffix;ex=next(r for r in rows(root/(stem+'.exports.csv.gz'))if r['function']==name)
                    match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(root/(stem+'.verifier.gz')));assert match
                    admissions.append(dict(**key,function=name,version=version,root_jit_bytes=ex['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
        assert peer['sent']==8*17408+concurrent_bytes+(0 if summary['native']else 17408)
        loads.extend(dict(**key,**r)for r in rows(root/'loads.csv.gz'))
        for kind in ['initial-native-publication','compiled-retarget','unchanged-selection']:
            ds=[int(r['duration_ns'])for r in windows if ('initial-native-publication'if r['from']=='0'else'compiled-retarget'if r['from']!=r['to']else'unchanged-selection')==kind]
            if ds:publication.append(dict(**key,kind=kind,requests=len(ds),median_ns=median(ds),p99_ns=percentile(ds,.99),maximum_ns=max(ds)))
        buckets=defaultdict(list)
        for r in rows(root/'heartbeat.csv.gz'):
            end=int(r['actual_ns']);begin=end-int(r['gap_ns']);inside=any(begin<int(w['end_ns'])and end>=int(w['begin_ns'])for w in windows)
            buckets['overlaps-switch'if inside else'outside-switch'].append(int(r['gap_ns']))
        for kind,ds in buckets.items():gaps.append(dict(**key,window=kind,samples=len(ds),median_ns=median(ds),p99_ns=percentile(ds,.99),maximum_ns=max(ds)))
        observed=rows(root/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(observed),recursion_misses=sum(int(r['recursion_misses'])for r in observed)))
        if arm.endswith('-counted'):
            attached=rows(root/'count-attachments.csv.gz');assert len(attached)==4*(1 if summary['native']else 2)and all(r['rc']=='0'for r in attached)
            attachments.extend(dict(**key,**r)for r in attached)
            aggregate=defaultdict(int)
            for r in rows(root/'hits.csv.gz'):aggregate[r['function'],r['version'],r['phase']]+=int(r['entries'])
            for (name,version,phase),count in aggregate.items():
                phases.append(dict(**key,function=name,version=version,phase=phase,calls=count))
                if phase=='2':entries[name][('native'if version=='0'else'first'if version=='1'else'second')+'_fixed_calls']+=count
            data=rows(root/'workload-calls.csv.gz');assert len(data)==4*len(work)
            for r in data:
                assert r['lookup_rc']=='0'and int(r['after'])-int(r['before'])==int(r['calls'])>=0
                r=dict(r);r['workload']='serial-echo'if r['workload']=='memory-mappings'else r['workload'];calls.append(dict(**key,**r))
                if r['workload']=='serial-echo':entries[r['function']][('native'if r['version']=='0'else'first'if r['version']=='1'else'second')+'_serial_calls']+=int(r['calls'])
        ds=defaultdict(list);aggregate=defaultdict(lambda:defaultdict(int))
        for r in rows(root/'spans.csv.gz'):
            identity=r['function'],r['version'];assert r['function']in FUNCTIONS
            if r['ns']:ds[identity].append(int(r['ns']))
            if r['sample']in ['0','']:
                for f in ['entries','total','omitted','unpaired','migrated','switched','entry_lost']:aggregate[identity][f]+=int(r[f])
        for (name,version),counts in aggregate.items():
            residual=counts['entries']-sum(counts[k]for k in ['total','unpaired','migrated','switched','entry_lost'])
            excluded.append(dict(**key,function=name,version=version,residual_entries=residual,**counts))
            values=ds[name,version]
            spans.append(dict(**key,function=name,version=version,calls=counts['total'],samples=len(values),minimum_ns=min(values)if values else'',median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)if values else''))
    assert len(complete)==8 and len(images)==1
    for name,values in outputs.items():assert len(values)==1,(name,'native/compiled outputs differ')
    comparisons=[]
    for r in spans:
        if r['version']=='0'or not r['samples']:continue
        b=next(v for v in spans if v['function']==r['function']and v['version']=='0')
        if b['samples']:comparisons.append(dict(function=r['function'],version=r['version'],native_samples=b['samples'],compiled_samples=r['samples'],native_median_ns=b['median_ns'],compiled_median_ns=r['median_ns'],median_difference_ns=r['median_ns']-b['median_ns'],native_p99_ns=b['p99_ns'],compiled_p99_ns=r['p99_ns']))
    ratios=[];case_ratios=[]
    for group,name in sorted({(r['group'],r['workload'])for r in jobs}):
        rs=[r for r in jobs if(r['group'],r['workload'])==(group,name)];base=[int(r['duration_ns'])for r in rs if r['version']=='0']
        for version in ['1','2']:
            values=[int(r['duration_ns'])for r in rs if r['version']==version]
            ratios.append(dict(group=group,workload=name,version=version,native_samples=len(base),compiled_samples=len(values),native_median_ns=median(base),compiled_median_ns=median(values),compiled_over_native=median(values)/median(base)))
    for group,case in sorted({(r['group'],r['case'])for r in cases}):
        rs=[r for r in cases if(r['group'],r['case'])==(group,case)];base=[float(r['ns_per_packet'])for r in rs if r['version']=='0']
        for version in ['1','2']:
            values=[float(r['ns_per_packet'])for r in rs if r['version']==version]
            case_ratios.append(dict(group=group,case=case,packet_bytes=rs[0]['packet_bytes'],version=version,native_samples=len(base),compiled_samples=len(values),native_median_ns=median(base),compiled_median_ns=median(values),compiled_over_native=median(values)/median(base)))
    for category,suffix,data in [('coverage','entries',list(entries.values())),('coverage','phases',phases),('coverage','job-calls',calls),('coverage','attachments',attachments),('coverage','misses',misses),('overhead','workloads',jobs),('overhead','ratios',ratios),('overhead','cases',cases),('overhead','case-ratios',case_ratios),('overhead','spans',spans),('overhead','comparisons',comparisons),('overhead','exclusions',excluded),('switching','requests',requests),('switching','loads',loads),('switching','summary',publication),('switching','disruption',gaps),('switching','concurrent-io',concurrent),('switching','request-io',request_io),('safety','completions',complete),('safety','checks',checks),('safety','admissions',admissions),('safety','recovery-io',recovery),('safety','peer',peers)]:write(HERE/category/('serial-'+suffix+'.csv'),data)
    print(json.dumps(dict(image_sha256=next(iter(images)),completions=complete,fixed_jobs=len(jobs),entries=list(entries.values()),fixed_packets=sum(int(r['packets'])for r in cases),fixed_bytes=sum(int(r['bytes_checked'])for r in cases),concurrent_cases=len(concurrent),overlapping_concurrent_cases=sum(r['overlapping_requests']>0 for r in concurrent),concurrent_packets=sum(int(r['packets'])for r in concurrent),recovery_packets=sum(int(r['packets'])for r in recovery),loaded_requests_overlapping_io=sum(r['overlapping_io_cases']>0 for r in request_io),entry_checks=sum(r['entry_checks']for r in complete),comparisons=comparisons,exclusions=excluded,ratios=ratios,case_ratios=case_ratios,publications=publication,observer_misses=misses),indent=2))


if __name__=='__main__':main()
