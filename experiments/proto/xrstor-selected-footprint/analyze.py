#!/usr/bin/env python3
"""Audit the saved negative XRSTOR64 footprint result without changing its prediction."""
import argparse
from collections import Counter
import csv
import gzip
import itertools
import json
from pathlib import Path
import re
import statistics
import tarfile


def analyze(out):
    here=Path(__file__).resolve().parent
    rows=[r for r in csv.DictReader((here/'measurements.csv').open()) if r['run']==out.name]
    assert not [r for r in rows if r['record'] in ('build_notice','log_loss','log_truncation','recovery')]
    errors=[r for r in rows if r['record']=='error'];assert len(errors)==1 and 'RuntimeError' in errors[0]['error']
    assert Counter(r['record'] for r in rows)==dict(case=720,setup=2,result=2,notice=1,cpu=1,exit=1,error=1)
    assert [r['status'] for r in rows if r['record']=='exit']==['1']
    setups=[r for r in rows if r['record']=='setup'];assert len(setups)==2 and [r['invocation'] for r in setups]==['1','2']
    per_invocation={int(r['invocation']):{k:int(v) for k,v in r.items() if v and v.isdecimal()} for r in setups}
    expected=dict(online_cpus=4,layouts=3,variants=3,slots=5,trials=8,supported=1,enabled=1,xcr0=7,
                  enabled_size=832,avx_offset=576,avx_size=256,guard_unmapped=1,setup_errors=0)
    for setup in per_invocation.values():
        assert all(setup[k]==v for k,v in expected.items())
        assert setup['supported_mask']==7
        bases=[setup[k] for k in ('original_base','prepared_base','page_base')]
        assert len(set(bases))==3 and all(b%4096==0 for b in bases)
    masks,headers,offsets,copied=[0,1,2,4,7],[0,3,7],[0,3520,4096],[832,576,0]
    seeds=[0x1122334455667788,0x99aabbccddeeff00,0x5162738495a6b7c8,0xd9eafb0c1d2e3f40]
    others=[0x2132435465768798,0x89bacbdcedfe0f10,0x61728394a5b6c7d8,0xc9daebfc0d1e2f30]
    data=[{k:int(v) if v and re.fullmatch(r'-?\d+',v) else v for k,v in r.items()} for r in rows if r['record']=='case']
    assert len(data)==720;coverage=set()
    for r in data:
        layout,variant,slot,trial=(r[k] for k in ('layout','variant','slot','trial'))
        key=r['invocation'],layout,variant,slot,trial;assert key not in coverage;coverage.add(key)
        setup=per_invocation[r['invocation']]
        mask,header=masks[slot],headers[variant]
        predicted_fault=layout==2 or (layout==1 and bool(mask&header&4))
        # Measured result: selecting AVX faults on the shortened image even
        # when its header marks AVX absent. Preserve the module's failed prediction.
        fault=layout==2 or (layout==1 and bool(mask&4))
        assert r['mask']==mask and r['prepared_header']==header and r['offset']==offsets[layout] and r['copied']==copied[layout]
        assert r['original_header']==6
        assert r['ax_input']==mask and r['dx_input']==r['dx_after']==0
        assert r['address']==r['address_after']==setup['page_base']+offsets[layout]
        assert r['fault']==fault and r['ax_after']==(14 if fault else mask)
        assert r['cr4_before']==r['cr4_after'] and r['cr4_before']&(1<<18)
        assert r['xcr0_before']==r['xcr0_after']==7
        assert r['armed']==r['returned'] and not r['armed']&512
        assert r['task_cpu']==r['cpu']==r['cpu_after']==1
        assert r['task_pc']==r['pc']==r['pc_after']==513
        assert r['hard']==r['hard_after']==r['irq_disabled']==r['irq_after']==r['pf_disabled']==r['pf_after']==r['usable']==r['usable_after']==0
        assert r['window_irq']==1
        assert r['mxcsr_before']==r['mxcsr_restored']==r['caller_mxcsr']==0x1f80
        for i in range(4):
            pattern,replacement=seeds[i]^(trial<<48),others[i]^(trial<<48)
            bit=2 if i<2 else 4
            assert r[f'pattern{i}']==r[f'before{i}']==r[f'restored{i}']==r[f'caller{i}']==pattern
            assert r[f'replacement{i}']==replacement
            if not fault:assert r[f'after{i}']==(pattern if not mask&bit else replacement if header&bit else 0)
        if not fault:assert r['mxcsr_after']==(0x3f80 if mask&6 else 0x1f80)
        if fault:
            assert all(r[f'after{i}']==r[f'pattern{i}'] for i in range(4)) and r['mxcsr_after']==0x1f80
        assert r['value_errors']==int(fault!=predicted_fault)
        for k in ('flag_errors','context_errors','memory_changed'):assert r[k]==0
    assert coverage==set(itertools.product((1,2),range(3),range(3),range(5),range(8)))
    totals=dict(cases=720,pf_cases=sum(r['fault'] for r in data),successes=sum(not r['fault'] for r in data),failures=sum(bool(r['value_errors']) for r in data))
    assert totals==dict(cases=720,pf_cases=336,successes=384,failures=64)
    results=[r for r in rows if r['record']=='result'];assert len(results)==2
    assert [r['invocation'] for r in results]==['1','2']
    for result in results:
        assert all(int(result[k])==v for k,v in dict(cases=360,pf_cases=168,successes=192,failures=32).items())
    with tarfile.open(out/'guest-logs.tar.gz') as archive:raw=archive.extractfile('kernel.log').read().decode()
    console=gzip.decompress((out/'linux-console.log.gz').read_bytes()).decode()
    assert re.findall(r'^PX3_EXIT=(\d+)',console,re.M)==['1']
    assert 'RuntimeError: guest failed; see linux-console.log.gz' in gzip.decompress((out/'run-failure.log.gz').read_bytes()).decode()
    notices=[r for r in rows if r['record']=='notice']
    assert notices[0]['notice']=='clocksource: Watchdog remote CPU 1 read timed out' and notices[0]['invocation']=='0'
    assert notices[0]['notice'] in raw
    semantic=[r for r in rows if r['record'] in ('setup','case','result')]
    matches=list(re.finditer(r'PX3_RESTORE_SPAN_(SETUP|CASE|STATE|BEFORE|AFTER|TAIL|CHECK|RESULT) (.*)',raw))
    assert len(matches)==4324
    cursor,preceding,parts=0,None,Counter()
    for match in matches:
        if match[1] in ('STATE','BEFORE','AFTER','TAIL','CHECK'):
            assert preceding is not None;row=preceding;parts[match[1]]+=1
        else:
            row=semantic[cursor];cursor+=1;assert match[1].lower()==row['record']
            if match[1]=='CASE':preceding=row
        for k,v in re.findall(r'(\w+)=([\w.-]+)',match[2]):assert row[k]==v
    assert cursor==724 and all(parts[k]==720 for k in ('STATE','BEFORE','AFTER','TAIL','CHECK'))
    files=list(out.glob('*.gz'))
    for path in files:gzip.decompress(path.read_bytes())
    summary=dict(run=out.name,totals=totals,csv_rows=len(rows),csv_bytes=(here/'measurements.csv').stat().st_size,
        raw_records=len(matches),maximum_message_characters=max(len(m[0]) for m in matches),gzip_files_checked=len(files),setups=per_invocation,
        pc_counts=dict(Counter(r['pc'] for r in data)),cr4_values=sorted({r['cr4_before'] for r in data}),
        original_headers=sorted({r['original_header'] for r in data}),
        fault_ymm_unchanged=sum(r['fault'] and all(r[f'after{i}']==r[f'pattern{i}'] for i in range(4)) for r in data),
        fault_mxcsr_values=sorted({r['mxcsr_after'] for r in data if r['fault']}),
        prediction_failures=sum(bool(r['value_errors']) for r in data),
        errors=[r['error'] for r in errors],
        notices=[r['notice'] for r in rows if r['record']=='notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:','BUG:','clocksource: Watchdog'))],groups={})
    for layout,variant,slot in itertools.product(range(3),range(3),range(5)):
        selected=[r for r in data if (r['layout'],r['variant'],r['slot'])==(layout,variant,slot)]
        times=[r['elapsed_ns'] for r in selected]
        outcomes={}
        for half,indexes in [('low',range(2)),('high',range(2,4))]:
            counts=Counter()
            for r in selected:
                after=[r[f'after{i}'] for i in indexes]
                state='original' if after==[r[f'pattern{i}'] for i in indexes] else 'replacement' if after==[r[f'replacement{i}'] for i in indexes] else 'zero' if after==[0,0] else 'other'
                counts[state]+=1
            outcomes[half]=dict(counts)
        summary['groups'][f'layout{layout}_variant{variant}_slot{slot}']=dict(cases=len(selected),faults=sum(r['fault'] for r in selected),
            outcomes=outcomes,mxcsr_values=sorted({r['mxcsr_after'] for r in selected}),
            operation_ns=dict(median=statistics.median(times),minimum=min(times),maximum=max(times)))
    summary['timings']={}
    for label,selected in [('success',[r for r in data if not r['fault']]),('page_fault',[r for r in data if r['fault']])]:
        times=[r['elapsed_ns'] for r in selected]
        summary['timings'][label]=dict(cases=len(selected),median=statistics.median(times),minimum=min(times),maximum=max(times))
    encoded=(json.dumps(summary,indent=2)+'\n').encode()
    (out/'audit-summary.json.gz').write_bytes(gzip.compress(encoded));print(encoded.decode(),end='')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    analyze(parser.parse_args().out.resolve())
