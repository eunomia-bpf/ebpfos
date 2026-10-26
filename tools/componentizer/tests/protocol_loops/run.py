#!/usr/bin/env python3
"""Paired KVM diagnostics for the proposed generic protocol-loop contract."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import guest

CASES = {'plain': (0, 0), 'protocol': (0, 1), 'bad_memory': (1, 1),
         'late_bad_memory': (2, 1), 'reference_leak': (3, 1),
         'reference_balanced': (5, 1), 'finite': (4, 0),
         'annotated_finite': (4, 1), 'unknown_contract': (4, 2),
         'duplicate_contract': (4, 3)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--images', type=Path, required=True)
    p.add_argument('--arms', nargs='+', choices=['baseline', 'candidate'],
                   default=['baseline', 'candidate'])
    args = p.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    def run(argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        commands.append(dict(argv=list(map(str, argv)), exit=result.returncode,
                             stdout=result.stdout.decode(errors='replace'),
                             stderr=result.stderr.decode(errors='replace')))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()

    includes = ['-I' + str(ROOT / 'kernel/tools/lib'),
                '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                '-I/usr/include/x86_64-linux-gnu']
    files = {}
    for name, (kind, tag) in CASES.items():
        target = work / (name + '.o')
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-Wall', '-Wextra',
             '-Werror', '-Wno-unused-parameter', *includes, '-DKIND=' + str(kind),
             '-DTAG=' + str(tag), '-c', here / 'program.c', '-o', target])
        files['objects/' + name + '.o'] = target
        run(['llvm-objcopy-18', '--dump-section', 'socket=' + str(work / (name + '.text')), target])
    assert (work / 'plain.text').read_bytes() == (work / 'protocol.text').read_bytes()
    assert (work / 'finite.text').read_bytes() == (work / 'annotated_finite.text').read_bytes()
    driver = work / 'driver'
    run(['cc', '-O2', '-static', '-Wall', '-Wextra', '-Werror', *includes,
         here / 'driver.c', ROOT / 'kernel/tools/lib/bpf/libbpf.a',
         '-lelf', '-lz', '-lzstd', '-o', driver])
    files['bin/driver'] = driver
    # The shared guest helper needs destination directories to exist.
    # Its file copy does not create parents, so stage object files at /bin.
    files = {k.replace('objects/', 'bin/'): v for k, v in files.items()}
    rows, executions = [], []
    for label, arm in [('baseline', 0), ('candidate', 1)]:
        launch = ('/bin/busybox mkdir /objects\n'
                  '/bin/busybox cp /bin/*.o /objects/\n'
                  'set -o pipefail\n'
                  f'/bin/driver {arm} 2>&1 | /bin/busybox tee /output/driver.log\n'
                  'echo $? > /output/launch.rc\n')
        if label in args.arms:
            guest(work, out, args.images.resolve() / (label + '.bzImage'), files,
                  launch, label, timeout_seconds=150)
        body = gzip.decompress((out / label / 'driver.log.gz').read_bytes()).decode()
        for line in body.splitlines():
            for prefix, target in [('LOAD ', rows), ('EXEC ', executions)]:
                if line.startswith(prefix):
                    target.append(dict(arm=label, **dict(item.split('=', 1)
                        for item in line[len(prefix):].split())))
        code = int(gzip.decompress((out / label / 'launch.rc.gz').read_bytes()))
        for name, data in [('loads.csv', rows), ('execution.csv', executions)]:
            if data:
                with (out / name).open('w') as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
                    writer.writeheader()
                    writer.writerows(data)
        if code:
            raise RuntimeError(f'{label}: driver exit {code}; raw output retained')
        assert f'PROTOCOL_LOOP_CONTROL_PASS arm={arm}' in body
    (out / 'bytecode.json').write_text(json.dumps(dict(
        plain_protocol_equal=True, finite_annotated_equal=True,
        socket_sha256=hashlib.sha256((work / 'plain.text').read_bytes()).hexdigest()), indent=2))
    print(json.dumps(dict(kvm_runs=len(args.arms), loads=len(rows), execution=len(executions))))


if __name__ == '__main__':
    main()
