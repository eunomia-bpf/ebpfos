#!/usr/bin/env python3
"""Measure the retained filesystem body with a frozen controller."""
import argparse
import gzip
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'archive/experiments/rt-live'))
from component_run import guest, packed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source-run', 'image', 'sdk', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--repeat', type=int, default=2)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    inputs = work/'inputs'
    inputs.mkdir(parents=True)
    out.mkdir(parents=True, exist_ok=True)
    # Recover one complete earlier filesystem; never rebuild the controller
    # against another task's changing runtime sources.
    prefix = 'runs/ordinary/repeat-00/compiled-plain/compiled-plain-guest/fs/'
    for archive in ['executed-components.tar.gz', 'executed-tools.tar.gz']:
        with tarfile.open(a.source_run/archive, 'r|gz') as source:
            for member in source:
                if not member.isfile() or not member.name.startswith(prefix):
                    continue
                name = member.name[len(prefix):]
                if '/' in name or name in ['init', 'live-records-bench', 'records-bench', 'resource-bench', 'thread-bench']:
                    continue
                (inputs/name).write_bytes(source.extractfile(member).read())
    manifest = json.loads((inputs/'functions.json').read_bytes())
    row = next(r for r in manifest if r['function'] == 'vfs_statx_path')
    (inputs/'functions.json').write_text(json.dumps([row], indent=2))
    # This unchanged filesystem body is published twice; no policy benefit is claimed.
    fault = json.loads((inputs/'faulty.json').read_bytes())
    artifacts = {Path(row[k]).name for k in ['object', 'fields']}
    artifacts.update(Path(fault[k]).name for k in ['object', 'fields'])
    for path in inputs.glob('artifact-*'):
        if path.name not in artifacts:
            path.unlink()
    packed(out/'selected-manifest.json.gz', (inputs/'functions.json').read_bytes())
    sdk = a.sdk.resolve()
    observer = ROOT/'experiments/eval/overhead/statx_spans.bpf.c'
    workload = ROOT/'experiments/eval/overhead/statx_workload.c'
    builds = [
        ('observer', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-DRT_ENTRY_CAPACITY=272', '-DRT_INDEPENDENT_OBJECTS',
                      '-I'+str(sdk/'include/uapi'), '-I'+str(sdk/'tools/include'), '-I'+str(sdk/'tools/lib'),
                      '-I/usr/include/x86_64-linux-gnu', '-MD', '-MF', str(work/'observer.d'), '-c', str(observer), '-o', str(inputs/'observer.o')]),
        ('workload', ['gcc', '-static', '-O2', '-Wall', '-Wextra', '-MD', '-MF', str(work/'workload.d'), str(workload), '-o', str(inputs/'extra-bench')]),
    ]
    for label, argv in builds:
        result = subprocess.run(argv, capture_output=True)
        packed(out/(label+'-build.log.gz'), json.dumps(dict(argv=argv, rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr)
        result.check_returncode()
    dependencies = set()
    for label in ['observer', 'workload']:
        dep = (work/(label+'.d')).read_text().replace('\\\n', ' ')
        dependencies.update(Path(s).resolve() for s in shlex.split(dep.split(':', 1)[1]))
    dependencies.update([Path(__file__).resolve(), ROOT/'experiments/rt-live/component_run.py', *sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'])
    with tarfile.open(out/'built-source.tar.gz', 'w:gz') as archive:
        for path in sorted(dependencies):
            archive.add(path, arcname=str(path).lstrip('/'), recursive=False)
    packed(out/'compiler-versions.txt.gz', subprocess.check_output(['clang-18', '--version'])+subprocess.check_output(['gcc', '--version']))
    packed(out/'method.json.gz', json.dumps(dict(argv=sys.argv, controller_source_run=str(a.source_run.resolve()), installed_functions=1,
                                               controller_entry_capacity=272, observer='worker-case-before-timestamp; reservoir 2048 per case',
                                               native_policy='original', compiled_versions=['retained original', 'same retained original']), indent=2).encode())
    files = {f.name: f for f in inputs.iterdir() if f.is_file()}
    arms = ['native-plain', 'compiled-plain', 'native-observed', 'compiled-observed']
    for repetition in range(a.repeat):
        for arm in arms if repetition % 2 == 0 else reversed(arms):
            mode, observation = arm.split('-')
            group = Path('ordinary' if observation == 'plain' else 'observed')/('repeat-%02d'%repetition)
            launch = '/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_OBSERVE_FUNCTION=vfs_statx_path /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'), launch.encode())
            guest(work/'runs'/group/arm, out/group, a.image.resolve(), files, launch, arm)
            root = out/group/arm
            rc = int(gzip.decompress((root/'controller.rc.gz').read_bytes()))
            # A failed controller may exit before writing a summary (EV20).
            if rc:
                print(json.dumps(dict(group=str(group), arm=arm, controller_rc=rc)), flush=True)
                raise RuntimeError('Controller failed; retain output: '+str(root))
            summary = json.loads(gzip.decompress((root/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group), arm=arm, controller_rc=rc, **summary)), flush=True)
            if summary['errors']:
                raise RuntimeError('Retain failed guest output: '+str(root))


if __name__ == '__main__':
    main()
