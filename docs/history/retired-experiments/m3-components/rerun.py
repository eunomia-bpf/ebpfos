#!/usr/bin/env python3
"""Run the C++ component census against the coordinator's current canonical pin."""

import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())


def snapshot_pin(canonical, run):
    pin = json.loads(canonical.read_text())
    functions = run / 'busybox.tsv'
    shutil.copyfile(canonical.parent / pin['functions'], functions)
    # The captured pin must resolve its own list after the next canonical repin.
    pin['functions'] = functions.name
    (run / 'canonical.json').write_text(json.dumps(pin, indent=2) + '\n')
    return pin, functions


def write_census(pin, run, out, before, after, fields):
    # Per-component membership lists already live in the manifest and TSVs.
    before = {key: value for key, value in before.items() if type(value) is int}
    after = {key: value for key, value in after.items() if type(value) is int}
    delta = {key: value - before[key] for key, value in after.items()
             if key in before and value != before[key]}
    record = {'cohort': pin['cohort'], 'kernel_gitlink': pin['kernel_gitlink'],
              'ir': pin['ir'], 'btf': pin['btf'], 'elf': pin['vmlinux'],
              'raw': str(run.relative_to(ROOT)) if run.is_relative_to(ROOT) else str(run),
              'summary': after, 'field_ownership': fields,
              'previous_summary': before, 'count_delta': delta,
              'note': 'Static census; deltas can reflect a changed image/cohort. '
                      'No composed running gain measured.'}
    (run / 'summary.json').write_text(json.dumps(record, indent=2) + '\n')
    (out / 'census.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({'cohort': pin['cohort'], 'summary': after, 'count_delta': delta}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical', type=Path,
                        default=ROOT / 'experiments/m2-busybox-set/canonical.json')
    parser.add_argument('--work', type=Path, default=ROOT / '.build/m3-cpp-port')
    parser.add_argument('--inputs', type=Path,
                        default=ROOT / '.build/m3-discovery-inputs')
    parser.add_argument('--out', type=Path, default=ROOT / 'experiments/m3-components')
    parser.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    work, inputs, out, run = (p.resolve() for p in
                              (args.work, args.inputs, args.out, args.run))
    for directory in (work, inputs, out, run):
        directory.mkdir(parents=True, exist_ok=True)
    # Keep only the small measured list with raw results, not the IR or image.
    pin, functions = snapshot_pin(args.canonical, run)
    before = {}
    if (out / 'manifest.json.gz').exists():
        with gzip.open(out / 'manifest.json.gz', 'rt') as stream:
            before = json.load(stream)['summary']

    def invoke(name, command, env=None):
        print(name, flush=True)
        with (run / (name + '.log')).open('w') as log:
            subprocess.run([str(value) for value in command], cwd=ROOT,
                           env=env, stdout=log, stderr=subprocess.STDOUT, check=True)

    for name, script, target in (
        ('build-ownership', 'tools/ownership/build-ir-pass.sh', work / 'ownership.so'),
        ('build-inventory', 'tools/componentizer/plan/build.sh', work / 'inventory.so'),
        ('build-discovery', 'tools/componentizer/discovery/build.sh', work / 'discover'),
        ('build-btf', 'tools/ownership/build-btf-tools.sh', work),
    ):
        invoke(name, ['sh', script, target])
    for name, plugin, variables in (
        ('ownership', 'ownership.so', {'E2_WHOLE_IR': '1',
                                     'E2_OWNERSHIP_DIR': str(inputs / 'ownership')}),
        ('ops-callback', 'inventory.so', {'P_PLAN_DIR': str(inputs / 'ops-callback')}),
    ):
        facts = inputs / name
        facts.mkdir(exist_ok=True)
        # Each pass names facts after the IR source filename. Clear prior M3
        # facts so a changed pin cannot silently merge two image inventories.
        for path in facts.glob('*.tsv'):
            path.unlink()
        invoke(name, ['opt', '-load-pass-plugin=' + str(work / plugin),
                      '-passes=default<O0>', '-disable-output', pin['ir']],
               {**os.environ, **variables})
    manifest = work / 'manifest.json'
    invoke('discovery', [work / 'discover', '--ownership', inputs / 'ownership',
                        '--ops', inputs / 'ops-callback', '--btf', pin['btf'],
                        '--elf', pin['vmlinux'], '--busybox', functions,
                        '--out', manifest])
    field_summary = run / 'field-summary.json'
    invoke('field-ownership', [work / 'field-ownership', '--manifest', manifest,
                             '--btf', pin['btf'], '--elf', pin['vmlinux'],
                             '--out', out / 'field-ownership.tsv',
                             '--summary', field_summary])
    with manifest.open('rb') as source, (out / 'manifest.json.gz').open('wb') as dest:
        with gzip.GzipFile(filename='', mode='wb', fileobj=dest, mtime=0) as compressed:
            shutil.copyfileobj(source, compressed)
    invoke('report', [sys.executable, 'tools/componentizer/discovery/report.py',
                      out / 'manifest.json.gz', out])
    invoke('field-report', [sys.executable, 'tools/componentizer/discovery/field_report.py',
                            '--summary', field_summary, '--manifest', out / 'manifest.json.gz',
                            '--btf', pin['btf'], '--elf', pin['vmlinux'],
                            '--out', out / 'FIELD-OWNERSHIP.md'])
    write_census(pin, run, out, before, json.loads(manifest.read_text())['summary'],
                 json.loads(field_summary.read_text()))


if __name__ == '__main__':
    main()
