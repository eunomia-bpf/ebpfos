#!/usr/bin/env python3
"""Extract native checks and paired direct-call continuation timing."""
import argparse
import csv
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import median
QUANTA=[0,1,4,16,40]

def extract(out,csv_dir):
    text=gzip.decompress((out/'measurements.txt.gz').read_bytes()).decode()
    checks,samples=[],[]
    for line in text.splitlines():
        if not line.startswith(('check ','sample ')):continue
        row={k:int(v) for k,v in (part.split('=',1) for part in line.split()[1:])}
        assert row['matched']==1
        (checks if line.startswith('check ') else samples).append(row)
    key=lambda r:tuple(r[k] for k in ['cohort','distribution','pattern','records','quantum'])
    assert len(checks)==20480 and len({key(r) for r in checks})==20480
    assert {key(r) for r in checks}=={(c,d,p,n,q) for c in range(2) for d in range(2) for p in range(4) for n in range(256) for q in QUANTA}
    assert len(samples)==5040
    boundary_count=16*sum((n+q-1)//q for n in range(256) for q in QUANTA[1:])
    summary=re.search(r'correct=1 checks=(\d+) boundary_checks=(\d+) timing_samples=(\d+) repetitions=(\d+) trials=(\d+) continuation_bytes=(\d+)',text)
    assert summary and tuple(map(int,summary.groups()))==(20480,boundary_count,5040,128,21,24)
    serial=gzip.decompress((out/'kvm-serial.txt.gz').read_bytes()).decode()
    groups=defaultdict(list);pairs=defaultdict(dict)
    for row in samples:
        assert row['repetitions']==128 and row['enabled']==row['running'] and row['empty_enabled']==row['empty_running']
        assert row['cycles']>row['empty_cycles']
        groups[key(row)].append(row);pairs[key(row)[:-1]+(row['trial'],)][row['quantum']]=row
    assert len(groups)==240 and all(len(v)==21 for v in groups.values())
    timings=[]
    for (c,d,p,n,q),rows in sorted(groups.items()):
        def quartile(values):
            values=sorted(values);return (values[10],values[5],values[15])
        cycles,cy25,cy75=quartile([(r['cycles']-r['empty_cycles'])/128 for r in rows])
        ticks,ts25,ts75=quartile([(r['ticks']-r['empty_ticks'])/128 for r in rows])
        differences=[(r['cycles']-pairs[(c,d,p,n,r['trial'])][0]['cycles'])/128 for r in rows]
        dm,d25,d75=quartile(differences)
        calls=(n+q-1)//q if q else 1
        timings.append(dict(cohort=c,distribution=d,pattern=p,records=n,quantum=q,entry_calls=calls,samples=21,
            cycles_median=cycles,cycles_q25=cy25,cycles_q75=cy75,tsc_ticks_median=ticks,
            paired_extra_cycles_median=dm,paired_extra_cycles_q25=d25,paired_extra_cycles_q75=d75))
    overview=[]
    for c in range(2):
        for q in QUANTA[1:]:
            values=[r for r in timings if r['cohort']==c and r['quantum']==q]
            overview.append(dict(cohort=c,quantum=q,workloads=len(values),
                median_workload_extra_cycles=median(r['paired_extra_cycles_median'] for r in values),
                min_workload_extra_cycles=min(r['paired_extra_cycles_median'] for r in values),
                max_workload_extra_cycles=max(r['paired_extra_cycles_median'] for r in values)))
    symbols=gzip.decompress((out/'native-symbols.gz').read_bytes()).decode();code=[]
    for line in symbols.splitlines():
        parts=line.split()
        if len(parts)!=4 or not re.fullmatch(r'(record|run_full|(?:step|run_step)(?:1|4|16|40)|rec[0-7])',parts[3]):continue
        name=parts[3];dump=gzip.decompress((out/('native-'+name+'.gz')).read_bytes()).decode()
        instructions=[]
        for line in dump.splitlines():
            match=re.match(r'^[ \t]*[0-9a-f]+:[ \t]+(?:[0-9a-f]{2}[ \t]+)+[ \t]*([a-z][a-z0-9]*)[ \t]*(.*)$',line)
            if match:instructions.append(match.groups())
        code.append(dict(name=name,address=int(parts[0]),bytes=int(parts[1]),
            direct_calls=sum(op.startswith('call') and not arg.startswith('*') for op,arg in instructions),
            indirect_calls=sum(op.startswith('call') and arg.startswith('*') for op,arg in instructions),
            direct_call_targets=';'.join(re.findall(r'\bcall\s+[0-9a-f]+ <([^>]+)>',dump))))
    assert len(code)==18
    execution=[dict(kvm_runs=1,native_checks=len(checks),boundary_checks=boundary_count,timing_samples=len(samples),
        repetitions=128,trials=21,continuation_bytes=24,quanta='0;1;4;16;40',timed_counts='44;128;255',
        counter='PERF_COUNT_HW_CPU_CYCLES user-only; pinned guest CPU 0',
        guest=re.findall(r'Linux \([^)]*\) [^\r\n]+',serial)[0],
        bpf_loads=0,whole_image_batches=0)]
    attempts=[]
    stems=['first-kvm-serial.txt','kvm-serial.txt'] if (out/'first-kvm-serial.txt.gz').exists() else ['kvm-serial.txt']
    for ordinal,stem in enumerate(stems,1):
        raw=gzip.decompress((out/(stem+'.gz')).read_bytes()).decode()
        header=json.loads(raw.splitlines()[0]);successful='PROTO_RC=0' in raw and 'PROTO_COMPLETE' in raw
        attempts.append(dict(attempt=ordinal,raw=stem+'.gz',qemu_rc=header['qemu_rc'],
            reached_userspace=int('Linux (none)' in raw),benchmark_complete=int(successful),
            initialization_error='Requested init /init failed (error -13)' if not successful else '',
            executable_rebuilt=0))
    if len(attempts)==2:assert attempts[0]['reached_userspace']==attempts[0]['benchmark_complete']==0
    assert attempts[-1]['reached_userspace']==attempts[-1]['benchmark_complete']==1
    execution[0]['kvm_runs']=len(attempts);execution[0]['completed_measurement_runs']=1
    result=dict(execution=execution,attempts=attempts,overview=overview,timings=timings)
    (out/'results.json.gz').write_bytes(gzip.compress(json.dumps(result,indent=2).encode()))
    if csv_dir:
        # Native checks are summarized per workload; full per-count values stay compressed in raw.
        check_rows=[]
        for c in range(2):
            for d in range(2):
                for p in range(4):
                    for q in QUANTA:
                        values=[r for r in checks if key(r)[:3]==(c,d,p) and r['quantum']==q]
                        check_rows.append(dict(cohort=c,distribution=d,pattern=p,quantum=q,count_min=0,count_max=255,checks=len(values),matched=sum(r['matched'] for r in values)))
        for filename,rows in [('checks.csv',check_rows),('samples.csv',samples),('timings.csv',timings),('overview.csv',overview),('code.csv',code),('execution.csv',execution),('attempts.csv',attempts)]:
            with (csv_dir/filename).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        total=sum(f.stat().st_size for f in csv_dir.glob('*.csv'));assert total<=1000000
        print(json.dumps(dict(csv_bytes=total,execution=execution,overview=overview)))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True)
    args=parser.parse_args();extract(args.out.resolve(),args.csv_dir)
