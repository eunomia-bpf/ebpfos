#!/usr/bin/env python3
"""Orchestrate C++ native cuts, typed entries and one BPF codegen per function.

No source, IR or ELF is generated or rewritten here. Execution and admission
are measured by the guest runner, never inferred from compiler outcomes.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import resource
import subprocess


def table(path):
    with Path(path).open(newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def write_table(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=('id', 'function', 'stage', 'reason', 'entry', 'object'),
                                delimiter='\t', lineterminator='\n', extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def execute(argv, log, env=None, timeout=180):
    with log.open('w') as errors:
        result = subprocess.run(list(map(str, argv)), stdout=subprocess.PIPE, stderr=errors,
                                text=True, env=env, timeout=timeout)
    log.with_suffix('.stdout').write_text(result.stdout)
    result.check_returncode()
    return result.stdout


def diagnostic(log, error):
    lines = log.read_text(errors='replace').splitlines() if log.exists() else []
    important = ('LLVM ERROR:', 'error:', 'Cannot select', 'unsupported', 'Not supported')
    return next((line.strip()[:500] for line in lines if any(word in line for word in important)),
                next((line.strip()[:500] for line in reversed(lines) if line.strip()), str(error)))


def cohort_rows(cfg, units):
    names = [row['function'] for row in table(cfg['cohort'])]
    if len(set(names)) != len(names):
        raise ValueError('duplicate function in cohort')
    inventory = {row['function']: row for row in table(units / 'functions.tsv')}
    return [dict(inventory.get(name, {'id': '', 'unit': ''}), function=name) for name in names]


def extract(cfg, work, out):
    units = work / 'units'
    units.mkdir(exist_ok=True)
    common = [cfg['splitter'], '--input', cfg['input'], '--out', units]
    execute(common, out / 'inventory.log', timeout=cfg.get('extract_timeout', 900))
    rows = cohort_rows(cfg, units)
    selection = work / 'selection.txt'
    selection.write_text(''.join(row['id'] + '\n' for row in rows if row['id']))
    execute([*common, '--selection-file', selection, '--cut-native-callees',
             '--native-addresses', cfg['native_addresses'],
             '--native-btf-functions', cfg['native_btf_functions'],
             *cfg.get('split_args', [])], out / 'extract.log',
            timeout=cfg.get('extract_timeout', 900))


def entry_command(cfg, source, output=None):
    return [cfg.get('opt', 'opt'), '-load-pass-plugin=' + cfg['entry_plugin'],
            '-passes=ebpfos-route-entry,verify', source,
            *(['-o', output] if output else ['-disable-output'])]


def entry_environment(cfg, name=None):
    env = {**os.environ, **cfg.get('env', {}), 'EBPFOS_ROUTE_BTF': cfg['btf']}
    env.pop('EBPFOS_ROUTE_SYMBOL', None)
    env.pop('EBPFOS_ROUTE_COHORT', None)
    if name:
        env['EBPFOS_ROUTE_SYMBOL'] = name
    return env


def inspect(cfg, work, out):
    """Whole-source entry coverage diagnostic; no object or execution count."""
    names = [row['function'] for row in table(cfg['cohort'])]
    selection = work / 'names.txt'
    selection.write_text('\n'.join(names) + '\n')
    env = entry_environment(cfg)
    env['EBPFOS_ROUTE_COHORT'] = str(selection)
    report = json.loads(execute(entry_command(cfg, cfg['input']), out / 'entry.log', env,
                                timeout=cfg.get('extract_timeout', 900)))
    (out / 'entries.json').write_text(json.dumps(report, indent=2) + '\n')
    failures = Counter(report[name]['error'] for name in names if 'error' in report[name])
    summary = {'cohort': len(names), 'entry_ready': len(names) - sum(failures.values()),
               'entry_failures': dict(failures), 'built': None, 'accepted': None,
               'loaded': None, 'running': None, 'compiled_calls': None, 'fallbacks': None,
               'note': 'Host LLVM entry diagnostic only; no BPF codegen or guest run.'}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


def build_one(row, cfg, work, out):
    result = dict(id=row['id'], function=row['function'], stage='extract', reason='', entry='', object='')
    folder = work / 'functions' / row['id'] if row['id'] else work / 'missing' / row['function']
    folder.mkdir(parents=True, exist_ok=True)
    log = out / ((row['id'] or row['function']) + '.log')
    try:
        if not row['unit'] or not Path(row['unit']).exists():
            result['reason'] = 'source unit missing from C++ cut'
            return result
        result['stage'] = 'entry'
        source = folder / 'entry.bc'
        report = json.loads(execute(entry_command(cfg, row['unit'], source), log,
                                    entry_environment(cfg, row['function'])))
        (out / (row['id'] + '-entry.json')).write_text(json.dumps(report, indent=2) + '\n')
        record = report[row['function']]
        if 'error' in record:
            result['reason'] = record['error']
            return result
        result['entry'] = record['entry']
        env = entry_environment(cfg, row['function'])
        # These are LLVM pass invocations, supplied by their owning lanes. No
        # synthetic probe entry, signature-dependent adapter or bytecode repair.
        for index, step in enumerate(cfg.get('steps', [])):
            result['stage'] = step['stage']
            target = folder / (str(index) + '.bc')
            step_log = out / (row['id'] + '-' + str(index) + '.log')
            log = step_log
            execute([cfg.get('opt', 'opt'),
                     *['-load-pass-plugin=' + plugin for plugin in step.get('plugins', [])],
                     '-passes=' + step['passes'], *step.get('args', []), source, '-o', target],
                    log, env, cfg.get('compile_timeout', 180))
            source.unlink()
            source = target
        result['stage'] = 'codegen'
        obj = work / 'objects' / (row['id'] + '.o')
        log = out / (row['id'] + '-codegen.log')
        execute([cfg.get('llc', 'llc'), '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                 *cfg.get('llc_args', []), source, '-o', obj], log, env,
                cfg.get('compile_timeout', 180))
        result.update(stage='built', object=str(obj))
    except (subprocess.SubprocessError, ValueError, KeyError, OSError) as error:
        result['reason'] = diagnostic(log, error)
    finally:
        if result['stage'] != 'built':
            (work / 'objects' / (row['id'] + '.o')).unlink(missing_ok=True)
        for path in folder.glob('*.bc'):
            path.unlink()
    return result


def build(cfg, work, out):
    (work / 'objects').mkdir(exist_ok=True)
    rows = cohort_rows(cfg, work / 'units')
    results = []
    with ThreadPoolExecutor(max_workers=min(cfg.get('jobs', 4), 4)) as pool:
        for row in pool.map(lambda row: build_one(row, cfg, work, out), rows):
            results.append(row)
            write_table(out / 'build.tsv', results)
            print(row['function'], row['stage'], flush=True)
    with (out / 'outcomes.tsv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=('function', 'first_failure_stage', 'first_failure', 'detail'),
                                delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for row in results:
            writer.writerow({'function': row['function'],
                             'first_failure_stage': '' if row['stage'] == 'built' else row['stage'],
                             'first_failure': '' if row['stage'] == 'built' else row['reason'],
                             'detail': row['reason']})
    summary = {'cohort': len(results), 'built': sum(r['stage'] == 'built' for r in results),
               'failures': dict(Counter(r['stage'] for r in results if r['stage'] != 'built')),
               'accepted': None, 'loaded': None, 'running': None,
               'compiled_calls': None, 'fallbacks': None}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


def run_guest(cfg, work, out):
    # S's runner receives exactly these objects; it must not compile a second
    # signature-dependent route or prefilter using the retired census.
    env = {**os.environ, **cfg.get('env', {}), 'UNIFIED_OBJECTS': str(work / 'objects'),
           'UNIFIED_BUILD_TABLE': str(out / 'build.tsv'), 'UNIFIED_OUT': str(out),
           'UNIFIED_COHORT': cfg['cohort'], 'UNIFIED_OUTCOMES': str(out / 'outcomes.tsv')}
    if not cfg.get('guest_command'):
        raise ValueError('direct-entry guest runner not configured; execution remains unmeasured')
    output = execute(cfg['guest_command'], out / 'guest-driver.log', env,
                     cfg.get('guest_timeout', 600))
    if cfg.get('report_command'):
        print(execute(cfg['report_command'], out / 'report.log', env), end='')
    return output


def round_run(cfg, work, out):
    if not cfg.get('guest_command'):
        raise ValueError('direct-entry guest runner not configured; execution remains unmeasured')
    extract(cfg, work, out)
    build(cfg, work, out)
    run_guest(cfg, work, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--phase', choices=('extract', 'inspect', 'build', 'run', 'round'), required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    cfg = json.loads(args.config.read_text())
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    {'extract': extract, 'inspect': inspect, 'build': build, 'run': run_guest, 'round': round_run}[args.phase](cfg, work, out)


if __name__ == '__main__':
    main()
