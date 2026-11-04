#!/usr/bin/env python3
"""Run work on the active body after refusal, before any healthy publication."""
import argparse
import gzip
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'archive/experiments/rt-live'))
from component_run import guest, packed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source-run', 'inputs-run', 'runtime-inputs', 'work', 'out', 'image']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    inputs, source = work/'inputs', work/'source'
    inputs.mkdir(parents=True); source.mkdir()
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(a.source_run/'ordinary/executed-source.tar.gz') as archive:
        for member in archive:
            if member.isfile():
                path = source/member.name; path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.extractfile(member).read())
    # The API header is from the same retained runtime package, not live edits.
    with zipfile.ZipFile(a.runtime_inputs) as archive:
        name = 'tools/componentizer/idioms/field_authority.h'
        path = source/name; path.parent.mkdir(parents=True)
        path.write_bytes(archive.read('frozen/'+name))
    header = ROOT/'experiments/eval/usefulness/live_records_control.h'
    (source/header.relative_to(ROOT)).write_bytes(header.read_bytes())
    prefix = 'runs/ordinary/repeat-00/compiled-plain/compiled-plain-guest/fs/'
    for name in ['executed-components.tar.gz', 'executed-tools.tar.gz']:
        with tarfile.open(a.inputs_run/name, 'r|gz') as archive:
            for member in archive:
                if not member.isfile() or not member.name.startswith(prefix): continue
                relative = member.name[len(prefix):]
                if '/' in relative or relative in ['init', 'records-bench', 'resource-bench', 'thread-bench']: continue
                (inputs/relative).write_bytes(archive.extractfile(member).read())
    with tarfile.open(a.source_run/'executed-tools.tar.gz', 'r|gz') as archive:
        for member in archive:
            if member.name == 'verified/ordinary/live-records-bench':
                (inputs/'live-records-bench').write_bytes(archive.extractfile(member).read()); break
    build = json.loads(gzip.decompress((a.source_run/'ordinary/controller-build.log.gz').read_bytes()).splitlines()[0])
    argv = build['argv']
    argv[argv.index('/workspaces/repository/experiments/eval/controller.cpp')] = str(source/'experiments/eval/controller.cpp')
    argv[-1] = str(inputs/'controller')
    argv[1:1] = ['-MD', '-MF', str(work/'controller.d')]
    result = subprocess.run(argv, capture_output=True)
    packed(out/'controller-build.log.gz', json.dumps(dict(argv=argv, rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr)
    result.check_returncode()
    dependencies = shlex.split((work/'controller.d').read_text().replace('\\\n', ' ').split(':', 1)[1])
    with tarfile.open(out/'executed-source.tar.gz', 'w:gz') as archive:
        for path in sorted(set(Path(s).resolve() for s in dependencies)):
            archive.add(path, arcname=str(path).lstrip('/'), recursive=False)
        archive.add(Path(__file__).resolve(), arcname='refusal_run.py', recursive=False)
        for path in [ROOT/'experiments/rt-live/component_run.py', *sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c']:
            archive.add(path, arcname=str(path.relative_to(ROOT)), recursive=False)
    packed(out/'method.json.gz', json.dumps(dict(argv=sys.argv, frozen_source=str(a.source_run), frozen_inputs=str(a.inputs_run),
                                               changed_file=str(header.relative_to(ROOT)), new_runtime_semantics=False,
                                               protocol='after rejected admission, finish transaction and 16384 updates on active version before healthy publication'), indent=2).encode())
    packed(out/'compiler-versions.txt.gz', subprocess.check_output(['clang++-18', '--version']))
    packed(out/'cohort-labels.csv.gz', gzip.decompress((a.inputs_run/'cohort-labels.csv.gz').read_bytes()))
    files = {p.name: p for p in inputs.iterdir() if p.is_file()}
    plans = [(Path('ordinary/repeat-00'), ['native-plain', 'compiled-plain']),
             (Path('ordinary/repeat-01'), ['compiled-plain', 'native-plain']),
             (Path('coverage'), ['native-counted', 'compiled-counted'])]
    for group, arms in plans:
        for arm in arms:
            mode, observation = arm.split('-')
            launch = '/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_AFTER_REFUSAL=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'), launch.encode())
            guest(work/'runs'/group/arm, out/group, a.image.resolve(), files, launch, arm)
            root = out/group/arm
            rc = int(gzip.decompress((root/'controller.rc.gz').read_bytes()))
            summary = json.loads(gzip.decompress((root/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group), arm=arm, controller_rc=rc, **summary)), flush=True)
            if rc or summary['errors']: raise RuntimeError('Retain failed guest: '+str(root))


if __name__ == '__main__':
    main()
