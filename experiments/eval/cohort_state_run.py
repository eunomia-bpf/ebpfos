#!/usr/bin/env python3
"""Sweep mapping limits across live full-cohort code restoration in one process."""
import argparse
import gzip
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'archive/experiments/rt-live'))
from component_run import guest, packed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['foundation-run', 'image', 'sdk', 'work', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    inputs, source = work / 'inputs', work / 'source'
    inputs.mkdir(parents=True, exist_ok=True)
    source.mkdir(exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    names = {'controller', 'manager.o', 'invalid.o', 'bench', 'scheduler-load', 'workload',
             'body-original.o', 'body-original.tsv', 'body-revised.o', 'body-revised.tsv',
             'faulty.json', 'faulty.o', 'faulty.tsv', 'functions-identical.json',
             'functions-original-first.json'}
    with tarfile.open(a.foundation_run / 'executed-tools.tar.gz', 'r|gz') as t:
        for m in t:
            if not m.isfile():
                continue
            if m.name.startswith('inputs/') and (Path(m.name).name in names or Path(m.name).name.startswith(('artifact-', 'body-'))):
                (inputs / Path(m.name).name).write_bytes(t.extractfile(m).read())
            elif m.name == 'source/experiments/rt-live/function_entries.h':
                dest = work / m.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(t.extractfile(m).read())
    for name in ['safety/cohort_state.c', 'usefulness/lifecycle.h',
                 'coverage/catalog_state_hits.bpf.c']:
        dest = source / 'archive/experiments/eval' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / 'archive/experiments/eval' / name).read_bytes())
    sdk = a.sdk.resolve()
    includes = ['-I' + str(sdk / d) for d in ['include/uapi', 'tools/include', 'tools/lib']]
    builds = [
        ('lifecycle-bench', ['gcc', '-static', '-O2', '-Wall', '-Wextra',
                             source / 'experiments/eval/safety/cohort_state.c']),
        ('hits.o', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                    '-DRT_ENTRY_CAPACITY=339', *includes, '-I/usr/include/x86_64-linux-gnu',
                    '-c', source / 'experiments/eval/coverage/catalog_state_hits.bpf.c'])]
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
    packed(out / 'compiler-versions.txt.gz', subprocess.check_output(['clang-18', '--version'])
           + subprocess.check_output(['gcc', '--version']))
    packed(out / 'method.json.gz', json.dumps(dict(argv=sys.argv,
           selected_function='is_mergeable_anon_vma', installed_functions=339,
           foundation='unchanged EV39 context8459 controller/manager/all 339 source bodies/authority tables/faulty body',
           new_client='eight retained three-page regions, six parent/child COW phases, allocation-limit sweep before/after code restoration and source repair',
           policy='existing full-C-source proposal, no new policy change',
           pressure='lower vm.max_map_count after fragmentation to initial total plus eight; eight one-page allocation probes per pressure/after-code/source-repair phase',
           recovery='resource error triggers native-code restoration, then ordinary mprotect repair',
           counter='counted arms only, capacity339, exact ev-state parent comm, entry counts only; all other338 unobserved',
           order={'repeat-00': ['native', 'identical', 'policy'],
                  'repeat-01': ['policy', 'identical', 'native']}), indent=2).encode())
    plans = [(Path('ordinary/repeat-00'), k + '-plain')
             for k in ['native', 'identical', 'policy']]
    plans += [(Path('ordinary/repeat-01'), k + '-plain')
              for k in ['policy', 'identical', 'native']]
    plans += [(Path('coverage'), k + '-counted') for k in ['native', 'policy']]
    for group, arm in plans:
        base = out / group / arm
        if (base / 'summary.json.gz').exists():
            summary = json.loads(gzip.decompress((base / 'summary.json.gz').read_bytes()))
            if int(gzip.decompress((base / 'controller.rc.gz').read_bytes())) or summary['errors']:
                raise RuntimeError('Retain failed guest: ' + str(base))
            print(json.dumps(dict(reused=True, group=str(group), arm=arm, **summary)), flush=True)
            continue
        kind, mode = arm.split('-')
        files = {p.name: p for p in inputs.iterdir() if p.is_file()}
        files['functions.json'] = inputs / ('functions-identical.json' if kind == 'identical'
                                            else 'functions-original-first.json')
        launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
                  'RT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_ONE_WORKLOAD_ROUND=1 EV_OBSERVE_FUNCTION=is_mergeable_anon_vma '
                  '/bin/busybox taskset -c 0 /controller /functions.json /manager.o /hits.o '
                  + ('native' if kind == 'native' else 'compiled') + ' ' + mode
                  + ' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
        packed(out / group / (arm + '-launch.sh.gz'), launch.encode())
        guest(work / 'runs' / group / arm, out / group, a.image.resolve(), files, launch, arm)
        base = out / group / arm
        rc = int(gzip.decompress((base / 'controller.rc.gz').read_bytes()))
        if rc:
            raise RuntimeError('Controller rc=' + str(rc) + '; retain ' + str(base))
        summary = json.loads(gzip.decompress((base / 'summary.json.gz').read_bytes()))
        print(json.dumps(dict(group=str(group), arm=arm, controller_rc=rc, **summary)), flush=True)
        if summary['errors']:
            raise RuntimeError('Retain failed guest: ' + str(base))


if __name__ == '__main__':
    main()
