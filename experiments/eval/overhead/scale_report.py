#!/usr/bin/env python3
"""Read actual KVM windows, with explicit coverage and input-class limits."""
import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import statistics
import zipfile

HERE = Path(__file__).resolve().parent


def rows(path):
    return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))


def write(path, values, fields):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(values)
    if path.stat().st_size > 1000000:
        raise ValueError('partition this extract before publication: '+str(path))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--scope', type=Path, default=HERE/'scale-scope.csv')
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(a.raw/'inputs.zip') as archive:
        offered = {r['function']:r for r in json.loads(archive.read('functions.json'))}
    method = json.loads(gzip.decompress((a.raw/'method.json.gz').read_bytes()))
    task_domain = method.get('domain') == 'task'
    scope = list(csv.DictReader(a.scope.open()))
    by_name = {r['function']: r for r in scope}
    boots, jobs, counts, offers, losses, boundaries = [], [], [], [], [], []
    spans = collections.defaultdict(lambda: collections.defaultdict(list))
    results = collections.defaultdict(set)
    samples_by_name = collections.Counter()
    distributions = collections.defaultdict(list)
    signatures = {}
    evidence = collections.defaultdict(list)
    observed_names = set()
    for repeat in sorted(a.raw.glob('repeat-*')):
        arms = {}
        for boot in sorted(repeat.iterdir()):
            if not boot.is_dir() or not (boot/'summary.json.gz').is_file():
                continue
            summary = json.loads(gzip.decompress((boot/'summary.json.gz').read_bytes()))
            if summary['errors'] or int(gzip.decompress((boot/'controller.rc.gz').read_bytes())):
                raise ValueError('failed guest is not a primary timing arm: '+str(boot))
            for name in ['clock-before', 'clock-after']:
                if gzip.decompress((boot/(name+'.gz')).read_bytes()).strip() != b'tsc':
                    raise ValueError('clocksource changed: '+str(boot))
            native, observed = bool(summary['native']), bool(summary['observed'])
            boots.append(dict(repeat=repeat.name, arm=boot.name, functions=summary['functions'], errors=summary['errors']))
            admitted = rows(boot/'admissions.csv.gz')
            patches = [] if task_domain else rows(boot/'entry-bytes.csv.gz')
            if any(r['matched'] != '1' for r in patches):
                raise ValueError('entry code or restoration mismatch: '+str(boot))
            if task_domain:
                selection = rows(boot/'task-selection.csv.gz')
                if [v['phase'] for v in selection] != ['active','restored'] or any(int(v['result']) or int(v['pending']) for v in selection):
                    raise ValueError('task selection/restoration failed: '+str(boot))
                if int(selection[-1]['descriptor']) != -1 or int(selection[-1]['exports']) != 0:
                    raise ValueError('task selection not restored to native: '+str(boot))
                active_count = sum(int(v['active']) for v in admitted)
                prepared_count = sum(v['status'] == 'emitted' for v in offered.values())
                if int(selection[0]['exports']) != active_count or (not native and active_count != prepared_count):
                    raise ValueError('task graph does not contain the offered functions: '+str(boot))
            elif not native:
                for r in admitted:
                    if r['active'] == '1':
                        phases = {v['phase'] for v in patches if v['function'] == r['function']}
                        if not {'active', 'restored'} <= phases:
                            raise ValueError('active entry lacks publication/restoration evidence: '+r['function'])
            for r in admitted:
                name = r['function']
                if name not in by_name: raise ValueError('function outside frozen scope: '+name)
                observed_names.add(name)
                if not native:
                    evidence[name].append(r)
                    offers.append(dict(repeat=repeat.name, arm=boot.name, **r))
            for r in rows(boot/'input-classes.csv.gz'):
                name = r['function']
                value = tuple(r[k] for k in r if k != 'function')
                if name in signatures and signatures[name] != value:
                    raise ValueError('native/compiled logical input class changed: '+name)
                signatures[name] = value
            current = rows(boot/'workload.csv.gz')
            hashes = {}
            for r in current:
                if int(r['rc']) or int(r['end_ns']) - int(r['begin_ns']) != int(r['duration_ns']):
                    raise ValueError('invalid workload window: '+str(boot))
                key = r['job'], r['window']
                hashes[key] = hashlib.sha256(gzip.decompress((boot/('job-'+r['window']+'.log.gz')).read_bytes())).hexdigest()
                jobs.append(dict(repeat=repeat.name, arm=boot.name, **r, output_sha256=hashes[key]))
            arms[boot.name] = hashes
            if observed:
                for r in rows(boot/'observer-misses.csv.gz'):
                    losses.append(dict(repeat=repeat.name, arm=boot.name, **r))
                local_counts = rows(boot/'sample-counts.csv.gz')
                actual_counts = collections.Counter()
                for r in local_counts:
                    counts.append(dict(repeat=repeat.name, arm=boot.name, **r))
                for r in rows(boot/'call-samples.csv.gz'):
                    name = r['function']
                    samples_by_name[name, 'native' if native else 'compiled'] += 1
                    actual_counts[name, r['job'], r['window'], r['cpu']] += 1
                    if int(r['ns']) < 0: raise ValueError('negative call duration')
                    # Separate interrupted spans; matching never equates pointer contents.
                    key = (repeat.name, name, r['job'], r['window'], r['cpu'], r['context_switched'],
                           *(r['arg'+str(i)] for i in range(5)))
                    form = 'native' if native else 'compiled'
                    spans[key][form].append(int(r['ns']))
                    results[key, form].add(int(r['result']))
                    distributions[repeat.name, name, form, r['context_switched']].append(int(r['ns']))
                    if 'child_calls' in r:
                        child_ns = int(r['child_ns'])
                        if child_ns < 0 or child_ns > int(r['ns']):
                            raise ValueError('child interval falls outside parent: '+str(boot))
                        if offered[name].get('observe_native_children'):
                            boundaries.append(dict(repeat=repeat.name, form=form, **r,
                                other_observed_ns=int(r['ns'])-child_ns))
                for r in local_counts:
                    key = r['function'], r['job'], r['window'], r['cpu']
                    if actual_counts.pop(key, 0) != int(r['retained']):
                        raise ValueError('retained sample count differs from actual rows: '+str(key))
                if actual_counts:
                    raise ValueError('samples without a counter window')
        if arms:
            reference = next(iter(arms.values()))
            if any(value != reference for value in arms.values()):
                raise ValueError('workload cases or checked outputs differ between matched arms: '+repeat.name)
    classes = []
    for key, values in spans.items():
        if not values['native'] or not values['compiled']: continue
        repeat, name, job, window, cpu, switched, *arguments = key
        n, c = statistics.median(values['native']), statistics.median(values['compiled'])
        nr, cr = results[key, 'native'], results[key, 'compiled']
        classes.append(dict(repeat=repeat, function=name, job=job, window=window, cpu=cpu,
            context_switched=switched, native_samples=len(values['native']), compiled_samples=len(values['compiled']),
            native_median_ns=n, compiled_median_ns=c, delta_ns=c-n, ratio=c/n if n else '',
            arg0=arguments[0], arg1=arguments[1], arg2=arguments[2], arg3=arguments[3], arg4=arguments[4],
            native_result_min=min(nr), native_result_max=max(nr), compiled_result_min=min(cr),
            compiled_result_max=max(cr), sampled_result_sets_equal=int(nr == cr)))
    functions = []
    for r in scope:
        name = r['function']
        selected = [v for v in classes if v['function'] == name and v['context_switched'] == '0']
        successful = any(v['active'] == '1' for v in evidence[name])
        native_count = samples_by_name[name, 'native']
        compiled_count = samples_by_name[name, 'compiled']
        status = ('not offered in this run' if name not in observed_names else
                  'matched sampled call classes' if selected else
                  'no common sampled input class' if native_count and compiled_count else
                  'no completed compiled sample' if successful else 'not active on this image')
        n = statistics.median(v['native_median_ns'] for v in selected) if selected else ''
        c = statistics.median(v['compiled_median_ns'] for v in selected) if selected else ''
        functions.append(dict(function=name, module=r['module'], status=status, active=int(successful),
            native_retained=native_count, compiled_retained=compiled_count, matched_classes=len(selected),
            native_class_median_ns=n, compiled_class_median_ns=c, delta_ns=c-n if selected else '',
            ratio=c/n if selected and n else '', pointer_mask=signatures.get(name, ('','','',''))[1]))
    comparisons = []
    for repeat in sorted({r['repeat'] for r in jobs}):
        for job in sorted({r['job'] for r in jobs}):
            for observation in ['plain', 'observed']:
                n = [int(r['duration_ns']) for r in jobs if r['repeat'] == repeat and r['job'] == job and r['arm'] == 'native-'+observation]
                c = [int(r['duration_ns']) for r in jobs if r['repeat'] == repeat and r['job'] == job and r['arm'] == 'compiled-'+observation]
                if n and c:
                    comparisons.append(dict(repeat=repeat, job=job, observation=observation, native_windows=len(n), compiled_windows=len(c),
                        native_median_ns=statistics.median(n), compiled_median_ns=statistics.median(c), ratio=statistics.median(c)/statistics.median(n)))
    write(a.out/'scale-functions.csv', functions, ['function','module','status','active','native_retained','compiled_retained','matched_classes','native_class_median_ns','compiled_class_median_ns','delta_ns','ratio','pointer_mask'])
    stops = []
    for name, row in offered.items():
        attempted = evidence[name]
        failures = sorted({str(r['load_rc']) for r in attempted if r['prepared'] == '1' and r['load_rc'] != '0'})
        cold = sorted({str(r['cold_rc']) for r in attempted if r['cold_rc'] != '0'})
        probe = sorted({str(r['observer_rc']) for r in attempted if r['active'] == '1' and r['observer_rc'] != '0'})
        stops.append(dict(function=name, preparation_status=row['status'], preparation_stage=row.get('stage',''),
            preparation_reason=row.get('reason',''), load_errnos=';'.join(failures), cold_errnos=';'.join(cold),
            observer_errnos=';'.join(probe)))
    write(a.out/'scale-input-stops.csv', stops, ['function','preparation_status','preparation_stage','preparation_reason','load_errnos','cold_errnos','observer_errnos'])
    write(a.out/'scale-boots.csv', boots, ['repeat','arm','functions','errors'])
    write(a.out/'scale-workloads.csv', jobs, ['repeat','arm','job','window','begin_ns','end_ns','duration_ns','rc','output_sha256'])
    write(a.out/'scale-workload-ratios.csv', comparisons, ['repeat','job','observation','native_windows','compiled_windows','native_median_ns','compiled_median_ns','ratio'])
    disturbance = []
    for repeat in sorted({r['repeat'] for r in jobs}):
        for job in sorted({r['job'] for r in jobs}):
            for form in ['native', 'compiled']:
                plain = [int(r['duration_ns']) for r in jobs if r['repeat'] == repeat and r['job'] == job and r['arm'] == form+'-plain']
                observed = [int(r['duration_ns']) for r in jobs if r['repeat'] == repeat and r['job'] == job and r['arm'] == form+'-observed']
                if plain and observed:
                    disturbance.append(dict(repeat=repeat, job=job, form=form, ordinary_median_ns=statistics.median(plain),
                        observed_median_ns=statistics.median(observed), ratio=statistics.median(observed)/statistics.median(plain)))
    write(a.out/'scale-observer-cost.csv', disturbance, ['repeat','job','form','ordinary_median_ns','observed_median_ns','ratio'])
    write(a.out/'scale-observer-loss.csv', losses, ['repeat','arm','function','program_id','recursion_misses'])
    repetitions = []
    for repeat in sorted({r['repeat'] for r in classes}):
        for name in sorted({r['function'] for r in classes}):
            selected = [r for r in classes if r['repeat'] == repeat and r['function'] == name and r['context_switched'] == '0']
            if not selected: continue
            n = statistics.median(r['native_median_ns'] for r in selected)
            c = statistics.median(r['compiled_median_ns'] for r in selected)
            repetitions.append(dict(repeat=repeat, function=name, matched_classes=len(selected),
                native_samples=sum(r['native_samples'] for r in selected), compiled_samples=sum(r['compiled_samples'] for r in selected),
                native_class_median_ns=n, compiled_class_median_ns=c, delta_ns=c-n, ratio=c/n if n else ''))
    write(a.out/'scale-function-repeats.csv', repetitions, ['repeat','function','matched_classes','native_samples','compiled_samples','native_class_median_ns','compiled_class_median_ns','delta_ns','ratio'])
    tails = []
    for (repeat, name, form, switched), values in sorted(distributions.items()):
        values.sort()
        tails.append(dict(repeat=repeat, function=name, form=form, context_switched=switched, retained=len(values),
            median_ns=statistics.median(values), p95_ns=values[max(0,(95*len(values)+99)//100-1)],
            p99_ns=values[max(0,(99*len(values)+99)//100-1)], min_ns=values[0], max_ns=values[-1]))
    write(a.out/'scale-retained-distributions.csv', tails, ['repeat','function','form','context_switched','retained','median_ns','p95_ns','p99_ns','min_ns','max_ns'])
    if boundaries:
        write(a.out/'scale-boundary-samples.csv', boundaries, list(boundaries[0]))
        grouped = collections.defaultdict(list)
        for r in boundaries:
            if r['context_switched'] == '0': grouped[r['repeat'],r['function'],r['form'],int(r['child_calls'])].append(r)
        summary = []
        for (repeat,function,form,child_calls), values in sorted(grouped.items()):
            summary.append(dict(repeat=repeat,function=function,form=form,child_calls=child_calls,retained=len(values),
                parent_median_ns=statistics.median(int(r['ns']) for r in values),
                child_median_ns=statistics.median(int(r['child_ns']) for r in values),
                other_observed_median_ns=statistics.median(int(r['other_observed_ns']) for r in values)))
        write(a.out/'scale-boundary-summary.csv', summary, ['repeat','function','form','child_calls','retained','parent_median_ns','child_median_ns','other_observed_median_ns'])
    aggregate = collections.defaultdict(collections.Counter)
    counters = ['entries','exits','selected','completed','overwritten','unpaired','migrated','read_failed','omitted','retained']
    for r in counts:
        key = r['repeat'], r['arm'], r['function']
        for field in counters: aggregate[key][field] += int(r[field])
    totals = [dict(repeat=repeat, arm=arm, function=name, **values) for (repeat,arm,name),values in sorted(aggregate.items())]
    write(a.out/'scale-counter-totals.csv', totals, ['repeat','arm','function',*counters])
    # Keep all nonzero CPU/window counter cells; zero-function totals above
    # remain explicit. Complete zero CPU/window rows stay in compressed raw.
    nonzero = [r for r in counts if any(int(r[field]) for field in counters)]
    for name, values in [('scale-counts', nonzero), ('scale-admissions', offers), ('scale-matched-classes', classes)]:
        for old in a.out.glob(name+'-[0-9][0-9].csv'): old.unlink()
        if not values: continue
        fields = list(values[0]); part = []; index = 0; size = 0
        for value in values:
            encoded = io.StringIO(); csv.DictWriter(encoded, fields).writerow(value)
            if part and size + len(encoded.getvalue().encode()) > 850000:
                write(a.out/(name+f'-{index:02d}.csv'), part, fields); index += 1; part = []; size = 0
            part.append(value); size += len(encoded.getvalue().encode())
        if part: write(a.out/(name+f'-{index:02d}.csv'), part, fields)
    summary = dict(KVM_guests=len(boots), requested_functions=len(scope), offered_functions=len(observed_names),
        active_functions=sum(r['active'] for r in functions), native_sampled_functions=sum(r['native_retained']>0 for r in functions),
        compiled_sampled_functions=sum(r['compiled_retained']>0 for r in functions),
        input_matched_functions=sum(r['matched_classes']>0 for r in functions),
        retained_call_samples=sum(samples_by_name.values()), observer_recursion_misses=sum(int(r['recursion_misses']) for r in losses), workload_windows=len(jobs), errors=0)
    write(a.out/'scale-summary.csv', [summary], list(summary))
    if task_domain:
        from scale_task_report import syscall_windows
        syscall_windows(a.raw, a.out, offered, boots)
    if any(row['job'] == 'timers' for row in jobs):
        from scale_timer_report import timer_windows
        timer_windows(a.raw, a.out, boots)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
