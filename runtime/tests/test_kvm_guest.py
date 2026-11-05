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
    def test_warm_launcher_waits_before_starting_timeout(self):
        from unittest.mock import patch
        from tools.kvm_guest import wait_for_guest_memory
        # Initial guest RAM, not hotplug capacity or an outer Python -m,
        # selects the existing large-job rule. Small guests keep six GiB.
        for size, minimum in [(None, 6), ('512', 6), ('8192', 6), ('8193', 12),
                              ('16G', 12), ('size=16G,maxmem=32G', 12),
                              ('size=2G,maxmem=16G', 6)]:
            argv = ['python', '-m', 'outer', 'qemu-system-x86_64']
            if size is not None: argv += ['-m', size]
            with self.subTest(size=size), \
                 patch('tools.kvm_guest.available_memory_gib', side_effect=[minimum-1, minimum]), \
                 patch('tools.kvm_guest.time.sleep') as sleep:
                wait_for_guest_memory(argv=argv)
                sleep.assert_called_once_with(10)
        with patch('tools.kvm_guest.available_memory_gib', side_effect=[11, 12]), \
             patch('tools.kvm_guest.time.sleep') as sleep:
            wait_for_guest_memory('host compiler', minimum=12)
            sleep.assert_called_once_with(10)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            memory = folder/'meminfo'
            marker = folder/'started'
            script = folder/'kvm_guest.py'
            qemu = folder/'qemu-system-x86_64'
            qemu.write_text('#!'+sys.executable+'\nfrom pathlib import Path\n'
                            f'Path({str(marker)!r}).write_text("started")\n')
            qemu.chmod(0o755)
            source = (Path(__file__).resolve().parents[2]/'tools/kvm_guest/__init__.py').read_text()
            source = source.replace("Path('/proc/meminfo')", f'Path({str(memory)!r})')
            source = source.replace('time.sleep(10)', 'time.sleep(.01)')
            script.write_text(source)
            memory.write_text(f'MemAvailable: {5*1024*1024} kB\n')
            # Retained controllers already have this command protocol, even
            # when their imported GuestProcess has no memory-start check.
            command = [sys.executable, str(script), '--owned-exec', str(os.getpid()),
                       'timeout', '--signal=TERM', '--kill-after=5s', '2s',
                       sys.executable, str(script), '--owned-exec-direct', '0', str(qemu)]
            child = subprocess.Popen(command, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, start_new_session=True)
            try:
                time.sleep(2.3)
                self.assertIsNone(child.poll())
                self.assertFalse(marker.exists())
                replacement = memory.with_suffix('.new')
                replacement.write_text(f'MemAvailable: {6*1024*1024} kB\n')
                replacement.replace(memory)
                stdout, stderr = child.communicate(timeout=5)
                self.assertEqual(child.returncode, 0, stderr)
                self.assertTrue(marker.exists())
                self.assertIn(b'KVM start waiting: 5', stdout)
            finally:
                if child.poll() is None:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.communicate(timeout=5)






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
                    # timeout is the direct parent of the guest.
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
