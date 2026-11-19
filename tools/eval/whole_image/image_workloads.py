"""Compare workloads in separate native, AOT or entry-linked KVM boots.

This consumes prepared images or a prepared entry transaction. A successful
partial transaction does not establish whole-kernel execution. Timings keep
the workload's own measurement window and include all work in that window.
"""
import argparse
import csv
from decimal import Decimal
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
    aot = 'aot_image' in config or 'aot_images' in config
    aot_images = config.get('aot_images', {'aot': config.get('aot_image')})
    files = {name: Path(path).resolve() for name, path in config.get('files', {}).items()}
    transaction_files = {}
    if not aot:
        bundle = Path(config['bundle']).resolve()
        transaction_files['image-link'] = Path(config['loader']).resolve()
        # Measurement can expand the producer manifest into its reserved
        # image/ namespace. Those are still transaction inputs, so preserve
        # that exact selection and keep them out of native comparison arms.
        declared = {name: path for name, path in files.items() if name.startswith('image/')}
        files = {name: path for name, path in files.items() if name not in declared}
        manifest = config.get('files_manifest')
        if not manifest and not declared and (bundle/'files.json').is_file():
            manifest = bundle/'files.json'
        if manifest:
            prepared = json.loads(Path(manifest).read_text())
            declared.update({'image/'+name: Path(path).resolve()
                             for name, path in prepared.items()})
        if manifest or declared:
            transaction_files.update(declared)
        else:
            transaction_files.update({'image/'+path.name: path for path in bundle.iterdir() if path.is_file()})
        # Export plans name objects and frames; live transactions also
        # consume the producer's member and operations sidecars.
        for name in ('functions.tsv', 'operations.tsv'):
            path = bundle/name
            if path.is_file():
                transaction_files['image/'+name] = path
    script = work/'workloads.sh'
    script.write_text(workload_script(config['workloads']))
    files['workloads.sh'] = script
    (raw/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    results, comparisons = [], []
    baselines = {} if aot else config.get('baseline_arms', {})
    arms = ['native', *aot_images] if aot else ['native', 'linked', *baselines]
    cycles = config.get('cycles', 3 if aot else 1)
    require_tsc = not aot or any('elapsed_column' in case or 'elapsed_field' in case
                                for case in config['workloads'])
    for cycle in range(cycles):
        if config.get('rotate_workloads'):
            cases = config['workloads']
            cases = cases[cycle % len(cases):] + cases[:cycle % len(cases)]
            script.write_text(workload_script(cases))
        outputs = {}
        for arm in arms[cycle % len(arms):] + arms[:cycle % len(arms)]:
            label = f'{cycle:02d}-{arm}' if aot else (f'c{cycle:02d}-{arm}' if cycles > 1 else arm)
            baseline = baselines.get(arm, {})
            launch = ['set -e', '/bin/busybox ln -s busybox /bin/sh', *config.get('setup', []),
                      *baseline.get('setup', [])]
            command = ['/bin/busybox', 'sh', '/workloads.sh']
            if arm == 'linked':
                command = ['/image-link', '--result', '/output/tiers.json',
                           *(['--keep-native'] if config.get('keep_native') else []),
                           *(['--module', config['module']] if config.get('module') else []),
                           *(['--cgroup', config['cgroup']] if config.get('cgroup') else []),
                           '/image/image.tsv', '--', *command]
            if aot:
                launch.append(shlex.join(command))
            else:
                launch += ['set +e', shlex.join(command)+' > /output/owner.stdout 2> /output/owner.stderr',
                           'status=$?', 'echo "$status" > /output/owner.rc', 'set -e',
                           *baseline.get('teardown', []), 'exit "$status"']
            # Only the linked arm needs the prepared transaction objects.
            arm_files = {**files, **transaction_files} if arm == 'linked' else files
            image = (config['native_image'] if arm == 'native' else aot_images[arm]) if aot else config['kernel_image']
            qemu_args = list(config.get('extra_qemu_args', ()))
            # A null backend hid device output from differential comparisons.
            # Capture each declared stream separately for every arm and cycle.
            captured = {}
            for index, argument in enumerate(qemu_args[:-1]):
                if argument != '-chardev':
                    continue
                backend, separator, options = qemu_args[index+1].partition(',')
                if backend != 'null':
                    continue
                name = next(item[3:] for item in options.split(',') if item.startswith('id='))
                path = raw/(label+'-chardev-'+name+'.bytes')
                captured[name] = path
                qemu_args[index+1] = 'file'+separator+options+',path='+str(path).replace(',', ',,')
            guest(work/label, raw, Path(image), arm_files, '\n'.join(launch)+'\n', label,
                  memory_mib=config.get('memory_mib', 2048), timeout_seconds=config.get('timeout_seconds', 300),
                  retire_staging=True, require_tsc=require_tsc,
                  kernel_args=config.get('kernel_args', ''), extra_qemu_args=qemu_args,
                  export_transport=config.get('export_transport') or None,
                  function_events=config.get('function_events'))

            def read(name):
                return gzip.decompress((raw/label/(name+'.gz')).read_bytes()).decode()

            status = int(read('launch.rc'))
            if status:
                raise RuntimeError(f'{label}: workload launch failed ({status}); raw output: {raw/label}')
            outputs[arm] = {'chardev:'+name: (path.read_bytes(), b'')
                            for name, path in captured.items()}
            for case in config['workloads']:
                name = case['name']
                status = int(read(name+'.rc'))
                if status:
                    raise RuntimeError(label+': workload failed: '+name)
                row = dict(cycle=cycle, arm=arm, workload=name)
                if aot:
                    row.update(mode=config['mode'], operations=case.get('operations', ''),
                               nanoseconds='', ns_per_operation='', unit=case.get('unit', ''))
                else:
                    row.update(returncode=status, nanoseconds='', operations=case.get('operations', ''),
                               ns_per_operation='', unit=case.get('unit', ''), coverage=config['coverage'])
                data = read(name+'.stdout')
                outputs[arm][name] = (data, read(name+'.stderr'))
                if 'elapsed_column' in case or 'elapsed_field' in case:
                    timing = read(case['timing_csv']) if 'timing_csv' in case else data
                    reader = csv.DictReader if 'elapsed_field' in case else csv.reader
                    records = list(reader(io.StringIO(timing)))
                    if len(records) != 1:
                        raise ValueError('timed workload must emit one CSV row: ' + name)
                    column = case.get('elapsed_field', case.get('elapsed_column'))
                    scale = {'nanoseconds':1, 'microseconds':1000, 'milliseconds':1000000, 'seconds':1000000000}[case.get('elapsed_unit','nanoseconds')]
                    row['nanoseconds'] = int(Decimal(records[0][column])*scale)
                    if case.get('operations'):
                        row['ns_per_operation'] = row['nanoseconds']/case['operations']
                results.append(row)
        for arm in arms[1:]:
            for case in [*config['workloads'], *(dict(name='chardev:'+name) for name in captured)]:
                comparison = dict(cycle=cycle)
                if not aot or len(aot_images) > 1:
                    comparison['arm'] = arm
                native_out, native_err = outputs['native'][case['name']]
                linked_out, linked_err = outputs[arm][case['name']]
                comparison.update(workload=case['name'],
                                  matched=(compare_output(case, native_out, linked_out) and
                                           native_err == linked_err))
                if not aot:
                    comparison['coverage'] = config['coverage']
                comparisons.append(comparison)
    for name, rows in [('timings.csv', results), ('comparison.csv', comparisons)]:
        with (raw/name).open('w') as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            writer.writeheader();writer.writerows(rows)
    if not all(r['matched'] for r in comparisons):
        raise RuntimeError('AOT/native output mismatch; raw results retained' if aot else
                           'native and linked workload outputs differ; see comparison.csv')
    return (comparisons, results) if aot else (results, comparisons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='wk-workloads-', dir='/var/tmp') as temporary:
        run(json.loads(args.config.read_text()), args.out, Path(temporary))


if __name__ == '__main__':
    main()
