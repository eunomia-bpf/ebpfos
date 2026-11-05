#!/usr/bin/env python3
"""Paired KVM diagnostics for the proposed generic protocol-loop contract."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from tools.common import run_logged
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
from tools.kvm_guest import guest

CASES = {'plain': (0, 0), 'protocol': (0, 1), 'bad_memory': (1, 1),
         'late_bad_memory': (2, 1), 'reference_leak': (3, 1),
         'reference_balanced': (5, 1), 'finite': (4, 0),
         'annotated_finite': (4, 1), 'unknown_contract': (4, 2),
         'duplicate_contract': (4, 3)}


import pytest


@pytest.mark.guest
def test_guest(guest_arguments):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--images', type=Path, required=True)
    p.add_argument('--scope-tool', type=Path,
                   help='emit loop contracts from source LLVM instead of fixture C tags')
    p.add_argument('--arms', nargs='+', choices=['baseline', 'candidate'],
                   default=['baseline', 'candidate'])
    p.add_argument('--section', choices=['socket', 'syscall'], default='socket')
    p.add_argument('--load-only', action='store_true')
    args = p.parse_args(guest_arguments)
    if args.section == 'syscall' and not args.load_only:
        p.error('--section syscall requires --load-only')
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
    run = partial(run_logged, commands=commands, record_output=True, rc_key='exit')

    includes = ['-I' + str(ROOT / 'kernel/tools/lib'),
                '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                '-I/usr/include/x86_64-linux-gnu']
    files = {}
    for name, (kind, tag) in CASES.items():
        target = work / (name + '.o')
        automatic = args.scope_tool and tag == 1 and kind != 4
        source = work / (name + '.source.bc') if args.scope_tool else target
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter', *includes, '-DKIND=' + str(kind), '-DTAG=' + str(0 if automatic else tag), '-DPROGRAM_SECTION="' + args.section + '"', *(['-emit-llvm'] if args.scope_tool else []), '-c', here / 'program.c', '-o', source], record=out / 'commands.json')
        if args.scope_tool:
            if automatic:
                before = work / (name + '.untagged.o')
                run(['llc-18', '-mtriple=bpf', '-filetype=obj', source, '-o', before], record=out / 'commands.json')
                revised = work / (name + '.E.bc')
                run([args.scope_tool.resolve(), '--input', source, '--mode', 'E', '--original', source, '--report', out / (name + '-source-loops.jsonl'), '--output', revised], record=out / 'commands.json')
                selected = [json.loads(line) for line in
                            (out / (name + '-source-loops.jsonl')).read_text().splitlines()]
                assert any(r['function'] == 'entry' and r['E_declared'] for r in selected)
                run(['llc-18', '-mtriple=bpf', '-filetype=obj', revised, '-o', target], record=out / 'commands.json')
                run(['llvm-objcopy-18', '--dump-section', args.section + '=' + str(work / (name + '.before.text')), before], record=out / 'commands.json')
            else:
                run(['llc-18', '-mtriple=bpf', '-filetype=obj', source, '-o', target], record=out / 'commands.json')
        files['objects/' + name + '.o'] = target
        run(['llvm-objcopy-18', '--dump-section', args.section + '=' + str(work / (name + '.text')), target], record=out / 'commands.json')
        if automatic:
            assert (work / (name + '.before.text')).read_bytes() == (work / (name + '.text')).read_bytes()
    assert (work / 'plain.text').read_bytes() == (work / 'protocol.text').read_bytes()
    assert (work / 'finite.text').read_bytes() == (work / 'annotated_finite.text').read_bytes()
    driver = work / 'driver'
    run(['cc', '-O2', '-static', '-Wall', '-Wextra', '-Werror', *includes, here / 'driver.c', ROOT / 'kernel/tools/lib/bpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', driver], record=out / 'commands.json')
    files['bin/driver'] = driver
    # The shared guest helper needs destination directories to exist.
    # Its file copy does not create parents, so stage object files at /bin.
    files = {k.replace('objects/', 'bin/'): v for k, v in files.items()}
    rows, executions = [], []
    for label, arm in [('baseline', 0), ('candidate', 1)]:
        launch = ('/bin/busybox mkdir /objects\n'
                  '/bin/busybox cp /bin/*.o /objects/\n'
                  'set -o pipefail\n'
                  f'/bin/driver {arm}' + (' --load-only' if args.load_only else '') + ' 2>&1 | /bin/busybox tee /output/driver.log\n'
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
        automatically_annotated_loop_objects=5 if args.scope_tool else 0,
        section=args.section, load_only=args.load_only,
        **({'socket_sha256': hashlib.sha256((work / 'plain.text').read_bytes()).hexdigest()}
           if args.section == 'socket' else {}),
        section_sha256=hashlib.sha256((work / 'plain.text').read_bytes()).hexdigest()), indent=2))
    print(json.dumps(dict(kvm_runs=len(args.arms), loads=len(rows), execution=len(executions))))
