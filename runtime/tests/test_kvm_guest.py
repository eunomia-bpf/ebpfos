#!/usr/bin/env python3
"""Host diagnostics for console inactivity, parent death and group cleanup."""
import os
from pathlib import Path
import signal
import shlex
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.kvm_guest import GuestProcess


def alive(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().split(') ', 1)[1][0] != 'Z'
    except (FileNotFoundError, ProcessLookupError):
        return False


def until(predicate, seconds=10):
    deadline = time.monotonic() + seconds
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError('lifecycle condition timed out')
        time.sleep(.02)


def pid_record_ready(path):
    try:
        return path.read_text().endswith('\n')
    except FileNotFoundError:
        return False


class GuestLifecycle(unittest.TestCase):
    def test_controller_sigkill(self):
        from tools.kvm_guest import run_guests
        def terminate_controller(arm):
            with tempfile.TemporaryDirectory() as tmp:
                pidfile = Path(tmp) / 'pid'
                controller_code = (
                    'import sys,time; from pathlib import Path; '
                    f'sys.path.insert(0,{str(Path(__file__).resolve().parents[2])!r}); '
                    'from tools.kvm_guest import GuestProcess; '
                    f'p=GuestProcess([sys.executable,"-c",'
                    f'"import os,time; from pathlib import Path; Path({str(pidfile)!r}).write_text(str(os.getpid()) + chr(10)); time.sleep(60)"],timeout=60); '
                    'p.wait()')
                controller = subprocess.Popen([sys.executable, '-c', controller_code])
                try:
                    until(lambda: pid_record_ready(pidfile))
                    guest_pid = int(pidfile.read_text())
                    # The console watcher is the direct parent of the guest.
                    timeout_pid = int(Path(f'/proc/{guest_pid}/status').read_text().split('PPid:')[1].split()[0])
                    controller.kill(); controller.wait(timeout=5)
                    until(lambda: not alive(guest_pid) and not alive(timeout_pid))
                finally:
                    if controller.poll() is None:
                        controller.kill(); controller.wait()
        with tempfile.TemporaryDirectory() as receipts:
            run_guests(['controller'], terminate_controller, jobs=1,
                       receipt=Path(receipts)/'arms.json.gz')

    def test_shell_controller_sigkill(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / 'pid'
            code = ('import os,time; from pathlib import Path; '
                    f'Path({str(pidfile)!r}).write_text(str(os.getpid()) + chr(10)); '
                    'time.sleep(60)')
            argv = [sys.executable, str(Path(__file__).resolve().parents[2]/'tools/kvm_guest/__init__.py'),
                    '--timeout', '60', sys.executable, '-c', code]
            # The trailing command keeps the shell as the real controller.
            controller = subprocess.Popen(['sh', '-c', shlex.join(argv) + '; :'])
            try:
                until(lambda: pid_record_ready(pidfile))
                guest_pid = int(pidfile.read_text())
                timeout_pid = int(Path(f'/proc/{guest_pid}/status').read_text()
                                  .split('PPid:')[1].split()[0])
                controller.kill(); controller.wait(timeout=5)
                until(lambda: not alive(guest_pid) and not alive(timeout_pid))
            finally:
                if controller.poll() is None:
                    controller.kill(); controller.wait()

    def test_cleanup_signals_guest_group(self):
        # Active output outlives the silence allowance, including output
        # without newlines. Once it stops, the independent watcher expires.
        code = ('import os,time; '
                '[(os.write(1,b"."),time.sleep(.1)) for _ in range(12)]; '
                'time.sleep(60)')
        started = time.monotonic()
        with GuestProcess([sys.executable, '-c', code], timeout=.4,
                          stdout=subprocess.PIPE) as active:
            output, _ = active.communicate(timeout=10)
        self.assertEqual(output, b'.'*12)
        self.assertEqual(active.returncode, 124)
        self.assertGreater(time.monotonic() - started, 1.3)
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / 'pid'
            child = GuestProcess(['sh', '-c', f'sleep 60 & echo $! > {pidfile}; wait'], timeout=60)
            try:
                until(lambda: pid_record_ready(pidfile))
                descendant = int(pidfile.read_text())
                child.terminate(); child.wait(timeout=5)
                until(lambda: not alive(descendant))
            finally:
                if child.poll() is None:
                    child.kill(); child.wait()
