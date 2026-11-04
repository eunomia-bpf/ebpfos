#!/usr/bin/env python3
"""Measure the current-image memory predicate, with ordinary workload controls."""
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
sys.path.insert(0, str(ROOT / 'archive/experiments/rt-live'))
from component_run import guest, packed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['foundation-run', 'runtime-handoff', 'image', 'sdk', 'libbpf', 'work', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    inputs, source = work / 'inputs', work / 'source'
    inputs.mkdir(parents=True)
    source.mkdir()
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(a.foundation_run / 'executed-tools.tar.gz', 'r|gz') as t:
        for m in t:
            if not m.isfile():
                continue
            if m.name.startswith('inputs/') and '/' not in m.name[7:]:
                name = Path(m.name).name
                if name not in ['controller', 'stream-worker', 'hits.o', 'observer.o', 'manager.o']:
                    (inputs / name).write_bytes(t.extractfile(m).read())
            elif m.name.startswith('include/'):
                dest = work / m.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(t.extractfile(m).read())
    with zipfile.ZipFile(a.runtime_handoff / 'inputs.zip') as z:
        for name in ['experiments/rt-live/ondemand_switch.cpp',
                     'experiments/rt-live/function_entries.h',
                     'experiments/rt-live/function_entries.bpf.c',
                     'tools/componentizer/idioms/field_authority.h']:
            dest = source / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read('source/' + name))
    own = ['controller.cpp', 'invalid.bpf.c', 'usefulness/sodium_exec.c',
           'usefulness/sodium_pool.c', 'overhead/exec_call_spans.bpf.c']
    own += [str(p.relative_to(ROOT / 'archive/experiments/eval'))
            for p in sorted((ROOT / 'archive/experiments/eval').rglob('*.h'))]
    for name in own:
        dest = source / 'archive/experiments/eval' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / 'archive/experiments/eval' / name).read_bytes())
    dest = source / 'experiments/rt-live/function_entries_observe.h'
    dest.write_bytes((ROOT / 'experiments/rt-live/function_entries_observe.h').read_bytes())
    sdk = a.sdk.resolve()
    includes = ['-I' + str(sdk / d) for d in ['include/uapi', 'tools/include', 'tools/lib']]
    defines = ['-DRT_ENTRY_CAPACITY=1', '-DRT_INDEPENDENT_OBJECTS']
    llvm = shlex.split(subprocess.check_output(['llvm-config-18', '--link-static', '--ldflags',
                                               '--system-libs', '--libs', 'support'], text=True))
    builds = [('controller', ['clang++-18', '-static', '-O2', '-std=c++17', *defines, *includes,
                              '-I/usr/lib/llvm-18/include', source / 'experiments/eval/controller.cpp',
                              inputs / 'field_authority.o', inputs / 'field_authority_load.o',
                              a.libbpf.resolve(), *llvm, '-lelf', '-lz', '-lzstd']),
              ('exec-bench', ['gcc', '-O2', '-Wall', '-Wextra', '-I' + str(work / 'include'),
                              source / 'experiments/eval/usefulness/sodium_exec.c',
                              inputs / 'libsodium.so.23', '-Wl,-rpath,/'])]
    for name, path in [('manager.o', 'experiments/rt-live/function_entries.bpf.c'),
                       ('observer.o', 'experiments/eval/overhead/exec_call_spans.bpf.c'),
                       ('invalid.o', 'experiments/eval/invalid.bpf.c')]:
        builds.append((name, ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', *defines,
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
    (inputs / 'extra-bench').write_text('#!/bin/busybox sh\nexec /ld-linux-x86-64.so.2 --library-path / /exec-bench "$@"\n')
    with tarfile.open(out / 'built-source.tar.gz', 'w:gz') as t:
        for path in sorted(dependencies | {Path(__file__).resolve(),
                                            ROOT / 'experiments/rt-live/component_run.py', *sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):
            t.add(path, arcname=str(path).lstrip('/'), recursive=False)
    packed(out / 'compiler-versions.txt.gz', subprocess.check_output(['clang++-18', '--version'])
           + subprocess.check_output(['gcc', '--version']))
    packed(out / 'method.json.gz', json.dumps(dict(argv=sys.argv,
           selected_function='is_mergeable_anon_vma', installed_functions=1,
           body_inputs='unchanged original/revised/current-image faulty objects from EV35',
           capacity=1, body_target='BPFv4', manager_observer_target='BPFv3',
           observer='fixed measured workers only; pre-timestamp input reads; case 4 retains other readable inputs; low-byte Boolean argument and return; 2048-sample reservoir per CPU/case/direction/return',
           input_regime='same populated anon_vma, mm_users=1, 0<=map_count<128',
           clients='one/four independent exec-started processes; default-locked and explicit-unlock',
           warm_updates=4096, measured_updates=16384, COW_interval=1024,
           slot_order={'repeat-00': ['original', 'revised'], 'repeat-01': ['revised', 'original']}), indent=2).encode())
    plans = [('repeat-00', ['native-plain', 'policy-plain', 'native-observed', 'policy-observed']),
             ('repeat-01', ['policy-observed', 'native-observed', 'policy-plain', 'native-plain'])]
    for repetition, arms in plans:
        for arm in arms:
            kind, obs = arm.split('-')
            group = Path('ordinary' if obs == 'plain' else 'observed') / repetition
            files = {p.name: p for p in inputs.iterdir() if p.is_file()
                     and p.name not in ['field_authority.o', 'field_authority_load.o']}
            files['functions.json'] = inputs / ('functions-revised-first.json' if repetition == 'repeat-01'
                                               else 'functions-original-first.json')
            launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
                      'RT_CPU_HOTPLUG=1 EV_ONE_WORKLOAD_ROUND=1 EV_LIVE_REFUSAL=1 '
                      'EV_RECOVERY_EXTRA=1 EV_OBSERVE_FUNCTION=is_mergeable_anon_vma '
                      '/bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '
                      + ('native' if kind == 'native' else 'compiled') + ' ' + obs
                      + ' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
            packed(out / group / (arm + '-launch.sh.gz'), launch.encode())
            guest(work / 'runs' / group / arm, out / group, a.image.resolve(), files, launch, arm)
            base = out / group / arm
            rc = int(gzip.decompress((base / 'controller.rc.gz').read_bytes()))
            if rc:
                raise RuntimeError('Controller rc=' + str(rc) + '; retain ' + str(base))
            s = json.loads(gzip.decompress((base / 'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group), arm=arm, controller_rc=rc, **s)), flush=True)
            if s['errors']:
                raise RuntimeError('Retain failed guest: ' + str(base))


if __name__ == '__main__':
    main()
