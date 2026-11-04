#!/usr/bin/env python3
"""Run authenticated encryption with protected state and the existing full-C policy."""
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
             'functions-original-first.json', 'functions-revised-first.json',
             'libsodium.so.23', 'libc.so.6', 'ld-linux-x86-64.so.2'}
    with tarfile.open(a.foundation_run / 'executed-tools.tar.gz', 'r|gz') as t:
        for m in t:
            if not m.isfile():
                continue
            if m.name.startswith('inputs/') and (Path(m.name).name in names or Path(m.name).name.startswith(('artifact-', 'body-'))):
                (inputs / Path(m.name).name).write_bytes(t.extractfile(m).read())
            elif m.name.startswith('include/') or m.name == 'source/experiments/rt-live/function_entries.h':
                dest = work / m.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(t.extractfile(m).read())
    for name in ['usefulness/sodium_crypto.c', 'coverage/crypto_hits.bpf.c']:
        dest = source / 'archive/experiments/eval' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / 'archive/experiments/eval' / name).read_bytes())
    sdk = a.sdk.resolve()
    includes = ['-I' + str(sdk / d) for d in ['include/uapi', 'tools/include', 'tools/lib']]
    builds = [
        ('crypto-bench', ['gcc', '-O2', '-Wall', '-Wextra', '-I' + str(work / 'include'),
                             source / 'experiments/eval/usefulness/sodium_crypto.c',
                             inputs / 'libsodium.so.23', '-Wl,-rpath,/']),
        ('hits.o', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
                    '-DRT_ENTRY_CAPACITY=339', *includes, '-I/usr/include/x86_64-linux-gnu',
                    '-c', source / 'experiments/eval/coverage/crypto_hits.bpf.c'])]
    (inputs / 'extra-bench').write_text('#!/bin/busybox sh\nexec /ld-linux-x86-64.so.2 --library-path / /crypto-bench "$@"\n')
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
           new_client='libsodium secretbox encryption/authenticated-decryption pairs; one protected key/nonce/counter per mode',
           policy='existing full-C-source proposal, other338 unchanged, no new policy change',
           cases='64/1024/16384-byte payloads; default locked/public sodium_munlock; 512 warm and4096 measured pairs per case; fork/COW/access/tamper checks outside timers',
           active_refusals=6,
           counter='counted arms only; named timed parent; post-call map_count/mm_users and low-byte bool return',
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
                                            else 'functions-revised-first.json' if str(group).endswith('repeat-01')
                                            else 'functions-original-first.json')
        launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
                  'RT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_ONE_WORKLOAD_ROUND=1 EV_LIVE_REFUSAL=1 '
                  'EV_RECOVERY_EXTRA=1 EV_OBSERVE_FUNCTION=is_mergeable_anon_vma '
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
