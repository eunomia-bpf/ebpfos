#!/usr/bin/env python3
"""Bound a Linux test guest independently of its Python controller.

Both GNU timeout and the guest set PR_SET_PDEATHSIG before exec. No Python
preexec_fn runs in a forked, possibly threaded controller. A private session
lets ordinary controller cleanup signal the whole timeout/guest group.
"""
import ctypes
import math
import os
from pathlib import Path
import signal
import subprocess
import sys


def owned_exec(parent, argv):
    original = os.getppid()
    if original == 1 or (parent and original != parent):
        raise RuntimeError('guest controller exited before launcher startup')
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:  # PR_SET_PDEATHSIG
        raise OSError(ctypes.get_errno(), 'PR_SET_PDEATHSIG')
    if os.getppid() != original:
        raise RuntimeError('guest controller exited while establishing ownership')
    os.execvp(argv[0], argv)


class GuestProcess(subprocess.Popen):
    """Popen-compatible guest with a required, independent wall timeout."""

    def __init__(self, argv, *, timeout, **kwargs):
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('guest timeout must be positive and finite')
        launcher = [sys.executable, str(Path(__file__).resolve()), '--owned-exec']
        command = [*launcher, str(os.getpid()), 'timeout', '--signal=TERM',
                   '--kill-after=5s', f'{timeout}s', *launcher, '0',
                   *map(str, argv)]
        self.host_reclaimed = False
        super().__init__(command, start_new_session=True, **kwargs)

    def _signal_group(self, sig):
        if self.poll() is None:
            try:
                os.killpg(self.pid, sig)
            except ProcessLookupError:
                pass

    def terminate(self):
        self._signal_group(signal.SIGTERM)

    def kill(self):
        self._signal_group(signal.SIGKILL)

    def shutdown(self, grace=5):
        """Allow guest power-off, then reclaim images that only halt."""
        try:
            return self.wait(timeout=grace)
        except subprocess.TimeoutExpired:
            self.host_reclaimed = True
            self.terminate()
            try:
                return self.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.kill()
                return self.wait()


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == '--timeout':
        seconds = float(sys.argv[2])
        if not math.isfinite(seconds) or seconds <= 0:
            raise SystemExit('guest timeout must be positive and finite')
        owned_exec(os.getppid(), ['timeout', '--signal=TERM', '--kill-after=5s',
            f'{seconds}s', sys.executable, str(Path(__file__).resolve()),
            '--owned-exec', '0', *sys.argv[3:]])
    elif len(sys.argv) >= 4 and sys.argv[1] == '--owned-exec':
        owned_exec(int(sys.argv[2]), sys.argv[3:])
    else:
        raise SystemExit('usage: kvm_guest.py --timeout SECONDS COMMAND [ARG ...]')
