#!/usr/bin/env python3
"""Run the existing memory proposal through unmodified libsodium public APIs."""
import argparse
import gzip
import io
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
    for name in ['inputs-run', 'packages', 'sdk', 'image', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    inputs = work/'inputs'; inputs.mkdir(parents=True)
    out.mkdir(parents=True, exist_ok=True)
    counter = work/'counter-source/experiments/eval/coverage/sodium_hits.bpf.c'
    counter.parent.mkdir(parents=True)
    counter.write_bytes((ROOT/'experiments/eval/coverage/sodium_hits.bpf.c').read_bytes())
    header = work/'counter-source/experiments/rt-live/function_entries.h'; header.parent.mkdir(parents=True)
    prefix = 'runs/ordinary/repeat-00/compiled-plain/compiled-plain-guest/fs/'
    for name in ['executed-components.tar.gz', 'executed-tools.tar.gz']:
        with tarfile.open(a.inputs_run/name, 'r|gz') as archive:
            for member in archive:
                if not member.isfile(): continue
                if member.name == 'source/experiments/rt-live/function_entries.h':
                    header.write_bytes(archive.extractfile(member).read())
                if not member.name.startswith(prefix): continue
                relative = member.name[len(prefix):]
                if '/' in relative or relative in ['init', 'live-records-bench']: continue
                (inputs/relative).write_bytes(archive.extractfile(member).read())
    package_root = work/'package-root'
    package_root.mkdir()
    packages = sorted(a.packages.resolve().glob('*.deb'))
    assert len(packages) == 2
    for package in packages:
        subprocess.run(['dpkg-deb', '-x', str(package), str(package_root)], check=True)
    include = package_root/'usr/include'
    library = next(p for p in (package_root/'usr/lib/x86_64-linux-gnu').glob('libsodium.so.23.*') if p.is_file())
    manifest = json.loads((inputs/'functions.json').read_bytes())
    row = next(r for r in manifest if r['function'] == 'is_mergeable_anon_vma')
    (inputs/'functions.json').write_text(json.dumps([row], indent=2))
    fault = json.loads((inputs/'faulty.json').read_bytes())
    artifacts = {Path(row[k]).name for k in ['object', 'fields', 'next_object', 'next_fields']}
    artifacts.update(Path(fault[k]).name for k in ['object', 'fields'])
    for path in inputs.glob('artifact-*'):
        if path.name not in artifacts: path.unlink()
    sdk = a.sdk.resolve()
    builds = [
        ('client', ['gcc', '-O2', '-Wall', '-Wextra', '-I'+str(include), '-MD', '-MF', str(work/'client.d'),
                    str(ROOT/'experiments/eval/usefulness/sodium_live.c'), str(library),
                    '-Wl,-rpath,/', '-o', str(inputs/'sodium-bench')]),
        ('counter', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-DRT_ENTRY_CAPACITY=272', '-DRT_INDEPENDENT_OBJECTS',
                     '-I'+str(sdk/'include/uapi'), '-I'+str(sdk/'tools/include'), '-I'+str(sdk/'tools/lib'),
                     '-I/usr/include/x86_64-linux-gnu', '-MD', '-MF', str(work/'counter.d'), '-c', str(counter), '-o', str(inputs/'hits.o')]),
    ]
    for label, argv in builds:
        result = subprocess.run(argv, capture_output=True)
        packed(out/(label+'-build.log.gz'), json.dumps(dict(argv=argv, rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr)
        result.check_returncode()
    for name in ['libc.so.6', 'ld-linux-x86-64.so.2']:
        (inputs/name).write_bytes((Path('/usr/lib/x86_64-linux-gnu')/name).read_bytes())
    (inputs/'libsodium.so.23').write_bytes(library.read_bytes())
    (inputs/'live-records-bench').write_text('#!/bin/busybox sh\nexec /ld-linux-x86-64.so.2 --library-path / /sodium-bench "$@"\n')
    dependencies = set()
    for label in ['client', 'counter']:
        dep = (work/(label+'.d')).read_text().replace('\\\n', ' ')
        dependencies.update(Path(s).resolve() for s in shlex.split(dep.split(':', 1)[1]))
    dependencies.update([Path(__file__).resolve(), ROOT/'experiments/rt-live/component_run.py', *sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'])
    with tarfile.open(out/'executed-source.tar.gz', 'w:gz') as archive:
        for path in sorted(dependencies): archive.add(path, arcname=str(path).lstrip('/'), recursive=False)
    packed(out/'packages.txt.gz', b'\n'.join(subprocess.check_output(['dpkg-deb', '-f', str(p), 'Package', 'Version']) for p in packages)+subprocess.check_output(['dpkg-query', '-W', 'libc6']))
    packed(out/'compiler-versions.txt.gz', subprocess.check_output(['gcc', '--version'])+subprocess.check_output(['clang-18', '--version']))
    packed(out/'cohort-labels.csv.gz', gzip.decompress((a.inputs_run/'cohort-labels.csv.gz').read_bytes()))
    packed(out/'method.json.gz', json.dumps(dict(argv=sys.argv, frozen_controller_and_bodies=str(a.inputs_run),
                                               application='unmodified libsodium guarded memory C API; 256-byte protected buffer',
                                               configurations=['default locked allocation', 'explicit sodium_munlock before initialization'],
                                               installed_functions=1, observation='named ev-sodium parent only; excludes child copies/fault probes',
                                               after_refusal_extra_work=True), indent=2).encode())
    files = {p.name: p for p in inputs.iterdir() if p.is_file()}
    plans = [(Path('ordinary/repeat-00'), ['native-plain', 'compiled-plain']),
             (Path('ordinary/repeat-01'), ['compiled-plain', 'native-plain']),
             (Path('coverage'), ['native-counted', 'compiled-counted'])]
    for configuration, unlock in [('locked', '0'), ('unlocked', '1')]:
      configuration_out = out/configuration
      configuration_out.mkdir()
      packed(configuration_out/'cohort-labels.csv.gz', gzip.decompress((a.inputs_run/'cohort-labels.csv.gz').read_bytes()))
      for group, arms in plans:
        for arm in arms:
            mode, observation = arm.split('-')
            launch = '/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_AFTER_REFUSAL=1 EV_SODIUM_UNLOCK='+unlock+' /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(configuration_out/group/(arm+'-launch.sh.gz'), launch.encode())
            guest(work/'runs'/configuration/group/arm, configuration_out/group, a.image.resolve(), files, launch, arm)
            root = configuration_out/group/arm
            rc = int(gzip.decompress((root/'controller.rc.gz').read_bytes()))
            # A failed controller may exit before producing its summary (EV20).
            if rc:
                print(json.dumps(dict(configuration=configuration, group=str(group), arm=arm, controller_rc=rc)), flush=True)
                raise RuntimeError('Controller failed before completion; retain output: '+str(root))
            summary = json.loads(gzip.decompress((root/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(configuration=configuration, group=str(group), arm=arm, controller_rc=rc, **summary)), flush=True)
            if rc or summary['errors']: raise RuntimeError('Retain failed guest: '+str(root))


if __name__ == '__main__':
    main()
