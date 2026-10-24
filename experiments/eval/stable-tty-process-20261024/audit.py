#!/usr/bin/env python3
"""Independent readback of the first stable-TTY intake and refused trial."""
from pathlib import Path
import argparse
import csv
import gzip
import io
import json

ROOT=Path(__file__).resolve().parents[3]
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def audit(report):
    raw=ROOT/'results';intake=[raw/f'wk-stable-tty-intake-20261024-0{i}'for i in range(1,5)]
    process=raw/'wk-stable-tty-process-20261024-01';native=raw/'wk-stable-tty-process-native-20261024-03'
    rows=list(csv.DictReader(report.open()))
    before=gzip.decompress((intake[2]/'before.c.gz').read_bytes());fixed=gzip.decompress((intake[2]/'fixed.c.gz').read_bytes())
    clear=b'\ttermios->c_cflag &= ~(CBAUD << IBSHIFT);\n'
    assert fixed.replace(clear,b'',1)==before and fixed.count(clear)==1
    assert b'+\ttermios->c_cflag &= ~(CBAUD << IBSHIFT);'in gzip.decompress((intake[2]/'stable.patch.gz').read_bytes())
    verified=read(intake[2]/'pipeline/verified.json.gz');assert len(verified)==2 and len({x['elf_sha256']for x in verified})==2
    for x in verified:
        v=x['verdict'];assert v['rc']==0 and v['admitted']and v['load_verification']=='admitted'and not v['verifier_log_full']
        row=next(r for r in rows if r['kind']=='body'and r['version']==x['version']);assert row['value']=='1'and row['detail']=='instruction slots='+str(v['load_instructions'])
    for x in read(intake[3]/'pipeline/prepared.json.gz'):
        assert x['status']=='emitted';assert next(r for r in rows if r['kind']=='entry'and r['version']==x['version'])['value']=='1'
    commands=[json.loads(l)for l in gzip.decompress((process/'guests/compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
    links=[x for x in commands if x['op']=='link'];assert len(links)==2
    publication=[r for r in rows if r['kind']=='publication'];assert len(publication)==2
    for x,row in zip(links,publication):
        entry=x['functions'][0];assert not entry['applied']and entry['errno']==-2 and entry['reason']=='task_entry_unavailable'
        assert row['value']==str(entry['errno'])and row['stage']==entry['stage']and row['detail']==entry['reason']and row['owner']=='V'
    actual=[]
    for group in ['old','fixed']:
        source=list(csv.DictReader(io.StringIO(gzip.decompress((native/'native'/(group+'.csv.gz')).read_bytes()).decode())))
        saved=[r for r in rows if r['kind']=='native_case'and r['version']==group];assert len(source)==len(saved)==9
        for x,row in zip(source,saved):
            assert x['mismatches']==x['syscall_errors']=='0'and x['repeats']=='1'and x['observed_input']==x['requested_output']
            for field in ['repeats','syscall_errors','observed_input','observed_ispeed','observed_ospeed','wall_ns','cpu_ns']:assert row[field]==x[field]
            assert row['value']==x['mismatches'];assert int(x['cpu_ns'])%1000==0
            actual.append(x)
    assert sum(int(x['repeats'])for x in actual)==18 and read(native/'runner-exit.json.gz')['returncode']==0
    guests=[r for r in rows if r['kind']=='guest'];assert len(guests)==6
    for row in guests:
        p=ROOT/row['source'];data=gzip.decompress(p.read_bytes());assert row['value']==str(int(b'WK_COMPLETE'in data or b'RT_COMPONENT_COMPLETE'in data))
        meta=json.loads(data.splitlines()[0])if p.name.endswith('.serial.gz')else read(p.with_name(p.name.replace('-serial.log.gz','-command.json.gz')))
        assert '-enable-kvm'in meta['argv']
    assert sum(int(r['value'])for r in guests)==5
    for metric,value in [('KVM_attempts',6),('process_versions_installed',0),('new_call_prices',0),('new_agent_decisions',0),('new_credit_ns',0),('livepatch_measured',0)]:assert next(r for r in rows if r['kind']=='scope'and r['metric']==metric)['value']==str(value)
    assert read(intake[1]/'git-controls.json.gz')==dict(returncode=0,controls=15)
    assert next(r for r in rows if r['kind']=='host_control')['value']=='15'
    for row in rows:
        if row['kind']=='runner':assert row['value']==str(read(ROOT/row['source']/'runner-exit.json.gz')['returncode'])
    assert report.stat().st_size<=1_000_000
    print(dict(body_admissions=2,entries_emitted=2,task_links=0,native_pairs=18,KVM_attempts=6,host_Git_controls=15))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();audit(a.report)
