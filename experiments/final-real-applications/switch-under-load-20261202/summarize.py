"""Read all exported client records and the existing standalone M10 checker."""
import argparse
from array import array
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))


def read(folder, name):
    path = folder / (name + '.gz')
    return gzip.decompress(path.read_bytes()).decode() if path.exists() else ''


def value(folder, name):
    text = read(folder, name)
    return json.loads(text) if text.strip() else None


def jsonl(folder, name):
    return [json.loads(line) for line in read(folder, name).splitlines() if line.strip()]


def lines(path):
    # The KVM collector gzip-wraps even a client file already ending in .gz.
    with gzip.open(path, 'rb') as outer:
        if str(path).endswith('.gz.gz'):
            with gzip.GzipFile(fileobj=outer, mode='rb') as inner, io.TextIOWrapper(inner) as text:
                yield from text
        else:
            with io.TextIOWrapper(outer) as text:
                yield from text


def table(path, rows, fields):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def percentiles(samples):
    ordered = sorted(samples)
    return {label:ordered[max(0, math.ceil(p*len(ordered)/100)-1)] / 1e6 if ordered else None
            for label,p in [('p50_ms',50),('p95_ms',95),('p99_ms',99),('p999_ms',99.9)]}


def service(task):
    image, name, raw_string, out_string, cfg = task
    raw, out = Path(raw_string), Path(out_string)
    schedule = value(raw, 'start.json')
    if schedule is None:
        return dict(image=image, service=name, records=0, measured_requests=None, missing_schedule=True)
    start, end = schedule['start_ns'], schedule['end_ns']
    transitions = jsonl(raw, 'transitions.jsonl')
    pad = cfg['switch_window_ms'] * 1_000_000
    starts = [row['begin_ns']-pad for row in transitions]
    ends = [row['end_ns']+pad for row in transitions]
    bins = [array('Q') for _ in range(math.ceil((end-start)/100_000_000))]
    bin_requests = [0]*len(bins)
    bin_errors = [0]*len(bins)
    window_samples = [array('Q') for _ in transitions]
    window_requests = [0]*len(transitions)
    window_errors = [0]*len(transitions)
    pools = {'near':array('Q'), 'away':array('Q')}
    pool_counts = {'near':0, 'away':0}
    pool_errors = {'near':0, 'away':0}
    counts = dict(records=0, malformed_rows=0, latency_missing_rows=0, before_start=0, after_end=0, measured_errors=0)
    clocks = jsonl(raw, 'clock.jsonl')
    clocks.sort(key=lambda row:row['wall_ns'])
    walls = [row['wall_ns'] for row in clocks]
    offsets = [(row['monotonic_before_ns']+row['monotonic_after_ns'])//2-row['wall_ns'] for row in clocks]

    def monotonic(wall):
        index = bisect_right(walls, wall)-1
        if index < 0:
            return wall+offsets[0]
        if index+1 >= len(walls) or walls[index+1] == walls[index]:
            return wall+offsets[index]
        fraction = (wall-walls[index])/(walls[index+1]-walls[index])
        return wall+round(offsets[index]+fraction*(offsets[index+1]-offsets[index]))

    paths = sorted(raw.glob('switchpause-pgbench.*.gz.gz')) if name == 'database' else [raw/(name+'.requests.csv.gz.gz')]
    paths = [path for path in paths if path.exists()]
    for path in paths:
        for line in lines(path):
            if line.startswith('completion_ns,'):
                continue
            counts['records'] += 1
            try:
                if name == 'database':
                    columns = line.split()
                    complete = monotonic(int(columns[4])*1_000_000_000+int(columns[5])*1000)
                    try:
                        latency = int(columns[2])*1000
                        error = latency < 0
                        if latency < 0: latency = None
                    except ValueError:
                        latency, error = None, True
                else:
                    complete, latency, status = map(int,line.strip().split(','))
                    error = status >= 400 if name == 'nginx' else status != 0
                if latency is None:
                    counts['latency_missing_rows'] += 1
            except (ValueError, IndexError):
                counts['malformed_rows'] += 1
                continue
            if complete < start:
                counts['before_start'] += 1
                continue
            if complete >= end:
                counts['after_end'] += 1
                continue
            bucket = (complete-start)//100_000_000
            bin_requests[bucket] += 1
            bin_errors[bucket] += bool(error)
            if latency is not None: bins[bucket].append(latency)
            counts['measured_errors'] += bool(error)
            # Per-switch windows may overlap; their pooled classification is
            # a union, while every per-switch denominator is retained.
            index = bisect_right(starts, complete)-1
            near = False
            while index >= 0 and complete <= ends[index]:
                near = True
                window_requests[index] += 1
                window_errors[index] += bool(error)
                if latency is not None: window_samples[index].append(latency)
                index -= 1
            pool = 'near' if near else 'away'
            pool_counts[pool] += 1
            pool_errors[pool] += bool(error)
            if latency is not None: pools[pool].append(latency)
    timeline = [dict(image=image,service=name,begin_ns=start+i*100_000_000,end_ns=min(end,start+(i+1)*100_000_000),
                     requests=bin_requests[i],requests_per_second=bin_requests[i]*10,
                     latency_samples=len(samples),errors=bin_errors[i],**percentiles(samples)) for i,samples in enumerate(bins)]
    fields = ['image','service','begin_ns','end_ns','requests','requests_per_second','latency_samples','errors','p50_ms','p95_ms','p99_ms','p999_ms']
    table(out/(name+'-100ms.csv'), timeline, fields)
    windows = [dict(image=image,service=name,index=row['index'],action=row['action'],
                    begin_ns=starts[i],end_ns=ends[i],requests=window_requests[i],latency_samples=len(window_samples[i]),
                    errors=window_errors[i],**percentiles(window_samples[i])) for i,row in enumerate(transitions)]
    fields = ['image','service','index','action','begin_ns','end_ns','requests','latency_samples','errors','p50_ms','p95_ms','p99_ms','p999_ms']
    table(out/(name+'-switch-windows.csv'), windows, fields)
    stdout = read(raw,name+'.txt')
    socket_errors = re.search(r'Socket errors: connect (\d+), read (\d+), write (\d+), timeout (\d+)', stdout)
    official = dict(socket_errors=list(map(int,socket_errors.groups())) if socket_errors else None)
    if name == 'nginx':
        found = re.search(r'(\d+) requests in ',stdout)
        official['completed_requests'] = int(found[1]) if found else None
    elif name == 'database':
        for key, pattern in [('completed_transactions',r'number of transactions actually processed:\s*(\d+)'),
                             ('failed_transactions',r'number of failed transactions:\s*(\d+)')]:
            found = re.search(pattern, stdout)
            official[key] = int(found[1]) if found else None
    else:
        official['end_records'] = [line for line in read(raw,name+'.stderr').splitlines() if line.startswith('SWITCHPAUSE_REDIS_END ')]
    return dict(image=image, service=name, **counts, files=[str(path) for path in paths],
                measured_requests=sum(bin_requests), seconds=(end-start)/1e9,
                requests_per_second=sum(bin_requests)/((end-start)/1e9),
                near=dict(requests=pool_counts['near'],errors=pool_errors['near'],latency_samples=len(pools['near']),**percentiles(pools['near'])),
                away=dict(requests=pool_counts['away'],errors=pool_errors['away'],latency_samples=len(pools['away']),**percentiles(pools['away'])),
                client_returncode=read(raw,name+'.rc').strip(), process=value(raw,name+'-process.json'),
                clock_join='linear interpolation of bracketed wall/monotonic calibration offsets' if name == 'database' else 'CLOCK_MONOTONIC completion',
                maximum_clock_bracket_ns=max((row['monotonic_after_ns']-row['monotonic_before_ns'] for row in clocks),default=None),
                official=official)


def serial_diagnostics(path):
    selected = []
    if not path.exists():
        return selected
    framing_line = False
    archive_end = None
    with gzip.open(path, 'rt', errors='replace') as stream:
        for line in stream:
            if line.startswith('WK_HOST_EXPORT_COMPAT '):
                framing_line = True
                continue
            if framing_line:
                archive_end = line.rstrip().removesuffix('_BEGIN') + '_END'
                framing_line = False
                continue
            if archive_end is not None:
                if line.rstrip() == archive_end:
                    archive_end = None
                continue
            if re.search(r'WARNING|BUG:|kernel BUG at|Oops|Kernel panic', line):
                selected.append(line.rstrip('\n'))
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='write offline outputs here while retaining the input run')
    args = parser.parse_args()
    cfg = json.loads((HERE/'config.json').read_text())
    root = Path(cfg['raw'])
    destination = args.out or root
    destination.mkdir(parents=True, exist_ok=True)
    tasks, images = [], {}
    for image in ('native','native-component'):
        source = root/'cohort'/image
        raw = source/'run'
        out = destination/'cohort'/image/'metrics'
        out.mkdir(parents=True,exist_ok=True)
        for name in ('database','nginx','redis-set','redis-get'):
            tasks.append((image,name,str(raw),str(out),cfg))
        serial = source/'run-serial.log.gz'
        diagnostics = serial_diagnostics(serial)
        (out/'serial-diagnostics.txt').write_text('\n'.join(diagnostics)+'\n')
        memories = jsonl(raw,'memory.jsonl')
        fields = ['image','event','index','selection','monotonic_ns','MemTotal','MemAvailable','Slab','VmallocUsed']
        table(out/'memory.csv',[dict(image=image,event=row['event'],index=row.get('index'),selection=row.get('selection'),
            monotonic_ns=row['monotonic_ns'],**{key:row['meminfo_kib'].get(key) for key in fields[5:]}) for row in memories],fields)
        transitions = jsonl(raw,'transitions.jsonl')
        if transitions:
            table(out/'transitions.csv',transitions,list(transitions[0]))
        retained = value(raw,'retained-version.json')
        inventory = value(raw,'inventory-selection-1-map.json')
        component_memory = dict(retained=retained,loaded_maps=inventory,
            logical_map_payload_bytes=None,map_memlock_bytes=None,
            boundary='JIT bytes, ELF allocated data, map payload capacity and memlock are different observations')
        if retained and inventory and inventory.get('rows') is not None:
            ids = {identity for program in retained['programs'] for identity in program.get('map_ids',[])}
            maps = [row for row in inventory['rows'] if row['id'] in ids]
            component_memory['component_maps'] = maps
            component_memory['logical_map_payload_bytes'] = sum(row['max_entries']*(row['bytes_key']+row['bytes_value']) for row in maps) if all(all(key in row for key in ('max_entries','bytes_key','bytes_value')) for row in maps) else None
            component_memory['map_memlock_bytes'] = sum(row.get('bytes_memlock',0) for row in maps) if all('bytes_memlock' in row for row in maps) else None
        images[image] = dict(driver=value(raw,'driver.json'),driver_error=value(raw,'driver-error.json'),
            launch_rc=read(raw,'launch.rc').strip(),driver_rc=read(raw,'driver.rc').strip(),
            memory_samples=len(memories),transitions=len(transitions),
            successful_updates=sum(row['returncode']==0 for row in transitions),
            publication_ms=percentiles(array('Q',(row['duration_ns'] for row in transitions if row['action']=='publication'))),
            restoration_ms=percentiles(array('Q',(row['duration_ns'] for row in transitions if row['action']=='restoration'))),
            serial_diagnostic_lines=len(diagnostics),component_memory=component_memory,
            fair_transaction=value(raw,'fair.tx.json'),m10_transactions={label:value(raw,label+'.tx.json') for label in ('A','B')},
            correctness=dict(pg_amcheck_rc=read(raw/'check','pg-check.rc').strip(),nginx_bytes_rc=read(raw/'check','nginx-bytes.rc').strip(),
                redis_checked_bad=read(raw/'check','redis-values.txt').strip(),redis_dbsize=read(raw/'check','redis-dbsize.txt').strip()))
    with ProcessPoolExecutor(max_workers=min(len(tasks),len(os.sched_getaffinity(0)))) as pool:
        services = list(pool.map(service,tasks))
    raw = root/'cohort/native-component/run'
    parts = raw/'witness.trace-parts.json.gz'
    m10 = None
    if parts.exists():
        out = destination/'cohort/native-component/m10'
        command = [sys.executable,str(ROOT/'verifier/tools/componentizer/effects/switch_records.py'),
                   '--input',str(parts),'--trace-stats',str(raw/'trace-stats/after'),'--expected-cpus','4','--out',str(out)]
        with (destination/'m10-reader.log').open('w') as log:
            result = subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        m10 = dict(command=command,returncode=result.returncode,
                   summary=json.loads((out/'summary.json').read_text()) if (out/'summary.json').exists() else None,
                   scope='existing instrumented filemap_splice_read/splice_folio_into_pipe A/B pair in nginx cgroup under the concurrent application load; not a scheduler-wide proof')
    report = dict(images=images,services=services,m10=m10)
    (destination/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(images={key:{field:value.get(field) for field in ('driver_rc','transitions','successful_updates','serial_diagnostic_lines','memory_samples')} for key,value in images.items()},
                          services=services,m10=None if m10 is None else dict(returncode=m10['returncode'],summary=m10['summary']))),flush=True)


if __name__ == '__main__':
    main()
