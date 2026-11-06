#!/usr/bin/env python3
"""Scoped KVM lifecycle controls; reads an existing image in place."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.kvm_guest import GuestProcess
from tools.kvm_guest.command import qemu_command
from runtime.tests.test_kvm_guest import alive, until


import pytest
from types import SimpleNamespace


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['poweroff', 'timeout', 'controller-death'])
def test_guest_lifecycle(request, tmp_path, mode):
    image = request.config.getoption('--kernel-image')
    out = request.config.getoption('--guest-results')
    if image is None or not image.is_file():
        pytest.fail('provide an existing bzImage with --kernel-image')
    if out is None:
        pytest.fail('provide --guest-results for raw KVM evidence')
    args = SimpleNamespace(image=image, build=tmp_path / mode,
                           out=out / mode, modes=[mode])
    args.build.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    observations_path = args.out / 'observations.json'
    observations = json.loads(observations_path.read_text()) if observations_path.exists() else []
    for mode in args.modes:
        fs = args.build / mode
        for directory in ('bin', 'dev', 'proc', 'sys'):
            (fs / directory).mkdir(parents=True, exist_ok=True)
        shutil.copy2('/bin/busybox', fs / 'bin/busybox')
        script = '''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox uname -a
echo LIFECYCLE_READY
'''
        script += ('for n in 1 2 3 4 5; do echo LIFECYCLE_PROGRESS "$n"; /bin/busybox sleep 1; done\n'
                   '/bin/busybox sync\n/bin/busybox poweroff -f\n'
                   if mode == 'poweroff' else 'while :; do /bin/busybox sleep 1; done\n')
        (fs / 'init').write_text(script); (fs / 'init').chmod(0o755)
        listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
        cpio = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                              input=listing, cwd=fs, capture_output=True, check=True).stdout
        initrd = args.build / (mode + '.gz')
        initrd.write_bytes(gzip.compress(cpio, compresslevel=1))
        argv = qemu_command(args.image.resolve(), initrd.resolve(),
            options=('-enable-kvm', '-cpu', 'host', '-m', '512', '-smp', '1'))
        path = args.out / (mode + '.serial.log')
        pidfile = args.build / 'controller.pid'
        launched = argv
        if mode == 'controller-death':
            code = ('import sys,os; from pathlib import Path; '
                f'sys.path.insert(0,{str(Path(__file__).resolve().parents[2])!r}); '
                'from tools.kvm_guest import GuestProcess; '
                f'Path({str(pidfile.resolve())!r}).write_text(str(os.getpid())); '
                f'p=GuestProcess({argv!r},timeout=60); p.wait()')
            launched = [sys.executable, '-c', code]
        with path.open('w') as log:
            started = time.monotonic()
            process = GuestProcess(launched, timeout=3 if mode == 'poweroff' else 20 if mode == 'timeout' else 60,
                                   stdout=log, stderr=subprocess.STDOUT)
            try:
                until(lambda: 'LIFECYCLE_READY' in path.read_text(), seconds=18)
                if mode == 'controller-death':
                    controller_pid = int(pidfile.read_text())
                    timeout_pid = int(Path(f'/proc/{controller_pid}/task/{controller_pid}/children').read_text().split()[0])
                    until(lambda: bool(Path(f'/proc/{timeout_pid}/task/{timeout_pid}/children').read_text().strip()))
                    guest_pid = int(Path(f'/proc/{timeout_pid}/task/{timeout_pid}/children').read_text().split()[0])
                    os.kill(controller_pid, 9)
                    until(lambda: not alive(guest_pid) and not alive(timeout_pid))
                rc = process.shutdown(grace=8) if mode == 'poweroff' else process.wait(timeout=65)
                expected = (0, 143) if mode == 'poweroff' else (124,) if mode == 'timeout' else (137, -9,)
                if mode == 'poweroff' and 'reboot: Power' not in path.read_text():
                    raise RuntimeError('guest did not reach its power-off request')
                if mode == 'poweroff':
                    assert time.monotonic()-started > 5
                    assert 'LIFECYCLE_PROGRESS 5' in path.read_text()
                if rc not in expected:
                    raise RuntimeError(f'{mode}: exit {rc}, expected {expected}')
                observations.append(dict(mode=mode, rc=rc,
                    seconds=round(time.monotonic()-started, 3), argv=argv,
                    ready=True, guest_memory_mb=512, host_reclaimed=process.host_reclaimed,
                    **(dict(guest_pid=guest_pid, timeout_pid=timeout_pid,
                            controller_pid=controller_pid, survivors=0)
                       if mode == 'controller-death' else {})))
                print(json.dumps(observations[-1]), flush=True)
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait()
            (args.out / 'observations.json').write_text(json.dumps(observations, indent=2)+'\n')
