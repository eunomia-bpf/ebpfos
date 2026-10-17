#!/usr/bin/env python3
"""Serialize a matching-image scoped rerun after its predecessor is published."""
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from publication import published, submit


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value, sort_keys=True).encode(), mtime=0))


def ready(previous, repository=ROOT):
    """Use the existing audited-result publication receipt, not process exit."""
    previous = Path(previous)
    if not all((previous / name).is_file() for name in
               ('result.json.gz', 'audit.json.gz', 'intermediate-retirement.json.gz')):
        return False
    receipt = json.loads(gzip.decompress((previous / 'intermediate-retirement.json.gz').read_bytes()))
    return published(repository, receipt['pushed_evidence'])


def active_status(repository, record, analysis):
    """Advance the active cohort without replacing the preceding verdicts."""
    status = repository / 'experiments/wk-whole-kernel/STATUS.md'
    if not status.is_file():
        return None
    lines = status.read_text().splitlines()
    index = next((i for i, line in enumerate(lines)
                  if line.startswith(('Active BusyBox ', 'Pending scoped BusyBox:'))), None)
    queue = '' if index is None else lines[index].partition(' Serial queue:')[2]
    queue = queue.partition(' Root compilation:')[0]
    image = record['inputs'].get(
        str(Path(record['kernel_build']) / 'arch/x86/boot/bzImage'), record['kernel_build'])
    line = (f"Active BusyBox `{Path(record['raw']).name.split('-')[-1]}`: "
            f"compiler `{record['revision'][:9]}`, image `{image[:12]}`; "
            "compilation/own-body/closure pending. "
            f"[Launch/CSV](../../{analysis.relative_to(repository)}). "
            "Preceding admitted eBPF support retained; configuration/limits unchanged.")
    if queue:
        line += ' Serial queue:' + queue
    if index is None:
        index = next((i for i, text in enumerate(lines)
                      if text.startswith('Scoped open boundary BusyBox:')), len(lines))
        lines.insert(index, line)
    else:
        lines[index] = line
    status.write_text('\n'.join(lines) + '\n')
    return status


def launch(plan, repository=ROOT):
    if 'previous_raw' not in plan:
        receipt = Path(plan['previous_launch_receipt'])
        if not receipt.is_file():
            return None
        predecessor = json.loads(gzip.decompress(receipt.read_bytes()))
        plan = dict(plan, previous_raw=str(repository / predecessor['raw']))
    if not ready(plan['previous_raw'], repository):
        return None
    for name, expected in plan['inputs'].items():
        actual = hashlib.sha256(Path(name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError('queued input changed; retain the completed predecessor: ' + name)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    name = 'wk-busybox-open-scope-' + stamp
    raw = repository / 'results' / name
    build = Path(plan.get('build_parent', repository / '.build')) / name
    raw.mkdir(); build.mkdir(parents=True)
    definition = raw / 'candidate-definition.json.gz'
    definition.write_bytes(Path(plan['definition_json']).read_bytes())
    controller_source = Path(__file__).with_name('scoped.py').read_bytes()
    # Frozen controllers infer the repository from this established depth;
    # generated compiler tools may live deeper inside the lane build root.
    controller_path = repository / '.build/wk-whole-kernel' / (name+'-controller.py')
    controller_path.parent.mkdir(parents=True, exist_ok=True)
    controller_path.write_bytes(controller_source)
    (raw / 'controller.py.gz').write_bytes(gzip.compress(controller_source, mtime=0))
    argv = [sys.executable, '-P', str(controller_path),
            '--build', str(build), '--raw', str(raw), '--kernel-build', plan['kernel_build'],
            '--native-set', plan['native_set'], '--definition-json', str(definition),
            '--revision', plan['revision'], '--jobs', str(plan['jobs']),
            '--load-jobs', str(plan.get('load_jobs', plan['jobs'])),
            '--inventory-reader', plan['inventory_reader'],
            '--admitted-baseline', plan['previous_raw']]
    record = dict(plan, raw=str(raw.relative_to(repository)), build=str(build),
                  argv=argv, phase='queued image accepted; compilation and KVM pending',
                  compiled='pending', own_body_admitted='pending', closure_complete='pending',
                  whole_image_inputs_unchanged=True, entries_executed=False)
    packed(raw / 'launch-inputs.json.gz', record)
    analysis = repository / 'docs/history/wk-runs' / (name + '.md')
    extract = analysis.with_suffix('.csv')
    analysis.write_text(f'''# Serialized BusyBox image rerun

The preceding 1,012-root scoped check is audited and its analysis/CSV are pushed.
This rerun consumes the selected registered native ABI image with the same configuration,
four CPUs, 4,096 MiB and unchanged verifier budgets. It retains each tested root
and newly admitted support bodies from the preceding audited run as real eBPF
global callees; registered native edges satisfy other calls.
Admission and closure remain **pending**. Whole-image inputs remain unchanged.

Raw commands and input readback: `{record['raw']}/launch-inputs.json.gz`.
[Key inputs]({extract.name}). Compare final named verdicts to
`{Path(plan['previous_raw']).name}`; changed image/compiler/boundary do not
establish isolated causal attribution. No BusyBox entry execution is claimed.
''')
    with extract.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n'); writer.writerow(['metric', 'value'])
        writer.writerows((key, record[key]) for key in
                        ('revision', 'kernel_build', 'native_set', 'previous_raw', 'phase',
                         'compiled', 'own_body_admitted', 'closure_complete',
                         'whole_image_inputs_unchanged', 'entries_executed'))
        writer.writerows((path, digest) for path, digest in plan['inputs'].items())
    selected = [analysis, extract]
    status = active_status(repository, record, analysis)
    if status is not None:
        selected.append(status)
    submit(repository, [str(path.relative_to(repository)) for path in selected])
    with (build / 'controller.log').open('ab') as stream:
        controller = subprocess.Popen(argv, cwd=repository, stdin=subprocess.DEVNULL,
                                      stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
    output = repository / 'docs/history/wk-runs' / (name + '-result')
    publisher_argv = [sys.executable, '-P', str(repository / 'experiments/wk-busybox-open/publish_scoped.py'),
        '--raw', str(raw), '--out', str(output), '--build', str(build),
        '--previous-scoped', plan['previous_raw'], '--publish', '--watch']
    with (build / 'publisher.log').open('ab') as stream:
        publisher = subprocess.Popen(publisher_argv, cwd=repository, stdin=subprocess.DEVNULL,
                                     stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
    record.update(controller_pid=controller.pid, publisher_pid=publisher.pid)
    packed(raw / 'launch-processes.json.gz', record)
    return record


if __name__ == '__main__':
    plan_path = Path(sys.argv[1])
    receipt = plan_path.with_name(plan_path.stem + '-launched.json.gz')
    if receipt.exists():
        print('queued rerun already launched', flush=True)
        sys.exit(0)
    if plan_path.with_name(plan_path.stem + '-superseded.json.gz').exists():
        print('queued rerun superseded by a newer fixed check', flush=True)
        sys.exit(0)
    plan = json.loads(plan_path.read_text())
    while True:
        record = launch(plan)
        if record is not None:
            packed(receipt, record)
            print('launched scoped rerun ' + record['raw'], flush=True)
            break
        time.sleep(30)
