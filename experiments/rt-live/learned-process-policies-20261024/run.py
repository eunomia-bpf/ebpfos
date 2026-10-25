#!/usr/bin/env python3
"""Freeze process choices from pilot blocks, then price separate validation blocks."""
import argparse
import gzip
import json
import subprocess
import zipfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--work', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--runs', nargs='+', choices=['observed', 'priced-1', 'priced-2'],
               default=['observed', 'priced-1', 'priced-2'])
a = p.parse_args()
w, r = a.work.resolve(), a.out.resolve()
w.mkdir(parents=True, exist_ok=True)
r.mkdir(parents=True, exist_ok=True)

def run(label, argv):
    argv = list(map(str, argv))
    q = subprocess.run(argv, capture_output=True, text=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(
        dict(argv=argv, rc=q.returncode, stdout=q.stdout, stderr=q.stderr)).encode()))
    print(label, q.returncode, q.stdout[-400:], q.stderr[-1000:], flush=True)
    q.check_returncode()

protocol = dict(pilot_blocks=8, validation_blocks=24, samples_per_group_policy=16,
    warmup_affinity='set to the first measured CPU before the warm-up sample',
    choices='lower pilot median; ties choose original; freeze before validation',
    comparisons=['native', 'unchanged', 'eager', 'per-process', 'reverse'],
    primary='per-block selected completion / fastest uniform native, unchanged or eager completion',
    uncertainty='20000 paired-block bootstrap medians, percentile 95% interval',
    priced_runs=['priced-1', 'priced-2'], observers_in_priced_runs=False,
    limitations='pilot work charged separately; no universal policy catalogue or profitable deployment claim')
(r / 'protocol.json.gz').write_bytes(gzip.compress(json.dumps(protocol).encode()))

inputs = w / 'inputs'
prefix = '.build/rt-distinct-components-image-20261018-01/owner-alias/workload/'
with zipfile.ZipFile('results/rt-owner-alias-20261019-01/inputs.zip') as archive:
    for member in archive.infolist():
        if not member.filename.startswith(prefix) or member.is_dir():
            continue
        relative = member.filename[len(prefix):]
        if (relative.startswith(('live-inputs/', 'build-inputs/')) or relative == 'shared.db'
                or relative in [f'compiled/entry/{i}/component/{name}'
                                for i in [1, 2, 5] for name in ['component.o', 'fields.tsv']]):
            target = inputs / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(member))
            target.chmod(0o755)
    catalogs = {}
    for label, index in [('original', 2), ('eager', 0)]:
        rows = json.loads(gzip.decompress(archive.read(
            prefix + f'catalogues/catalogs/version-{index}.json.gz')))
        for row in rows:
            for field in ['object', 'fields']:
                relative = str(Path(row[field])).split('/workload/', 1)[1].lstrip('/')
                row[field] = str(inputs / relative)
        path = w / (label + '-catalog.json')
        path.write_text(json.dumps(rows))
        catalogs[label] = path

source = Path('experiments/rt-live/sqlite-named/application.c')
for path in [source, Path('runtime/link/include/policy_selection.h')]:
    (r / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))
run('selector-controls', ['python3', '-m', 'unittest', 'runtime.tests.test_policy_selection'])
run('compiler-identity', ['clang-18', '--version'])
run('application-build', ['clang-18', '-O2', '-g', '-I' + str(inputs / 'build-inputs'),
    '-I' + str(inputs / 'build-inputs/sdk/include/uapi'),
    '-I' + str(inputs / 'build-inputs/sdk/tools/include'),
    '-I' + str(inputs / 'build-inputs/sdk/tools/lib'), source,
    '-Wl,-Bstatic', inputs / 'build-inputs/libbpf.a', '-lelf', '-lz', '-lzstd',
    '-Wl,-Bdynamic', '-L' + str(inputs / 'live-inputs'), '-l:libsqlite3.so.0',
    '-lm', '-lpthread', '-ldl', '-Wl,--dynamic-linker=/ld.so', '-Wl,-rpath,/',
    '-o', w / 'application'])

for label in a.runs:
    destination = w / (label + '-plan')
    args = ['python3', 'experiments/rt-live/sqlite-named/plan.py',
        '--image', inputs / 'live-inputs/bzImage',
        '--controller', '/var/tmp/rt-shared-mm-offer-retirement-20261023-01/controller',
        '--manager', inputs / 'live-inputs/manager.o',
        '--task-manager', inputs / 'live-inputs/task-manager.o',
        '--application', w / 'application', '--database', inputs / 'shared.db',
        '--original', catalogs['original'], '--eager', catalogs['eager'],
        '--out', destination, '--blocks', '32', '--learn-policies', '--open-retry',
        '--sqlite-cli', inputs / 'live-inputs/sqlite3', '--live-offers']
    if label == 'observed':
        args += ['--observer', inputs / 'live-inputs/observer.o']
    run(label + '-plan', args)
    path = destination / 'plan.json'
    plan = json.loads(path.read_text())
    for name in plan['files']:
        if (inputs / 'live-inputs' / name).is_file():
            plan['files'][name] = str(inputs / 'live-inputs' / name)
    commands = Path(plan['sessions'][0]['commands'])
    rows = [json.loads(line) for line in commands.read_text().splitlines()]
    # The archived SQLite loader and libc remain one coherent execution set.
    for row in rows:
        if row['op'] == 'spawn':
            row['argv'] = ['/ld.so', '--library-path', '/', *row['argv']]
    commands.write_text(''.join(json.dumps(row) + '\n' for row in rows))
    plan['native'] = '/ld.so --library-path / ' + plan['native']
    path.write_text(json.dumps(plan, indent=2))
    run(label, ['python3', 'tools/rt.py', 'run', '--plan', path,
        '--work', w / (label + '-guests'), '--out', r / label, '--guest-jobs', '1'])
