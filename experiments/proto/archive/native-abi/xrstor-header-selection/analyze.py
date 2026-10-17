#!/usr/bin/env python3
"""Audit XRSTOR64 header checks, register effects and restoration from raw."""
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
    assert not [r for r in rows if r['record'] in ('error','build_notice','log_loss','log_truncation','recovery')]
    assert [r['status'] for r in rows if r['record']=='exit']==['0']
    setups=[r for r in rows if r['record']=='setup'];assert len(setups)==1
    setup={k:int(v) for k,v in setups[0].items() if v and v.isdecimal()}
    expected=dict(online_cpus=4,dirty_modes=2,variants=8,slots=7,trials=8,supported=1,enabled=1,xcr0=7,setup_errors=0)
    assert all(setup[k]==v for k,v in expected.items())
    assert setup['enabled_size']<=4096 and setup['supported_mask']&7==7 and not setup['supported_mask']&(1<<63)
    assert setup['original_base']%4096==setup['test_base']%4096==0 and setup['original_base']!=setup['test_base']
    masks=[0,1,2,4,3,7,0x8000000000000007]
    data=[{k:int(v) if v and re.fullmatch(r'-?\d+',v) else v for k,v in r.items()} for r in rows if r['record']=='case']
    assert len(data)==896;coverage=set()
    for r in data:
        dirty,variant,slot,trial=(r[k] for k in ('dirty','variant','slot','trial'))
        key=dirty,variant,slot,trial;assert key not in coverage and r['invocation']==1;coverage.add(key)
        mask=masks[slot]
        header=0 if variant in (1,7) else 0x8000000000000007 if variant==2 else 15 if variant==5 else 7
        comp=1 if variant==3 else 0;reserved=1 if variant==4 else 0
        mxcsr=0x80003f80 if variant>=6 else 0x3f80
        fault=2<=variant<=5 or (variant>=6 and bool(mask&6))
        ax,dx=mask&0xffffffff,mask>>32
        if dirty:ax|=0xdecafbad00000000;dx|=0x8765432100000000
        assert r['mask']==mask and r['header']==header and r['comp']==comp and r['reserved']==reserved and r['mxcsr']==mxcsr
        assert r['original_header']&~7==0 and r['original_header']&2
        assert r['ax_input']==ax and r['dx_input']==r['dx_after']==dx
        assert r['address']==r['address_after']==setup['test_base']
        assert r['fault']==fault and r['ax_after']==(13 if fault else ax)
        assert r['cr4_before']==r['cr4_after'] and r['cr4_before']&(1<<18)
        assert r['xcr0_before']==r['xcr0_after']==7
        assert r['armed']==r['returned'] and not r['armed']&512
        assert r['task_cpu']==r['cpu']==r['cpu_after']==1
        assert r['task_pc']==r['pc']==r['pc_after']==513
        assert r['hard']==r['hard_after']==r['irq_disabled']==r['irq_after']==r['pf_disabled']==r['pf_after']==r['usable']==r['usable_after']==0
        assert r['window_irq']==1
        assert r['mxcsr_before']==r['mxcsr_restored']==r['caller_mxcsr']==0x1f80
        for word,(pattern,replacement) in enumerate([(0x1122334455667788,0x2132435465768798),(0x99aabbccddeeff00,0x89bacbdcedfe0f10)]):
            pattern^=trial<<48;replacement^=trial<<48
            assert r[f'pattern{word}']==r[f'xmm_before{word}']==r[f'xmm_restored{word}']==r[f'caller_after{word}']==pattern
            assert r[f'replacement{word}']==replacement
            if not fault:assert r[f'xmm_after{word}']==(pattern if not mask&2 else replacement if header&2 else 0)
        if not fault:assert r['mxcsr_after']==(mxcsr if mask&6 else 0x1f80)
        after=[r['xmm_after0'],r['xmm_after1']]
        outcome=0 if after==[r['pattern0'],r['pattern1']] else 1 if after==[r['replacement0'],r['replacement1']] else 2 if after==[0,0] else 3
        assert r['outcome']==outcome
        for k in ('value_errors','flag_errors','context_errors','memory_changed'):assert r[k]==0
    assert coverage==set(itertools.product(range(2),range(8),range(7),range(8)))
    totals=dict(cases=896,gp_cases=sum(r['fault'] for r in data),successes=sum(not r['fault'] for r in data),failures=0)
    results=[r for r in rows if r['record']=='result'];assert len(results)==1
    assert all(int(results[0][k])==v for k,v in totals.items())
    with tarfile.open(out/'guest-logs.tar.gz') as archive:raw=archive.extractfile('kernel.log').read().decode()
    semantic=[r for r in rows if r['record'] in ('setup','case','result')]
    matches=list(re.finditer(r'PX3_XRSTOR_(SETUP|CASE|STATE|IMAGE|WORDS|TAIL|RESULT) (.*)',raw))
    assert len(matches)==4482
    cursor,preceding,parts=0,None,Counter()
    for match in matches:
        if match[1] in ('STATE','IMAGE','WORDS','TAIL'):
            assert preceding is not None;row=preceding;parts[match[1]]+=1
        else:
            row=semantic[cursor];cursor+=1;assert match[1].lower()==row['record']
            if match[1]=='CASE':preceding=row
        for k,v in re.findall(r'(\w+)=([\w.-]+)',match[2]):assert row[k]==v
    assert cursor==898 and all(parts[k]==896 for k in ('STATE','IMAGE','WORDS','TAIL'))
    pairs={(r['variant'],r['slot'],r['trial']):r for r in data if not r['dirty']}
    for r in data:
        if r['dirty']:
            other=pairs[r['variant'],r['slot'],r['trial']]
            for k in ('fault','outcome','xmm_after0','xmm_after1','mxcsr_after','original_header'):assert r[k]==other[k]
        if r['slot']==6:
            other=next(t for t in data if (t['dirty'],t['variant'],t['slot'],t['trial'])==(r['dirty'],r['variant'],5,r['trial']))
            for k in ('fault','outcome','xmm_after0','xmm_after1','mxcsr_after'):assert r[k]==other[k]
    files=list(out.glob('*.gz'))
    for path in files:gzip.decompress(path.read_bytes())
    summary=dict(run=out.name,totals=totals,csv_rows=len(rows),csv_bytes=(here/'measurements.csv').stat().st_size,
        raw_records=len(matches),maximum_message_characters=max(len(m[0]) for m in matches),gzip_files_checked=len(files),setup=setup,
        pc_counts=dict(Counter(r['pc'] for r in data)),cr4_values=sorted({r['cr4_before'] for r in data}),
        original_headers=sorted({r['original_header'] for r in data}),
        fault_outcomes=dict(Counter(r['outcome'] for r in data if r['fault'])),
        fault_mxcsr_values=sorted({r['mxcsr_after'] for r in data if r['fault']}),
        zero_mask_faults=sum(r['fault'] and not r['mask'] for r in data),
        notices=[r['notice'] for r in rows if r['record']=='notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:','BUG:','clocksource: Watchdog'))],groups={})
    for variant,slot in itertools.product(range(8),range(7)):
        selected=[r for r in data if (r['variant'],r['slot'])==(variant,slot)]
        times=[r['elapsed_ns'] for r in selected]
        summary['groups'][f'variant{variant}_slot{slot}']=dict(cases=len(selected),faults=sum(r['fault'] for r in selected),
            outcomes=dict(Counter(r['outcome'] for r in selected)),mxcsr_values=sorted({r['mxcsr_after'] for r in selected}),
            operation_ns=dict(median=statistics.median(times),minimum=min(times),maximum=max(times)))
    encoded=(json.dumps(summary,indent=2)+'\n').encode()
    (out/'audit-summary.json.gz').write_bytes(gzip.compress(encoded));print(encoded.decode(),end='')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    analyze(parser.parse_args().out.resolve())
