"""BPF program counters during one Native/AOT application cohort."""
import argparse
import csv
import gzip
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.eval.measure import image_tiers
from tools.eval.workloads import applications, compilation
from runtime.measure.host_contention import positive_program_definitions

HERE = Path(__file__).resolve().parent
TREE = Path('/workspaces/store/trees/edit-loop-native')
BUNDLE = Path('/workspaces/store/apps/static')
DISK = Path('/workspaces/store/llvm-build-workload-20261127/workload-data.ext4')


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def write_csv(path, rows, fields):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def population():
    config = json.loads((TREE/'inputs/measurement.json').read_text())
    definitions = set()
    for source in config['definitions']:
        with open(source) as stream:
            definitions.update(row['function'] for row in csv.DictReader(stream, delimiter='\t'))
    tiers = image_tiers(TREE/'inputs/aot.vmlinux')
    running = definitions & {row['function'] for row in tiers if row['replacement'] == 'jit'}
    return definitions, running


def commands():
    result = []
    for name, app in [('nginx', 'nginx'), ('postgres', 'database'), ('redis', 'redis')]:
        run = 'bpfstats-20261202-' + name
        result.append(dict(workload=name, command=[sys.executable,
            'tools/eval/workloads/applications.py', '--tree', str(TREE), '--run', run,
            '--pairs', '1', '--apps', app, '--database', 'postgres',
            '--applications', str(BUNDLE), '--duration', '30', '--warmup', '5',
            '--redis-requests', '1000000'], raw=str(TREE/'raw/attribution'/run)))
    result.append(dict(workload='llvm', command=[sys.executable,
        'tools/eval/workloads/compilation.py', '--tree', str(TREE), '--disk', str(DISK),
        '--out', str(TREE/'raw/bpfstats-20261202-llvm'), '--workload', 'llvm', '--pairs', '1'],
        raw=str(TREE/'raw/bpfstats-20261202-llvm')))
    return result


def summarize(workload, image, folder, names, running):
    destination = HERE/(workload+'-'+image)
    destination.mkdir(exist_ok=True)
    for name in ('program-counts.jsonl.gz', 'program-counts.rc.gz',
                 'program-counts.stderr.gz', 'bpf-stats-enable.rc.gz',
                 'bpf-stats-enable.stderr.gz', 'uname.gz'):
        source = folder/name
        if source.exists():
            shutil.copy2(source, destination/name)
    snapshots, programs, errors = 0, {}, []
    source = folder/'program-counts.jsonl.gz'
    if source.exists():
        with gzip.open(source, 'rt') as stream:
            for line in stream:
                sample = json.loads(line)
                snapshots += 1
                errors.extend(sample['errors'])
                for row in sample['programs']:
                    key = (row['id'], row['name'], row['type'], row['btf_id'])
                    if key not in programs:
                        programs[key] = dict(row, first_run_cnt=row['run_cnt'],
                            first_run_time_ns=row['run_time_ns'])
                    else:
                        programs[key]['run_cnt'] = max(programs[key]['run_cnt'], row['run_cnt'])
                        programs[key]['run_time_ns'] = max(programs[key]['run_time_ns'], row['run_time_ns'])
    observed, ambiguous = positive_program_definitions(list(programs.values()), names)
    candidates = {}
    for row in names:
        candidates.setdefault(row['program'][:15], set()).add(row['function'])
    counts = {}
    for row in programs.values():
        options = candidates.get(row['name'], set())
        row['candidates'] = json.dumps(sorted(options))
        row['function'] = next(iter(options)) if len(options) == 1 else ''
        if row['function'] and row['run_cnt'] > 0:
            count = counts.setdefault(row['function'], dict(run_cnt=0, run_time_ns=0))
            count['run_cnt'] += row['run_cnt']
            count['run_time_ns'] += row['run_time_ns']
    write_csv(destination/'programs.csv', sorted(programs.values(), key=lambda r:r['id']),
        ['id', 'name', 'type', 'btf_id', 'run_cnt', 'run_time_ns',
         'first_run_cnt', 'first_run_time_ns', 'function', 'candidates'])
    write_csv(destination/'definitions.csv', [dict(function=name, **value)
        for name, value in sorted(counts.items())], ['function', 'run_cnt', 'run_time_ns'])
    status = {}
    for name in ('bpf-stats-enable.rc', 'program-counts.rc'):
        path = folder/(name+'.gz')
        status[name] = gzip.decompress(path.read_bytes()).decode().strip() if path.exists() else None
    summary = dict(workload=workload, image=image, raw=str(folder), snapshots=snapshots,
        registered_programs=len(programs) if snapshots else None,
        positive_programs=sum(r['run_cnt'] > 0 for r in programs.values()) if snapshots else None,
        run_cnt=sum(r['run_cnt'] for r in programs.values()) if snapshots else None,
        run_time_ns=sum(r['run_time_ns'] for r in programs.values()) if snapshots else None,
        positive_named_definitions=len(observed) if snapshots else None,
        positive_running_definitions=len(observed & running) if snapshots else None,
        running_definitions=len(running),
        observed_running_share=(len(observed & running)/len(running)) if snapshots and running else None,
        total_executed_definitions=None, ambiguous_positive_programs=ambiguous,
        enumeration_errors=errors, status=status)
    write_json(destination/'summary.json', summary)
    return summary, observed if snapshots else None, counts


def report(plans, running):
    summaries, union, totals, complete = [], {}, {}, {}
    for plan in plans:
        raw = Path(plan['raw'])
        for name in ('results.csv', 'summary.json'):
            if (raw/name).exists():
                shutil.copy2(raw/name, HERE/(plan['workload']+'-'+name))
        for image in ('native', 'aot'):
            arm = raw/('cycle-00' if plan['workload'] == 'llvm' else 'cycle0')/image
            folder = arm/('run' if plan['workload'] == 'llvm' else image)
            mapping = raw/'definition-programs.json' if plan['workload'] != 'llvm' else arm/'definition-programs.json'
            names = json.loads(mapping.read_text()) if mapping.exists() else []
            if mapping.exists():
                with gzip.open(HERE/(plan['workload']+'-'+image+'-mapping.json.gz'), 'wb') as stream:
                    stream.write(mapping.read_bytes())
            for name in ('metrics.json', 'image.json', 'configuration.json'):
                if (arm/name).exists():
                    shutil.copy2(arm/name, HERE/(plan['workload']+'-'+image+'-'+name))
            summary, observed, counts = summarize(plan['workload'], image, folder, names, running)
            summaries.append(summary)
            union.setdefault(image, set()).update(observed or ())
            complete[image] = complete.get(image, True) and observed is not None
            for function, count in counts.items():
                entry = totals.setdefault((image, function), dict(run_cnt=0, run_time_ns=0))
                for key in entry:
                    entry[key] += count[key]
    fields = ['workload', 'image', 'snapshots', 'registered_programs', 'positive_programs',
              'run_cnt', 'run_time_ns', 'positive_named_definitions', 'positive_running_definitions',
              'running_definitions', 'observed_running_share', 'total_executed_definitions']
    write_csv(HERE/'results.csv', [{key:row[key] for key in fields} for row in summaries], fields)
    write_json(HERE/'results.json', summaries)
    write_csv(HERE/'union-definitions.csv', [dict(image=image, function=function, **count)
        for (image, function), count in sorted(totals.items())],
        ['image', 'function', 'run_cnt', 'run_time_ns'])
    write_json(HERE/'union.json', {image:dict(workloads_with_snapshots=sum(
        r['snapshots'] > 0 for r in summaries if r['image'] == image),
        positive_named_definitions=len(names) if any(r['snapshots'] for r in summaries if r['image'] == image) else None,
        positive_running_definitions=len(names & running) if any(r['snapshots'] for r in summaries if r['image'] == image) else None,
        running_definitions=len(running),
        observed_running_share=(len(names & running)/len(running)) if any(r['snapshots'] for r in summaries if r['image'] == image) else None,
        all_workloads_have_snapshots=complete[image], total_executed_definitions=None)
        for image, names in union.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--report-only', action='store_true')
    parser.add_argument('--commit')
    args = parser.parse_args()
    plans = commands()
    definitions, running = population()
    if args.dry_run:
        def preview(plan):
            result = subprocess.run(plan['command']+['--dry-run'], cwd=ROOT,
                capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)
            files = data.get('files', {})
            for source in files.values():
                Path(source).stat()
            if plan['workload'] == 'llvm':
                DISK.stat()
                for source in compilation.stage_files().values():
                    source.stat()
            return dict(workload=plan['workload'], returncode=result.returncode,
                application_files=len(files), guest_memory_mib=2048, guest_vcpus=4)
        with ThreadPoolExecutor() as workers:
            previews = list(workers.map(preview, plans))
        for name in ('native.bzImage', 'aot.bzImage', 'aot.vmlinux'):
            (TREE/'inputs'/name).stat()
        plan = dict(kernel='c6426300d8', rung='04-isolation', pairs=1,
            guest_memory_mib=2048, guest_vcpus=4, workloads=plans,
            census_definitions=len(definitions), running_definitions=len(running),
            stats='kernel.bpf_stats_enabled=1; BPF_PROG_GET_NEXT_ID/GET_FD_BY_ID/OBJ_GET_INFO_BY_FD',
            mapping='export manifest program name truncated to 15 bytes; unique function candidates',
            counter_reduction='maximum cumulative run_cnt and run_time_ns per program in each guest',
            window='application setup, warmup, measurement and teardown; compilation setup and build',
            total_executed_definitions=None,
            scope='registered BPF programs; static AOT bodies and direct calls may not be enumerated or counted')
        write_json(HERE/'plan.json', plan)
        write_json(HERE/'dry-run.json', previews)
        print(json.dumps(dict(census_definitions=len(definitions), running_definitions=len(running), dry_runs=previews)))
        return
    if args.report_only:
        report(plans, running)
        return
    executions = []
    for plan in plans:
        result = subprocess.run(plan['command'], cwd=ROOT)
        executions.append(dict(workload=plan['workload'], command=plan['command'],
            returncode=result.returncode, submitted_commit=args.commit,
            runtime_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()))
        write_json(HERE/'executions.json', executions)
        report(plans, running)
    raise SystemExit(int(any(row['returncode'] for row in executions)))


if __name__ == '__main__':
    main()
