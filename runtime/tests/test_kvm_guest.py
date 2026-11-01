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


class GuestLifecycle(unittest.TestCase):
    def test_warm_launcher_waits_before_starting_timeout(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as tmp:
            folder = Path(tmp)
            memory = folder/'meminfo'
            marker = folder/'started'
            script = folder/'kvm_guest.py'
            source = (Path(__file__).resolve().parents[2]/'tools/kvm_guest/__init__.py').read_text()
            source = source.replace("Path('/proc/meminfo')", f'Path({str(memory)!r})')
            source = source.replace('time.sleep(10)', 'time.sleep(.01)')
            script.write_text(source)
            memory.write_text(f'MemAvailable: {5*1024*1024} kB\n')
            # Retained controllers already have this command protocol, even
            # when their imported GuestProcess has no memory-start check.
            command = [sys.executable, str(script), '--owned-exec', str(os.getpid()),
                       'timeout', '--signal=TERM', '--kill-after=5s', '2s',
                       sys.executable, str(script), '--owned-exec', '0',
                       sys.executable, '-c',
                       f'from pathlib import Path; Path({str(marker)!r}).write_text("started")']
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
        child = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2]/'tools/kvm_guest/__init__.py'),
                                '--timeout', '.2', 'sleep', '60'], timeout=5)
        self.assertEqual(child.returncode, 124)

    def test_dead_parent_startup(self):
        child = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2]/'tools/kvm_guest/__init__.py'),
                                '--owned-exec', str(os.getpid()+1), 'sleep', '60'],
                               capture_output=True, timeout=5)
        self.assertNotEqual(child.returncode, 0)
        self.assertIn(b'controller exited before launcher startup', child.stderr)

    def test_timeout_kills_term_ignoring_guest(self):
        # The timeout can expire before a busy host starts the inner Python.
        # Keep TERM pending until that process has installed its handler.
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
        try:
            child = GuestProcess([sys.executable, '-c',
                'import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); '
                'signal.pthread_sigmask(signal.SIG_UNBLOCK,{signal.SIGTERM}); '
                'print("ready",flush=True); time.sleep(60)'],
                timeout=.5, stdout=subprocess.PIPE)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        output, _ = child.communicate(timeout=8)
        self.assertEqual(output, b'ready\n')
        self.assertEqual(child.returncode, -signal.SIGKILL)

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
            argv = [sys.executable, str(Path(__file__).resolve().parents[2]/'tools/kvm_guest/__init__.py'),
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


class GuestOutputTransport(unittest.TestCase):
    def test_failed_ram_helper_preserves_the_archive_and_legacy_framing(self):
        import base64
        from tools.kvm_guest.memory import ram_export
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            archive = folder/'archive with spaces'
            original = bytes(range(256))*2
            archive.write_bytes(original)
            helper = folder/'helper'
            # A pagemap failure can follow the first RAM header. No complete
            # memory export exists; the original archive must still arrive.
            helper.write_text('#!/bin/sh\necho RT_RAM_BEGIN 512 fixturehash\nexit 1\n')
            helper.chmod(0o755)
            for framing in ('RT_COMPONENT_RESULTS', 'WK_RESULTS'):
                script = ram_export(archive, framing).replace(
                    '/wk-export ', shlex.quote(str(helper))+' ').replace(
                    '/proc/self/pagemap', shlex.quote(str(archive)))
                # A failed mount must not trip the caller's errexit before
                # the unavailable helper can return the serial archive.
                script = script.replace(shlex.quote(str(archive))+' ]; then',
                                        shlex.quote(str(folder/'absent'))+' ]; then')
                script = script.replace('/bin/busybox mount -t proc proc /proc', '/bin/false')
                result = subprocess.run(['/bin/busybox', 'sh', '-e', '-c', script],
                                        capture_output=True, check=True)
                data = result.stdout.split((framing+'_BEGIN\n').encode(), 1)[1]
                encoded, after = data.split((framing+'_END').encode(), 1)
                self.assertEqual(base64.b64decode(encoded), original)
                self.assertEqual(after.strip(), b'')
                self.assertEqual(archive.read_bytes(), original)

    def test_success_and_compare_do_not_repeat_serial_framing(self):
        from tools.kvm_guest import guest_export
        from tools.kvm_guest.memory import ram_export
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp)/'archive'
            archive.write_bytes(b'result')
            helper = Path(tmp)/'helper'
            helper.write_text('#!/bin/sh\necho RAM_OK\n')
            helper.chmod(0o755)
            script = ram_export(archive).replace('/wk-export ',
                shlex.quote(str(helper))+' ').replace('/proc/self/pagemap',
                shlex.quote(str(archive)))
            result = subprocess.run(['/bin/busybox', 'sh', '-c', script],
                                    capture_output=True, check=True)
            self.assertEqual(result.stdout.strip(), b'RAM_OK')
            with patch.dict(os.environ, {'KVM_EXPORT_TRANSPORT': 'compare'}):
                self.assertEqual(guest_export(archive=archive).count(
                    'echo RT_COMPONENT_RESULTS_BEGIN'), 1)


class GuestInputFiles(unittest.TestCase):
    def test_both_input_forms_preserve_all_file_bytes_and_permissions(self):
        import tarfile
        from tools.kvm_guest import stage_inputs
        with tempfile.TemporaryDirectory(dir='/var/tmp') as tmp:
            root = Path(tmp)
            source = root/'source'
            source.write_bytes(bytes(range(256))*1024)
            alias = root/'alias'
            alias.symlink_to(source)
            files = {'nested/payload with spaces': alias, 'other': source}
            qemu_args = ['-drive', 'if=virtio,file=original,, disk,readonly=on',
                         '-device', 'virtio-serial-pci']
            for block in (False, True):
                fs = root/str(block)/'fs'
                fs.mkdir(parents=True)
                script, args = stage_inputs(fs, files, block=block, qemu_args=qemu_args)
                if block:
                    with tarfile.open(fs.parent/'inputs.tar') as archive:
                        self.assertEqual(set(archive.getnames()), set(files))
                        for name, path in files.items():
                            member = archive.getmember(name)
                            self.assertTrue(member.isfile())
                            self.assertEqual(member.mode, 0o755)
                            self.assertEqual(archive.extractfile(member).read(), path.read_bytes())
                    self.assertFalse((fs/'other').exists())
                    self.assertIn('ebpfos-inputs', script)
                    self.assertIn('"read-only": true', args[-3])
                    self.assertIn('if=none,file=original,, disk,readonly=on,', args[1])
                    self.assertEqual(args[2:4], qemu_args[2:4])
                    self.assertEqual(args[-2:], ['-device', 'virtio-blk-pci,drive=ebpfos-inputs,serial=ebpfos-inputs'])
                    self.assertEqual(args[4], '-device')
                    self.assertTrue(args[5].startswith('virtio-blk-pci,drive='))
                else:
                    self.assertEqual((script, args), ('', qemu_args))
                    for name, path in files.items():
                        self.assertEqual((fs/name).read_bytes(), path.read_bytes())
                        self.assertEqual((fs/name).stat().st_mode & 0o777, 0o755)
