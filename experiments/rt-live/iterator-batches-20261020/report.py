#!/usr/bin/env python3
"""Extract actual iterator entry calls and keep the pointer-return refusal."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path


def report(raw, destination):
    rows=[]
    def read(name):
        return gzip.decompress((raw/name).read_bytes()).decode()
    def add(check,value,unit,evidence):
        rows.append((check,value,unit,str(raw/evidence)))
    name='prepare/functions.json.gz'
    prepared=json.loads(read(name))
    assert len(prepared)==3
    for entry in prepared:
        add(entry['function'],entry['status'],'preparation_status',name)
        if entry['function']=='bpf_iter_num_next':
            assert entry['reason']=='native-entry: replacement_result_not_scalar_or_void'
            add(entry['function'],entry['reason'],'refusal',name)
        else:
            assert entry['status']=='emitted'
    name='guest/compiled/session-0/commands.jsonl.gz'
    replies=[json.loads(line)for line in read(name).splitlines()]
    assert len(replies)==7 and all(v['errno']==0 for v in replies)
    for index in (0,1,3,4,6):
        add(f'command_{index}_{replies[index]["op"]}',len(replies[index]['active']),
            'active_bindings',name)
    assert [len(replies[i]['active'])for i in (0,1,3,4,6)]==[1,2,0,2,0]
    name='guest/differential.json.gz'
    diffs=json.loads(read(name));assert len(diffs)==2 and all(v['equal']for v in diffs)
    add('separate_native_boot_differentials',len(diffs),'files',name)
    oracle=read('guest/native/iterator.csv.gz')
    cases=list(csv.DictReader(io.StringIO(oracle)))
    assert len(cases)==4608
    for filename in ('first.csv','restored.csv'):
        name='guest/compiled/'+filename+'.gz';assert read(name)==oracle
        add(filename,len(cases),'matching_iterator_cases',name)
    add('invalid_range_cases',sum(v['result']=='-22'for v in cases),'cases_per_execution',
        'guest/native/iterator.csv.gz')
    add('oversized_range_cases',sum(v['result']=='-7'for v in cases),'cases_per_execution',
        'guest/native/iterator.csv.gz')
    name='guest/compiled/session-0/call-counts.csv.gz'
    counts=list(csv.DictReader(io.StringIO(read(name))))
    for function in ('bpf_iter_num_new','bpf_iter_num_destroy'):
        calls=sum(int(v['calls'])for v in counts if v['function']==function)
        assert calls==2*len(cases)
        add(function,calls,'published_entry_calls',name)
    add('new_published_names',0,'functions','prepare/functions.json.gz')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',type=Path,default=Path('results/rt-iterator-batches-20261020-01'))
    parser.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    args=parser.parse_args();report(args.raw,args.out)
