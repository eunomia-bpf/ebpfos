#!/usr/bin/env python3
"""Extract packet delivery intervals, including gaps before the next transfer."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows,text,write,median,percentile
from serial_run import FUNCTIONS
HERE=Path(__file__).resolve().parent


def kind(r):
    return 'initial'if r['from']=='0'else'unchanged'if r['from']==r['to']else'retarget'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
    completed=[];checks=[];jobs=[];cases=[];packets=[];requests=[];loads=[];admissions=[];peers=[];request_io=[];heartbeats=[]
    images=set();outputs=defaultdict(set)
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm=command.name.removesuffix('-command.json.gz');base=command.parent/arm;group=str(command.parent.relative_to(a.raw));key=dict(group=group,arm=arm)
        cmd=json.loads(text(command));images.add(cmd['image_sha256']);assert '-enable-kvm'in cmd['argv']and cmd['argv'].count('-serial')==2
        s=json.loads(text(base/'summary.json.gz'));assert int(text(base/'controller.rc.gz'))==s['errors']==0 and s['functions']==4 and s['observed']==0
        assert bool(s['native'])==(arm=='native')
        assert [text(base/('clock-'+c+'.gz')).strip()for c in ['before','after']]==['tsc','tsc']
        assert not rows(base/'observer-misses.csv.gz')and not rows(base/'count-attachments.csv.gz')
        patches=rows(base/'entry-bytes.csv.gz');assert all(r['matched']=='1'and None not in r for r in patches)
        completed.append(dict(**key,functions=4,installed=0 if s['native']else 4,errors=0,entry_checks=len(patches)))
        for r in rows(base/'checks.csv.gz'):
            assert r['passed']=='1',(base,r)
            if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
        changes=rows(base/'switch.csv.gz');requests.extend(dict(**key,**r)for r in changes)
        loaded=[r for r in changes if r['step'].startswith('loaded-switch-')]
        if arm!='native':
            assert len(loaded)==12 and all(r['transport_rc']==r['result']=='0'for r in loaded)
            assert [kind(r)for r in loaded]==['initial']+(['retarget']if arm=='retarget'else['unchanged'])*11
            assert all(int(r['end_ns'])<=int(q['begin_ns'])for r,q in zip(loaded,loaded[1:]))
            stale=next(r for r in changes if r['step']=='stale-update');assert stale['result']=='-116'and stale['state']=='2'
            assert "invalid mem access 'scalar'"in text(base/'invalid.verifier.gz')and "prog 'invalid': BPF program load failed: -EACCES"in text(base/'controller.log.gz')
            for name in FUNCTIONS:
                for version,suffix in [('1','first'),('2','second')]:
                    stem=name+'-'+suffix;ex=next(r for r in rows(base/(stem+'.exports.csv.gz'))if r['function']==name)
                    match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(base/(stem+'.verifier.gz')));assert match
                    admissions.append(dict(**key,function=name,version=version,jit_bytes=ex['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
        else:assert not loaded
        loads.extend(dict(**key,**r)for r in rows(base/'loads.csv.gz'))
        work=rows(base/'workloads.csv.gz');assert len(work)==10
        fixed={}
        for r in work:
            assert r['rc']=='0';r=dict(r);source=r['workload'];r['workload']='serial-echo'if source=='memory-mappings'else source
            jobs.append(dict(**key,**r));outputs[r['workload']].add(text(base/('work-'+r['sequence']+'-'+source+'.log.gz')))
            if source=='memory-mappings':fixed['extra-'+r['sequence']]=r
        guest_packets=[]
        for path in sorted(base.glob('*-packets.csv.gz')):
            stem=path.name.removesuffix('-packets.csv.gz')
            if stem.startswith('concurrent-extra-'):phase='concurrent';sequence='';version=''
            elif stem=='recovery-extra':phase='recovery';sequence='';version='0';assert arm!='native'
            else:phase='fixed';job=fixed[stem];sequence=job['sequence'];version=job['version']
            summary=rows(base/(stem+'-serial.csv.gz'));assert len(summary)==2
            events=rows(path);assert len(events)==128
            assert len({r['pid']for r in events})==1 and {r['pid']for r in events}=={r['pid']for r in summary}
            for c in summary:
                case=c['case'];begin=int(c['begin_ns']);end=int(c['end_ns'])
                assert c['data_ok']=='1'and c['packets']=='64'and int(c['bytes_checked'])==64*int(c['packet_bytes'])and end-begin==int(c['duration_ns'])>0
                cases.append(dict(**key,phase=phase,block=stem,sequence=sequence,version=version,**c))
                es=sorted((r for r in events if r['case']==case),key=lambda r:int(r['packet']));assert [int(r['packet'])for r in es]==list(range(64))
                previous=begin
                for r in es:
                    lo=int(r['begin_ns']);hi=int(r['end_ns']);assert begin<=previous<=lo<hi<=end and hi-lo==int(r['duration_ns'])and r['data_ok']=='1'and r['packet_bytes']==c['packet_bytes']
                    overlap=[w for w in loaded if previous<int(w['end_ns'])and hi>int(w['begin_ns'])]if phase=='concurrent'else[]
                    exposure='+'.join(sorted({kind(w)for w in overlap}))if overlap else'outside'
                    row=dict(**key,phase=phase,block=stem,sequence=sequence,version=version,**r,
                        service_begin_ns=previous,service_ns=hi-previous,preceding_gap_ns=lo-previous,
                        exposure=exposure,overlapping_requests=len(overlap),overlap_ns=sum(min(hi,int(w['end_ns']))-max(previous,int(w['begin_ns']))for w in overlap))
                    guest_packets.append(row);packets.append(row);previous=hi
                assert int(es[-1]['end_ns'])<=end
        for w in loaded:
            hits=[r for r in guest_packets if r['phase']=='concurrent'and int(r['service_begin_ns'])<int(w['end_ns'])and int(r['end_ns'])>int(w['begin_ns'])]
            request_io.append(dict(**key,step=w['step'],kind=kind(w),begin_ns=w['begin_ns'],end_ns=w['end_ns'],duration_ns=w['duration_ns'],overlapping_packets=len(hits),maximum_overlapping_service_ns=max((r['service_ns']for r in hits),default='')))
        assert len([r for r in guest_packets if r['phase']=='fixed'])==256
        assert len([r for r in guest_packets if r['phase']=='recovery'])==(0 if arm=='native'else 128)
        peer=json.loads(text(command.parent/(arm+'-peer.json.gz')));assert not peer['errors']and peer['received']==peer['sent']==sum(int(r['packet_bytes'])for r in guest_packets)
        peers.append(dict(**key,packets=len(guest_packets),bytes_checked=peer['sent'],errors=len(peer['errors'])))
        buckets=defaultdict(list)
        for r in rows(base/'heartbeat.csv.gz'):
            hi=int(r['actual_ns']);lo=hi-int(r['gap_ns']);overlap=any(lo<int(w['end_ns'])and hi>int(w['begin_ns'])for w in loaded)
            buckets['overlaps-loaded-request'if overlap else'outside'].append(int(r['gap_ns']))
        for exposure,ds in buckets.items():heartbeats.append(dict(**key,exposure=exposure,samples=len(ds),median_ns=median(ds),p99_ns=percentile(ds,.99),maximum_ns=max(ds)))
    assert len(completed)==6 and len(images)==1
    for name,values in outputs.items():assert len(values)==1,(name,'native/compiled outputs differ')
    distributions=[]
    for group,arm,phase,case,exposure in sorted({(r['group'],r['arm'],r['phase'],r['case'],r['exposure'])for r in packets}):
        rs=[r for r in packets if (r['group'],r['arm'],r['phase'],r['case'],r['exposure'])==(group,arm,phase,case,exposure)]
        service=[r['service_ns']for r in rs];roundtrip=[int(r['duration_ns'])for r in rs];gaps=[r['preceding_gap_ns']for r in rs]
        distributions.append(dict(group=group,arm=arm,phase=phase,case=case,packet_bytes=rs[0]['packet_bytes'],exposure=exposure,packets=len(rs),service_median_ns=median(service),service_p99_ns=percentile(service,.99),service_max_ns=max(service),roundtrip_median_ns=median(roundtrip),roundtrip_p99_ns=percentile(roundtrip,.99),roundtrip_max_ns=max(roundtrip),gap_max_ns=max(gaps)))
    publication=[]
    for group,arm,category in sorted({(r['group'],r['arm'],kind(r))for r in requests if r['step'].startswith('loaded-switch-')}):
        ds=[int(r['duration_ns'])for r in requests if r['group']==group and r['arm']==arm and r['step'].startswith('loaded-switch-')and kind(r)==category]
        publication.append(dict(group=group,arm=arm,kind=category,requests=len(ds),median_ns=median(ds),p99_ns=percentile(ds,.99),maximum_ns=max(ds)))
    ratios=[]
    for group,name in sorted({(r['group'],r['workload'])for r in jobs}):
        rs=[r for r in jobs if (r['group'],r['workload'])==(group,name)];baseline=[int(r['duration_ns'])for r in rs if r['arm']=='native']
        for arm in ['retarget','unchanged']:
            ds=[int(r['duration_ns'])for r in rs if r['arm']==arm]
            ratios.append(dict(group=group,arm=arm,workload=name,native_samples=len(baseline),compiled_samples=len(ds),native_median_ns=median(baseline),compiled_median_ns=median(ds),compiled_over_native=median(ds)/median(baseline)))
    for category,suffix,data in [('switching','events',packets),('switching','distributions',distributions),('switching','requests',requests),('switching','request-io',request_io),('switching','summary',publication),('switching','heartbeat',heartbeats),('switching','cases',cases),('switching','loads',loads),('safety','completions',completed),('safety','checks',checks),('safety','admissions',admissions),('safety','peer',peers),('overhead','workloads',jobs),('overhead','ratios',ratios)]:write(HERE/category/('packet-'+suffix+'.csv'),data)
    print(json.dumps(dict(image_sha256=next(iter(images)),completions=completed,jobs=len(jobs),packets=len(packets),bytes_checked=sum(int(r['packet_bytes'])for r in packets),entry_checks=sum(r['entry_checks']for r in completed),concurrent_packets=sum(r['phase']=='concurrent'for r in packets),loaded_requests=len(request_io),requests_overlapping_packets=sum(r['overlapping_packets']>0 for r in request_io),publications=publication,concurrent_distributions=[r for r in distributions if r['phase']=='concurrent'],ratios=ratios,peers=peers),indent=2))


if __name__=='__main__':main()
