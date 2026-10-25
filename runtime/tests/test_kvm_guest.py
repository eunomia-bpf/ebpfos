#!/usr/bin/env python3
"""Host diagnostics for guest timeout, parent death and group cleanup."""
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
    except FileNotFoundError:
        return False


def until(predicate, seconds=10):
    deadline = time.monotonic() + seconds
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError('lifecycle condition timed out')
        time.sleep(.02)


class GuestLifecycle(unittest.TestCase):
    def test_normal_exit(self):
        with GuestProcess([sys.executable, '-c', 'print("done")'], timeout=2,
                          stdout=subprocess.PIPE) as child:
            output, _ = child.communicate(timeout=5)
        self.assertEqual((child.returncode, output), (0, b'done\n'))

    def test_independent_timeout(self):
        started = time.monotonic()
        child = GuestProcess(['sleep', '60'], timeout=.2)
        self.assertEqual(child.wait(timeout=5), 124)
        self.assertLess(time.monotonic() - started, 5)

    def test_shell_launcher_timeout(self):
        child = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2]/'tools/kvm_guest.py'),
                                '--timeout', '.2', 'sleep', '60'], timeout=5)
        self.assertEqual(child.returncode, 124)

    def test_dead_parent_startup(self):
        child = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2]/'tools/kvm_guest.py'),
                                '--owned-exec', str(os.getpid()+1), 'sleep', '60'],
                               capture_output=True, timeout=5)
        self.assertNotEqual(child.returncode, 0)
        self.assertIn(b'controller exited before launcher startup', child.stderr)

    def test_timeout_kills_term_ignoring_guest(self):
        child = GuestProcess([sys.executable, '-c',
            'import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); time.sleep(60)'],
            timeout=.5)
        self.assertEqual(child.wait(timeout=8), -signal.SIGKILL)

    def test_controller_sigkill(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / 'pid'
            controller_code = (
                'import sys,time; from pathlib import Path; '
                f'sys.path.insert(0,{str(Path(__file__).resolve().parents[2])!r}); '
                'from tools.kvm_guest import GuestProcess; '
                f'p=GuestProcess([sys.executable,"-c",'
                f'"import os,time; from pathlib import Path; Path({str(pidfile)!r}).write_text(str(os.getpid())); time.sleep(60)"],timeout=60); '
                'p.wait()')
            controller = subprocess.Popen([sys.executable, '-c', controller_code])
            try:
                until(pidfile.exists)
                guest_pid = int(pidfile.read_text())
                # timeout is the direct parent of the guest.
                timeout_pid = int(Path(f'/proc/{guest_pid}/status').read_text().split('PPid:')[1].split()[0])
                controller.kill(); controller.wait(timeout=5)
                until(lambda: not alive(guest_pid) and not alive(timeout_pid))
            finally:
                if controller.poll() is None:
                    controller.kill(); controller.wait()

    def test_shell_controller_sigkill(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / 'pid'
            code = ('import os,time; from pathlib import Path; '
                    f'Path({str(pidfile)!r}).write_text(str(os.getpid())); '
                    'time.sleep(60)')
            argv = [sys.executable, str(Path(__file__).resolve().parents[2]/'tools/kvm_guest.py'),
                    '--timeout', '60', sys.executable, '-c', code]
            # The trailing command keeps the shell as the real controller.
            controller = subprocess.Popen(['sh', '-c', shlex.join(argv) + '; :'])
            try:
                until(pidfile.exists)
                guest_pid = int(pidfile.read_text())
                timeout_pid = int(Path(f'/proc/{guest_pid}/status').read_text()
                                  .split('PPid:')[1].split()[0])
                controller.kill(); controller.wait(timeout=5)
                until(lambda: not alive(guest_pid) and not alive(timeout_pid))
            finally:
                if controller.poll() is None:
                    controller.kill(); controller.wait()

    def test_cleanup_signals_guest_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / 'pid'
            child = GuestProcess(['sh', '-c', f'sleep 60 & echo $! > {pidfile}; wait'], timeout=60)
            try:
                until(pidfile.exists)
                descendant = int(pidfile.read_text())
                child.terminate(); child.wait(timeout=5)
                until(lambda: not alive(descendant))
            finally:
                if child.poll() is None:
                    child.kill(); child.wait()


if __name__ == '__main__':
    unittest.main()
