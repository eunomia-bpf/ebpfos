#!/usr/bin/env python3
"""Keep publication, body comparisons and actual export calls distinct."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path


def report(raw,destination):
    rows=[]
    def read(name):return gzip.decompress((raw/name).read_bytes()).decode()
    def add(check,value,unit,evidence):rows.append((check,value,unit,str(raw/evidence)))
    name='prepare/functions.json.gz'
    prepared=json.loads(read(name));assert len(prepared)==2
    for entry in prepared:
        add(entry['function'],entry['status'],'preparation_status',name)
        if entry['function']=='check_attach_modify_return':
            assert entry['reason']=='emit: missing_source_or_native_entry'
            add(entry['function'],entry['reason'],'refusal',name)
        else:assert entry['status']=='emitted'
    name='btf-lookup-command.json.gz';lookup=json.loads(read(name))
    assert lookup['rc']==0 and 'check_attach_modify_return matches=0' in lookup['stderr']
    add('check_attach_modify_return',0,'target_BTF_function_records',name)
    name='guest/native/launch.rc.gz';assert read(name).strip()=='13'
    add('first_native_oracle',13,'launch_rc_no_publication',name)
    root='guest-sleep/'
    name=root+'compiled/session-0/commands.jsonl.gz'
    replies=[json.loads(line)for line in read(name).splitlines()]
    assert len(replies)==10 and all(v['errno']==0 for v in replies)
    for index in (0,2,5,6,9):
        add(f'command_{index}_{replies[index]["op"]}',len(replies[index]['active']),
            'active_bindings',name)
    assert [len(replies[i]['active'])for i in (0,2,5,6,9)]==[2,3,0,3,0]
    published=replies[2]['functions'];assert len(published)==1
    assert published[0]['function']=='clocks_calc_mult_shift'and published[0]['applied']
    assert published[0]['stage']=='current_image_verified'
    add('new_names_published',1,'functions',name)
    name=root+'differential.json.gz';diffs=json.loads(read(name))
    assert len(diffs)==5 and all(v['equal']for v in diffs)
    add('separate_native_boot_differentials',len(diffs),'files',name)
    oracle=read(root+'native/clock.csv.gz')
    cases=list(csv.DictReader(io.StringIO(oracle)));assert len(cases)==2048
    assert sum(v['alias']=='1'for v in cases)==1024
    for phase in ('first','restored'):
        name=root+'compiled/clock-'+phase+'.csv.gz';assert read(name)==oracle
        add('clock-'+phase,len(cases),'direct_compiled_body_comparisons',name)
        add('clock-'+phase,1024,'aliased_output_cases',name)
        name=root+'compiled/hotplug-'+phase+'.csv.gz'
        assert read(name)==read(root+'native/hotplug.csv.gz')
        events=list(csv.DictReader(io.StringIO(read(name))));assert len(events)==8
        assert all(v['cpu_online']==v['sleeps']=='1'and v['errors']=='0'for v in events)
        add('hotplug-'+phase,len(events),'offline_online_and_sleep_cycles',name)
    name=root+'compiled/session-0/call-counts.csv.gz'
    calls=list(csv.DictReader(io.StringIO(read(name))))
    for function in ('__x64_sys_getuid','__x64_sys_geteuid','clocks_calc_mult_shift'):
        count=sum(int(v['calls'])for v in calls if v['function']==function)
        assert count==0 if function=='clocks_calc_mult_shift'else count==257
        add(function,count,'published_export_calls',name)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',type=Path,default=Path('results/rt-admission-batches-20261020-01'))
    parser.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    args=parser.parse_args();report(args.raw,args.out)
