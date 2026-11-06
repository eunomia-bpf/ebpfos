"""Compare serial and concurrent guests on one retained rung export batch."""
import argparse
import csv
import filecmp
import gzip
import io
from itertools import zip_longest
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time

csv.field_size_limit(sys.maxsize)

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def measure(command, folder):
    folder.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ, EBPFOS_SOURCE_CACHE=str(folder/'cache'))
    peak_rss = peak_guests = 0
    started = time.monotonic()
    with (folder/'command.log').open('wb') as log, (folder/'memory.csv').open('w') as memory:
        writer = csv.writer(memory)
        writer.writerow(['seconds','rss_bytes','guests'])
        with subprocess.Popen(command, cwd=ROOT, env=environment,
                              stdout=log, stderr=subprocess.STDOUT) as process:
            while process.poll() is None:
                # procps supplies only IDs, resident sizes and executable names.
                table = {}
                for line in subprocess.check_output(
                        ['ps','-e','-o','pid=,ppid=,rss=,comm='],text=True).splitlines():
                    pid, parent, rss, name = line.split(None,3)
                    table[int(pid)] = (int(parent),int(rss)*1024,name)
                selected = {process.pid}
                while True:
                    children = {pid for pid,row in table.items() if row[0] in selected}
                    if children <= selected:
                        break
                    selected.update(children)
                rss = sum(table[pid][1] for pid in selected if pid in table)
                guests = sum(table[pid][2].startswith('qemu-system') for pid in selected if pid in table)
                peak_rss, peak_guests = max(peak_rss,rss), max(peak_guests,guests)
                writer.writerow([time.monotonic()-started,rss,guests])
                memory.flush()
                time.sleep(1)
            returncode = process.wait()
    timing = dict(returncode=returncode, wall_seconds=time.monotonic()-started,
                  peak_job_rss_bytes=peak_rss, peak_guests=peak_guests)
    (folder/'benchmark.json').write_text(json.dumps(timing,indent=2)+'\n')
    return timing


def normalized(value, folder):
    return json.dumps(value,sort_keys=True).replace(str(folder.resolve()),'$RUN')


def compare(serial, parallel):
    differences = []
    serial_manifest = json.loads((serial/'objects/manifest.json').read_text())
    parallel_manifest = json.loads((parallel/'objects/manifest.json').read_text())
    if normalized(serial_manifest,serial) != normalized(parallel_manifest,parallel):
        differences.append('manifest')
    if len(serial_manifest)==len(parallel_manifest):
        for before,after in zip(serial_manifest,parallel_manifest,strict=True):
            if not filecmp.cmp(before['object'],after['object'],shallow=False):
                differences.append('object:'+before['function'])
            if 'data' in before and 'data' in after and not filecmp.cmp(
                    before['data'],after['data'],shallow=False):
                differences.append('data:'+before['function'])
    for before in sorted((serial/'objects').glob('batch-*')):
        after = parallel/'objects'/before.name
        for leaf in ('receipt.json','objects/functions.csv'):
            left,right = (before/leaf).read_text(),(after/leaf).read_text()
            if leaf == 'receipt.json':
                policies = []
                for text in (left, right):
                    receipt = json.loads(text)
                    command = receipt['command']
                    if '--load-jobs' in command:
                        index = command.index('--load-jobs')
                        del command[index:index+2]
                    policies.append(json.dumps(receipt, sort_keys=True))
                left,right = policies
            if left.replace(str(serial),'$RUN') != right.replace(str(parallel),'$RUN'):
                differences.append(before.name+'/'+leaf)
        for leaf in ('loads.csv.gz','objects.csv.gz'):
            path = Path('run')/before.name/'run/objects'/leaf
            with gzip.open(serial/path,'rt') as left_file, gzip.open(parallel/path,'rt') as right_file:
                left_rows, right_rows = csv.DictReader(left_file), csv.DictReader(right_file)
                if left_rows.fieldnames != right_rows.fieldnames:
                    differences.append(before.name+'/'+leaf+':header')
                for left,right in zip_longest(left_rows,right_rows):
                    for row in (left,right):
                        if row is not None and 'rejection' in row:
                            row['rejection'] = re.sub(r'(?m)^verification time [0-9]+ usec$',
                                'verification time <elapsed> usec', row['rejection'])
                    if left != right:
                        differences.append(before.name+'/'+leaf)
                        break
    return differences


def load_overlap(folder):
    events, workers = [], set()
    for path in (folder/'run').glob('batch-*/run/objects/workers.csv.gz'):
        with gzip.open(path,'rt') as stream:
            for row in csv.DictReader(stream):
                workers.add(row['worker'])
                events += [(int(row['load_started_ns']),1),(int(row['load_finished_ns']),-1)]
    active = peak = 0
    for _,change in sorted(events):
        active += change
        peak = max(peak,active)
    return dict(parallel_load_workers=len(workers),parallel_loads_peak=peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--driver',type=Path,help='same exporter binary for both arms')
    parser.add_argument('--memory-mib',type=int)
    parser.add_argument('--load-jobs',type=int,default=1,
                        help='parallel arm object-load workers inside each guest')
    parser.add_argument('--compare-only',action='store_true')
    parser.add_argument('--count',type=int)
    parser.add_argument('--batch-size',type=int,default=512)
    parser.add_argument('--jobs',type=int,default=2)
    args = parser.parse_args()
    root = args.output.resolve()
    if args.compare_only:
        report = json.loads((root/'comparison.json').read_text())
        report['differences'] = compare(root/'serial',root/'parallel')
        report['timing_normalization'] = 'verification time N usec only; raw logs retained'
        if report.get('load_jobs',1)>1:
            report.update(load_overlap(root/'parallel'))
        (root/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report),flush=True)
        raise SystemExit(bool(report['differences']) or (
            report.get('load_jobs',1)>1 and report['parallel_loads_peak']<2))
    root.mkdir(parents=True,exist_ok=False)
    original = json.loads(args.receipt.read_text())['command']
    value = lambda name: original[original.index('--'+name)+1]
    files = json.loads(Path(value('files')).read_text())
    lines = Path(files['image.tsv']).read_text().splitlines()
    if args.count is not None:
        lines = lines[:args.count]
    selected = root/'inputs'
    selected.mkdir()
    (selected/'image.tsv').write_text('\n'.join(lines)+'\n')
    wanted = {'field-authority.tsv'} & files.keys()
    for line in lines:
        row = line.split('\t')
        wanted.update(name for name in (row[0],row[4]) if name!='-')
    files = {name:files[name] for name in wanted}
    files['image.tsv'] = str(selected/'image.tsv')
    (selected/'files.json').write_text(json.dumps(files,indent=2)+'\n')
    flags = []
    for name in ('driver','kernel-image','native','objtool','config','source-config',
                 'memory-mib','timeout-seconds'):
        setting = str(args.driver.resolve()) if name=='driver' and args.driver else (
            str(args.memory_mib) if name=='memory-mib' and args.memory_mib else value(name))
        flags += ['--'+name,setting]
    if '--constant-pools' in original:
        flags += ['--constant-pools',value('constant-pools')]
    report = dict(receipt=str(args.receipt),units=len(lines),jobs=args.jobs,load_jobs=args.load_jobs,
                  timing_normalization='verification time N usec only; raw logs retained',
                  batch_size=args.batch_size,cases={})
    serial = args.baseline.resolve() if args.baseline else root/'serial'
    parallel = root/'parallel'
    try:
        for name,folder,jobs in (('serial',serial,1),('parallel',parallel,args.jobs)):
            if name=='serial' and args.baseline:
                timing = json.loads((folder/'benchmark.json').read_text())
            else:
                command = [sys.executable,'-m','tools.aot.census_export',
                    '--files',str(selected/'files.json'),'--run',str(folder/'run'),
                    '--output',str(folder/'objects'),'--jobs',str(jobs),
                    '--batch-size',str(args.batch_size),*flags]
                if name=='parallel' and args.load_jobs != 1:
                    command += ['--load-jobs',str(args.load_jobs)]
                timing = measure(command,folder)
            report['cases'][name] = timing
            if timing['returncode']:
                raise RuntimeError(name+' export failed; see '+str(folder/'command.log'))
        report['differences'] = compare(serial,parallel)
        if report['differences']:
            raise RuntimeError('export comparison differs: '+str(report['differences'][:10]))
        if args.jobs>1 and report['cases']['parallel']['peak_guests']<2:
            raise RuntimeError('parallel run did not overlap two guests')
        if args.load_jobs>1:
            report.update(load_overlap(parallel))
            if report['parallel_loads_peak']<2:
                raise RuntimeError('parallel run did not overlap object admissions')
    finally:
        (root/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
        with (root/'results.csv').open('w') as stream:
            writer = csv.DictWriter(stream,['case','returncode','wall_seconds',
                                            'peak_job_rss_bytes','peak_guests'])
            writer.writeheader()
            for name,timing in report['cases'].items():
                writer.writerow(dict(case=name,**timing))
    print(json.dumps(report),flush=True)


if __name__=='__main__':
    main()
