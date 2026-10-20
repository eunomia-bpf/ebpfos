#!/usr/bin/env python3
"""Extract task-storage calls and distinguish unavailable entry controls."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path


def report(raw,destination):
    rows=[]
    def read(name):return gzip.decompress((raw/name).read_bytes()).decode()
    def table(name):return list(csv.DictReader(io.StringIO(read(name))))
    def add(check,value,unit,evidence):rows.append((check,value,unit,str(raw/evidence)))
    name='prepare-extended/functions.json.gz';prepared=json.loads(read(name));assert len(prepared)==4
    expected={'regex_match_front':'native-entry: no_entry_trace_site',
              'regex_match_end':'native-entry: no_entry_trace_site',
              'sane_fdtable_size':'emit: missing_source_or_native_entry'}
    for v in prepared:
        add(v['function'],v['status'],'preparation_status',name)
        if v['function']in expected:
            assert v['reason']==expected[v['function']]
            add(v['function'],v['reason'],'refusal_before_verification',name)
        else:assert v['function']=='bpf_local_storage_map_check_btf'and v['status']=='emitted'
    root='guest/';name=root+'compiled/session-0/commands.jsonl.gz'
    replies=[json.loads(line)for line in read(name).splitlines()]
    assert len(replies)==12 and all(v['errno']==0 for v in replies)
    assert [len(replies[i]['active'])for i in (0,2,6,7,11)]==[2,3,0,3,0]
    for i in (0,2,6,7,11):add('command_'+str(i)+'_'+replies[i]['op'],len(replies[i]['active']),'active_bindings',name)
    functions=replies[2]['functions'];assert len(functions)==1
    assert functions[0]['function']=='bpf_local_storage_map_check_btf'
    assert functions[0]['applied']and functions[0]['stage']=='current_image_verified'
    add('new_names_published',1,'functions',name)
    for i in (1,3,4,5,8,9,10):assert replies[i]['children_drained']and replies[i]['differential']['equal']
    name=root+'differential.json.gz';diffs=json.loads(read(name))
    assert len(diffs)==7 and all(v['equal']for v in diffs)
    add('separate_native_boot_differentials',7,'files',name)
    storage=read(root+'native/maps.csv.gz');cases=table(root+'native/maps.csv.gz')
    assert len(cases)==32
    for i,v in enumerate(cases):
        assert int(v['index'])==i and int(v['value'])==1000+i
        assert all(v[k]=='1'for k in ('rejected_key','duplicate_rejected','deleted','missing_rejected'))
    filters=read(root+'native/filters.csv.gz');controls=table(root+'native/filters.csv.gz')
    assert len(controls)==24 and all(v['errors']=='0'and v['observed']==v['expected']for v in controls)
    for phase in ('first','restored'):
        name=root+'compiled/'+phase+'.csv.gz';assert read(name)==storage
        add(phase,32,'task_storage_state_cases',name)
        add(phase,96,'expected_key_duplicate_missing_refusals',name)
        name=root+'compiled/filters-'+phase+'.csv.gz';assert read(name)==filters
        add(phase,24,'native_trace_filter_controls',name)
    name=root+'compiled/session-0/sample-attachments.csv.gz'
    assert len(table(name))==3 and all(v['rc']=='0'for v in table(name))
    name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
    for function,expected in [('bpf_local_storage_map_check_btf',128),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
        count=sum(int(v['calls'])for v in counts if v['function']==function);assert count==expected
        add(function,count,'observed_published_entry_calls',name)
    name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
    assert all(v['transport_rc']==v['result']=='0'for v in journal)
    assert len([v for v in journal if v['step'].startswith('close-')])==3
    add('closed_component_descriptors',3,'descriptors',name)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,default=Path('results/rt-filter-batches-20261020-01'))
    p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    a=p.parse_args();report(a.raw,a.out)
