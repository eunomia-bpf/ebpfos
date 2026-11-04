#!/usr/bin/env python3
"""Measure RT's complete published handoff under fixed workloads.

No Linux source is compiled or searched here. All replacement objects and
authority tables are the already linked RT artifacts. Automatic controller
timestamps remain raw; optional observed arms use the existing reservoir sampler.
"""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'archive/experiments/rt-live'))
from component_run import guest, packed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['handoff', 'foundation-run', 'image', 'sdk', 'work', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--arm', action='append', choices=['native-counted', 'compiled-counted',
                   'native-plain', 'compiled-plain', 'native-observed', 'compiled-observed'],
                   help='select an observation arm; default runs both')
    p.add_argument('--repeat', type=int, default=1,
                   help='independent guest repetitions; reverse arm order on odd repetitions')
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    inputs, source = work / 'inputs', work / 'source'
    inputs.mkdir(parents=True)
    source.mkdir()
    out.mkdir(parents=True, exist_ok=True)
    rows = json.loads(gzip.decompress((a.handoff / 'current-functions.json.gz').read_bytes()))
    packed(out / 'host-manifest.json.gz', json.dumps(rows, indent=2).encode())
    functions = []
    archive = a.handoff / 'inputs.zip'
    if not archive.is_file():
        archive = a.handoff / 'runtime-inputs.zip'
    with zipfile.ZipFile(archive) as z:
        for name in ['experiments/rt-live/ondemand_switch.cpp',
                     'experiments/rt-live/function_entries.h',
                     'experiments/rt-live/function_entries.bpf.c',
                     'experiments/rt-live/workload.sh', 'tools/componentizer/idioms/field_authority.h']:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            member = next((prefix + name for prefix in ['source/', 'runtime-source/']
                           if prefix + name in z.namelist()), None)
            if member is not None:
                path.write_bytes(z.read(member))
            else:
                with zipfile.ZipFile(a.handoff / 'image-inputs.zip') as image_inputs:
                    path.write_bytes(image_inputs.read('frozen/' + name))
        for index, row in enumerate(rows):
            item = dict(row)
            for key, filename in [('object', 'component.o'), ('fields', 'fields.tsv')]:
                name = 'artifact-' + str(index) + '-' + filename
                original = Path(row[key]).resolve()
                member = 'canonical-triples/' + row['function'] + '/' + filename
                if member in z.namelist():
                    (inputs / name).write_bytes(z.read(member))
                elif original.is_file():
                    os.link(original, inputs / name)
                else:
                    member = 'offered-triples/' + row['function'] + '/' + filename
                    (inputs / name).write_bytes(z.read(member))
                item[key] = '/' + name
            functions.append(item)
    controller_inputs = a.handoff / 'controller-build-inputs.zip'
    if controller_inputs.is_file():
        with zipfile.ZipFile(controller_inputs) as z:
            for name in ['field_authority.o', 'field_authority_load.o', 'libbpf.a']:
                member = next(n for n in z.namelist() if n.endswith('/' + name))
                (inputs / name).write_bytes(z.read(member))
    with tarfile.open(a.foundation_run / 'executed-tools.tar.gz', 'r|gz') as t:
        for m in t:
            if m.isfile() and (m.name == 'inputs/scheduler-load' or
                    (not controller_inputs.is_file() and m.name in
                     ['inputs/field_authority.o', 'inputs/field_authority_load.o', 'inputs/libbpf.a'])):
                (inputs / Path(m.name).name).write_bytes(t.extractfile(m).read())
    own = ['controller.cpp', 'bench.c', 'invalid.bpf.c', 'coverage/hits.bpf.c',
           'overhead/reservoir.bpf.c']
    own += [str(p.relative_to(ROOT / 'archive/experiments/eval'))
            for p in sorted((ROOT / 'archive/experiments/eval').rglob('*.h'))]
    for name in own:
        path = source / 'archive/experiments/eval' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / 'archive/experiments/eval' / name).read_bytes())
    (source / 'experiments/rt-live/function_entries_observe.h').write_bytes(
        (ROOT / 'experiments/rt-live/function_entries_observe.h').read_bytes())
    (inputs / 'functions.json').write_text(json.dumps(functions, indent=2))
    (inputs / 'workload').write_bytes((source / 'experiments/rt-live/workload.sh').read_bytes())
    sdk = a.sdk.resolve()
    includes = ['-I' + str(sdk / d) for d in ['include/uapi', 'tools/include', 'tools/lib']]
    defines = ['-DRT_ENTRY_CAPACITY=' + str(len(rows)), '-DRT_INDEPENDENT_OBJECTS']
    llvm = shlex.split(subprocess.check_output(['llvm-config-18', '--link-static', '--ldflags',
                                               '--system-libs', '--libs', 'support'], text=True))
    builds = [('controller', ['clang++-18', '-static', '-O2', '-std=c++17', *defines, *includes,
                              '-I/usr/lib/llvm-18/include', source / 'experiments/eval/controller.cpp',
                              inputs / 'field_authority.o', inputs / 'field_authority_load.o',
                              inputs / 'libbpf.a', *llvm, '-lelf', '-lz', '-lzstd']),
              ('bench', ['gcc', '-static', '-O2', '-Wall', '-Wextra', source / 'experiments/eval/bench.c'])]
    for label, path in [('manager.o', 'experiments/rt-live/function_entries.bpf.c'),
                        ('invalid.o', 'experiments/eval/invalid.bpf.c'),
                        ('hits.o', 'experiments/eval/coverage/hits.bpf.c'),
                        ('observer.o', 'experiments/eval/overhead/reservoir.bpf.c')]:
        builds.append((label, ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', *defines,
                               *includes, '-I/usr/include/x86_64-linux-gnu', '-c', source / path]))
    dependencies = set()
    for label, argv in builds:
        argv += ['-MD', '-MF', work / (label + '.d'), '-o', inputs / label]
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True)
        packed(out / (label + '-build.log.gz'), json.dumps(dict(argv=argv, rc=r.returncode)).encode()
               + b'\n' + r.stdout + r.stderr)
        r.check_returncode()
        dependencies.update(Path(x).resolve() for x in shlex.split(
            (work / (label + '.d')).read_text().replace('\\\n', ' ').split(':', 1)[1]))
    with tarfile.open(out / 'built-source.tar.gz', 'w:gz') as t:
        for path in sorted(dependencies | {Path(__file__).resolve(),
                                            ROOT / 'experiments/rt-live/component_run.py',
                                            *sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):
            t.add(path, arcname=str(path).lstrip('/'), recursive=False)
    canonical = {r['function'] for r in csv.DictReader(
        (ROOT / 'experiments/m2-busybox-set/canonical-executed.tsv').open(), delimiter='\t')}
    packed(out / 'cohort-labels.csv.gz', ('function,module,canonical_BusyBox_member\n' + ''.join(
        r['function'] + ',' + r['module'] + ',' + str(int(r['function'] in canonical)) + '\n'
        for r in rows)).encode())
    packed(out / 'compiler-versions.txt.gz', subprocess.check_output(['clang++-18', '--version'])
           + subprocess.check_output(['gcc', '--version']))
    packed(out / 'method.json.gz', json.dumps(dict(argv=sys.argv, installed_functions=len(rows),
           versions='unchanged already linked artifacts in two independent loaded copies',
           observation='all selected entries, per fixed workload windows; includes background events',
           new_policy=False, new_timing_study=any(x.endswith('-observed') for x in a.arm or []),
           span_sampling='existing full-run per-CPU reservoir; observers remain in spans',
           repetitions=a.repeat, capacity=len(rows)), indent=2).encode())
    files = {p.name: p for p in inputs.iterdir() if p.is_file()
             and p.name not in ['field_authority.o', 'field_authority_load.o', 'libbpf.a']}
    arms = a.arm or ['native-counted', 'compiled-counted']
    for repetition in range(a.repeat):
      for arm in arms if repetition % 2 == 0 else reversed(arms):
        mode, observation = arm.split('-')
        group = out if a.repeat == 1 else out / ('repeat-%02d' % repetition)
        run_work = work / 'runs' if a.repeat == 1 else work / 'runs' / ('repeat-%02d' % repetition)
        launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
                  'RT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_JOB_COUNTS=1 '
                  '/bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '
                  + mode + ' ' + observation + ' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
        packed(group / (arm + '-launch.sh.gz'), launch.encode())
        guest(run_work / arm, group, a.image.resolve(), files, launch, arm)
        base = group / arm
        rc = int(gzip.decompress((base / 'controller.rc.gz').read_bytes()))
        if rc:
            raise RuntimeError('Controller rc=' + str(rc) + '; retain ' + str(base))
        summary = json.loads(gzip.decompress((base / 'summary.json.gz').read_bytes()))
        print(json.dumps(dict(repetition=repetition, arm=arm, controller_rc=rc, **summary)), flush=True)
        if summary['errors']:
            raise RuntimeError('Retain failed guest: ' + str(base))


if __name__ == '__main__':
    main()
