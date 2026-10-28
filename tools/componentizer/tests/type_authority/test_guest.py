#!/usr/bin/env python3
"""Load-only KVM controls for source-type write authority; no kernel patch."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools'))
from tools.kvm_guest import guest


import pytest


@pytest.mark.guest
def test_guest(guest_arguments):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    includes = ['-I' + str(ROOT / 'kernel/tools/lib'),
                '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                '-I/usr/include/x86_64-linux-gnu']
    commands, files = [], {}

    def run(argv):
        argv = list(map(str, argv)); result = subprocess.run(argv, capture_output=True)
        commands.append(dict(argv=argv, exit=result.returncode,
            stdout=result.stdout.decode(errors='replace'), stderr=result.stderr.decode(errors='replace')))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()

    for kind, name in enumerate(['original', 'scalar', 'pointer', 'forged', 'partial']):
        target = work / (name + '.o')
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-Wall', '-Wextra',
             '-Werror', '-Wno-unused-parameter', *includes, '-DKIND=' + str(kind),
             '-c', here / 'program.c', '-o', target])
        files['bin/' + target.name] = target
    run(['cc', '-O2', '-Wall', '-Wextra', '-Werror', *includes, '-c',
         ROOT / 'tools/componentizer/idioms/field_authority.c', '-o', work / 'binder.o'])
    run(['clang++-18', '-std=c++17', '-O2', '-static', '-Wall', '-Wextra',
         '-Werror', *includes, here / 'driver.cpp', work / 'binder.o',
         ROOT / 'kernel/tools/lib/bpf/libbpf.a', '-lelf', '-lz', '-lzstd',
         '-o', work / 'driver'])
    files['bin/driver'] = work / 'driver'
    launch = ('set -o pipefail\n/bin/driver 2>&1 | /bin/busybox tee /output/driver.log\n'
              'echo $? > /output/launch.rc\n')
    guest(work, out, args.image.resolve(), files, launch, 'authority', timeout_seconds=120)
    body = gzip.decompress((out / 'authority/driver.log.gz').read_bytes()).decode()
    rows = [dict(item.split('=', 1) for item in line[5:].split())
            for line in body.splitlines() if line.startswith('LOAD ')]
    if rows:
        with (out / 'loads.csv').open('w') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
    code = int(gzip.decompress((out / 'authority/launch.rc.gz').read_bytes()))
    if code: raise RuntimeError(f'driver exit {code}; raw retained')
    assert 'TYPE_AUTHORITY_CONTROL_PASS executed_programs=0' in body
    print(json.dumps(dict(kvm_runs=1, load_verdicts=len(rows), executed_programs=0)))
