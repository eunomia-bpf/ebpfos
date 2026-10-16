#!/usr/bin/env python3
"""Measure the admitted 282-entry handoff on its matching catalog image.

This reuses the ordinary cohort transport and frozen RT source/authority
objects. It neither compiles nor searches a whole kernel image.
"""
import argparse
import gzip
import json
from pathlib import Path
import sys

from cohort_run import prepare
from component_run import guest, packed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['handoff', 'source-handoff', 'image', 'sdk', 'libbpf',
                 'scheduler-load', 'work', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    handoff = a.handoff.resolve()
    # The new arrival manifest and unchanged runtime tools have distinct
    # handoffs. Keep both, without copying the shared tool archive.
    staging = work / 'handoff'
    staging.mkdir(parents=True)
    (staging / 'inputs.zip').symlink_to(a.source_handoff.resolve() / 'inputs.zip')
    (staging / 'current-functions.json.gz').write_bytes(
        (handoff / 'current-functions.json.gz').read_bytes())
    a.handoff = staging
    inputs, rows = prepare(a)
    packed(out / 'catalog-cohort-run.py.gz', Path(__file__).read_bytes())
    packed(out / 'method.json.gz', json.dumps(dict(
        argv=sys.argv, manifest_handoff=str(handoff),
        source_handoff=str(a.source_handoff.resolve()),
        installed_functions=len(rows),
        versions='unchanged admitted graphs in two independent copies',
        fixed_job_counters=True, span_functions=['get_next_ino', 'has_pid_permissions'],
        span_phase=2, background_events_in_windows=True, new_policy=False,
    ), indent=2).encode())
    files = {p.name: p for p in inputs.iterdir() if p.is_file()
             and p.name not in ['field_authority.o', 'field_authority_load.o']}
    plans = [(Path('ordinary/repeat-00'), ['native-plain', 'compiled-plain']),
             (Path('ordinary/repeat-01'), ['compiled-plain', 'native-plain']),
             (Path('coverage'), ['native-counted', 'compiled-counted']),
             (Path('observed'), ['native-observed', 'compiled-observed'])]
    for group, arms in plans:
        for arm in arms:
            mode, observation = arm.split('-')
            launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
                      'RT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_JOB_COUNTS=1 '
                      'EV_OBSERVE_FUNCTION=get_next_ino,has_pid_permissions '
                      '/bin/busybox taskset -c 0 /controller /functions.json '
                      '/manager.o /observer.o ' + mode + ' ' + observation +
                      ' > /output/controller.log 2>&1\n'
                      'echo $? > /output/controller.rc\n')
            packed(out / group / (arm + '-launch.sh.gz'), launch.encode())
            guest(work / 'runs' / group / arm, out / group,
                  a.image.resolve(), files, launch, arm)
            base = out / group / arm
            rc = int(gzip.decompress((base / 'controller.rc.gz').read_bytes()))
            summary = json.loads(gzip.decompress((base / 'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group), arm=arm,
                                  controller_rc=rc, **summary)), flush=True)
            if rc or summary['errors']:
                raise RuntimeError('Retain failed guest: ' + str(base))


if __name__ == '__main__':
    main()
