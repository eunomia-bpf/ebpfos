"""Run matching workloads in separate native and entry-linked KVM boots.

This consumes a prepared image transaction. A successful partial transaction
does not establish whole-kernel execution. Per-operation timings retain the
workload's own measurement window and include all work inside that window.
"""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shlex
import tempfile

from tools.kvm_guest import guest


def workload_script(cases):
    lines = ['#!/bin/busybox sh', 'failed=0']
    names = set()
    for case in cases:
        name = case['name']
        if not name or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in name):
            raise ValueError('workload name must be a simple file name')
        if name in names:
            raise ValueError('duplicate workload name: ' + name)
        names.add(name)
        command = shlex.join(case['argv'])
        lines += [f'{command} > /output/{name}.stdout 2> /output/{name}.stderr',
                  'status=$?', f'echo "$status" > /output/{name}.rc',
                  'if [ "$status" != 0 ]; then failed=1; fi']
    if not names:
        raise ValueError('empty workload set')
    return '\n'.join([*lines, 'exit "$failed"', ''])


def compare_output(case, native, linked):
    columns = case.get('stable_csv_columns')
    if columns is None:
        return native == linked
    a, b = (list(csv.reader(io.StringIO(data))) for data in (native, linked))
    return len(a) == len(b) and all([x[i] for i in columns] == [y[i] for i in columns]
                                  for x, y in zip(a, b))


def run(config, raw, work):
    raw, work = Path(raw).resolve(), Path(work).resolve()
    raw.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    bundle = Path(config['bundle']).resolve()
    files = {name: Path(path).resolve() for name, path in config.get('files', {}).items()}
    transaction_files = {'image-link': Path(config['loader']).resolve()}
    for path in bundle.iterdir():
        if path.is_file():
            transaction_files['image/'+path.name] = path
    script = work/'workloads.sh'
    script.write_text(workload_script(config['workloads']))
    files['workloads.sh'] = script
    (raw/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    results = []
    baselines = config.get('baseline_arms', {})
    arms = ['native', 'linked', *baselines]
    cycles = config.get('cycles', 1)
    for cycle, arm in ((cycle, arm) for cycle in range(cycles)
                       for arm in arms[cycle % len(arms):] + arms[:cycle % len(arms)]):
        label = f'c{cycle:02d}-{arm}' if cycles > 1 else arm
        baseline = baselines.get(arm, {})
        launch = ['set -e', '/bin/busybox ln -s busybox /bin/sh', *config.get('setup', []),
                  *baseline.get('setup', [])]
        command = ['/bin/busybox', 'sh', '/workloads.sh']
        if arm == 'linked':
            command = ['/image-link', '--result', '/output/tiers.json',
                       *(['--keep-native'] if config.get('keep_native') else []),
                       *(['--module', config['module']] if config.get('module') else []),
                       '/image/image.tsv', '--', *command]
        launch += ['set +e', shlex.join(command)+' > /output/owner.stdout 2> /output/owner.stderr',
                   'status=$?', 'echo "$status" > /output/owner.rc', 'set -e',
                   *baseline.get('teardown', []), 'exit "$status"']
        # Native Linux needs only the workload inputs. Staging thousands of
        # unused BPF objects bloats its initramfs and changes its free memory.
        arm_files = {**files, **transaction_files} if arm == 'linked' else files
        guest(work/label, raw, Path(config['kernel_image']), arm_files, '\n'.join(launch)+'\n', label,
              memory_mib=config.get('memory_mib', 2048), timeout_seconds=config.get('timeout_seconds', 300),
              retire_staging=True)

        def read(name):
            return gzip.decompress((raw/label/(name+'.gz')).read_bytes()).decode()

        status = int(read('launch.rc'))
        if status:
            raise RuntimeError(f'{label} workload owner failed ({status}); raw output: {raw/label}')
        for case in config['workloads']:
            row = dict(cycle=cycle, arm=arm, workload=case['name'], returncode=int(read(case['name']+'.rc')),
                       nanoseconds='', operations=case.get('operations', ''), ns_per_operation='',
                       unit=case.get('unit', ''), coverage=config['coverage'])
            data = read(case['name']+'.stdout')
            if 'elapsed_column' in case or 'elapsed_field' in case:
                timing = read(case['timing_csv']) if 'timing_csv' in case else data
                reader = csv.DictReader if 'elapsed_field' in case else csv.reader
                records = list(reader(io.StringIO(timing)))
                if len(records) != 1:
                    raise ValueError('timed workload must emit one CSV row: ' + case['name'])
                column = case['elapsed_field'] if 'elapsed_field' in case else case['elapsed_column']
                row['nanoseconds'] = int(records[0][column])
                if case.get('operations'):
                    row['ns_per_operation'] = row['nanoseconds']/case['operations']
            results.append(row)
    comparisons = []
    for cycle in range(cycles):
        for arm in arms[1:]:
            for case in config['workloads']:
                def output(which):
                    label = f'c{cycle:02d}-{which}' if cycles > 1 else which
                    return gzip.decompress((raw/label/(case['name']+'.stdout.gz')).read_bytes()).decode()
                comparisons.append(dict(cycle=cycle, arm=arm, workload=case['name'],
                    matched=compare_output(case, output('native'), output(arm)), coverage=config['coverage']))
    for name, rows in [('timings.csv', results), ('comparison.csv', comparisons)]:
        with (raw/name).open('w') as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            writer.writeheader();writer.writerows(rows)
    if not all(r['matched'] for r in comparisons):
        raise RuntimeError('native and linked workload outputs differ; see comparison.csv')
    return results, comparisons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='wk-workloads-', dir='/var/tmp') as temporary:
        run(json.loads(args.config.read_text()), args.out, Path(temporary))
