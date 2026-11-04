#!/usr/bin/env python3
"""Run historical stable TTY before/fixed process groups on the common runtime."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[3]

def packed(path, value):
    path.write_bytes(gzip.compress(json.dumps(value).encode()))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepared', type=Path, help='reuse a completed common-source preparation')
    parser.add_argument('--repeats', type=int, default=1)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(out/'launch.claim', os.O_CREAT|os.O_EXCL|os.O_WRONLY, 0o600)
    os.close(descriptor)
    started = time.monotonic_ns(); status = 1
    def run(label, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=ROOT, capture_output=True)
        packed(out/(label+'-command.json.gz'), dict(argv=argv, returncode=p.returncode))
        (out/(label+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr))
        p.check_returncode()
    try:
        work.mkdir(parents=True, exist_ok=True)
        prepared = args.prepared.resolve() if args.prepared else out/'prepare'
        if args.prepared is None:
            run('prepare', [sys.executable, ROOT/'archive/experiments/eval/stable-tty-intake-20261024/run.py',
                '--work', work/'prepare', '--out', prepared])
        rows = json.loads(gzip.decompress((prepared/'pipeline/prepared.json.gz').read_bytes()))
        catalogs = {}
        for version in ['before', 'fixed']:
            selected = [row for row in rows if row.get('version') == version]
            if len(selected) != 1 or selected[0].get('status') != 'emitted':
                raise RuntimeError('stable TTY version did not emit a runtime entry: '+version)
            path = work/(version+'.json');path.write_text(json.dumps(selected));catalogs[version] = path
        (out/'prepared.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
        source = Path(__file__).with_name('probe.cpp')
        run('probe-build', ['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', source, '-o', work/'tty-probe'])
        (out/'probe.cpp.gz').write_bytes(gzip.compress(source.read_bytes()))
        prefix = '.build/rt-distinct-components-image-20261018-01/owner-alias/workload/live-inputs/'
        with zipfile.ZipFile(ROOT/'results/rt-owner-alias-20261019-01/inputs.zip') as archive:
            for name in ['manager.o', 'task-manager.o']:
                (work/name).write_bytes(archive.read(prefix+name))
        commands = [dict(op='link', functions=['tty_termios_encode_baud_rate'], catalog=str(catalogs['before']), require_all=True),
            dict(op='spawn', argv=['/tty-probe', 'old', str(args.repeats)], ready=True, stdout='/output/old.csv'),
            dict(op='link', functions=['tty_termios_encode_baud_rate'], catalog=str(catalogs['fixed']), require_all=True),
            dict(op='exec', argv=['/tty-probe', 'fixed', str(args.repeats)], stdout='/output/fixed.csv'),
            dict(op='join'), dict(op='status', lifetimes=True), dict(op='rollback'), dict(op='rollback')]
        command_file = work/'commands.jsonl'
        command_file.write_text(''.join(json.dumps(command)+'\n' for command in commands))
        files = {'controller':'/var/tmp/rt-shared-mm-offer-retirement-20261023-01/controller',
            'manager.o':str(work/'manager.o'), 'task-manager.o':str(work/'task-manager.o'),
            'tty-probe':str(work/'tty-probe')}
        plan = dict(image='/var/tmp/rt-credential-write-source-batches-20261022-01/final-image/arch/x86/boot/bzImage',
            controller='controller', manager='manager.o', task_manager='task-manager.o', files=files,
            sessions=[dict(scope='task', catalog=str(catalogs['before']), commands=str(command_file))],
            native='/tty-probe old '+str(args.repeats)+' > /output/old.csv & worker=$!\n/tty-probe fixed '+str(args.repeats)+' > /output/fixed.csv\nresult=$?\nwait "$worker" || exit 1\nexit "$result"',
            memory_mib=4096, timeout_seconds=180,
            table_checks=[dict(arm=arm, file=group+'.csv', equals=dict(syscall_errors=0))
                          for arm in ['native','compiled'] for group in ['old','fixed']])
        path = work/'plan.json';path.write_text(json.dumps(plan))
        packed(out/'protocol.json.gz', dict(prepared=str(prepared), historical_replay=True,
            function='tty_termios_encode_baud_rate', upstream='fada18c48d774b9e837928ecdce6a5d5fdd11ee7',
            groups='old spawned before parent selects fixed; fixed exec runs while old group remains alive',
            state='same serial device; shared user atomic serializes each TCSETS2/TCGETS2 pair; each request resets both speed masks',
            timing='exploratory wall/getrusage CPU (1us resolution) for the two-ioctl pair, excluding user lock and checks; no call price or agent credit',
            livepatch='not measured; baseline image has CONFIG_MODULES disabled'))
        run('guests', [sys.executable, ROOT/'tools/rt.py', 'run', '--plan', path,
            '--work', work/'guests', '--out', out/'guests', '--guest-jobs', '1'])
        status = 0
    finally:
        packed(out/'runner-exit.json.gz', dict(returncode=status, elapsed_ns=time.monotonic_ns()-started))
        (out/'run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    return status

if __name__ == '__main__':
    raise SystemExit(main())
