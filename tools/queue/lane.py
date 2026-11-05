"""Hand an existing Windows lane from its supervisor to a queue completion."""
import argparse
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import time


def publish(path, value):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                     prefix=path.name+'.', delete=False) as stream:
        json.dump(value, stream)
        stream.flush()
        os.fsync(stream.fileno())
        temporary = Path(stream.name)
    os.replace(temporary, path)


@contextmanager
def processes(pids, prior):
    """Pin process objects before the submitting CLI is allowed to finish."""
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE, *([ctypes.POINTER(wintypes.FILETIME)]*4)]
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handles, identities = [], dict(prior)
    try:
        for pid in pids:
            handle = kernel.OpenProcess(0x100000 | 0x1000, False, pid)
            if not handle:
                error = ctypes.get_last_error()
                if error == 87:  # The original process has already gone.
                    continue
                raise ctypes.WinError(error)
            handles.append(handle)
            stamps = [wintypes.FILETIME() for _ in range(4)]
            if not kernel.GetProcessTimes(handle, *[ctypes.byref(s) for s in stamps]):
                raise ctypes.WinError(ctypes.get_last_error())
            created = (stamps[0].dwHighDateTime << 32) | stamps[0].dwLowDateTime
            if str(pid) in prior and prior[str(pid)] != created:
                kernel.CloseHandle(handles.pop())  # PID now names another process.
                continue
            identities[str(pid)] = created
        yield kernel, handles, identities
    finally:
        for handle in handles:
            kernel.CloseHandle(handle)


def completion(route, job, home, lane, log):
    command = shlex.join(['python3', '-m', 'tools.queue', 'wait', job,
                          '--home', home, '--lane', lane])
    command = 'cd /workspaces/repository && '+command+'\n'
    while True:
        result = subprocess.run(['sh', str(route)], input=command, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                encoding='utf-8', errors='replace')
        try:
            receipt = json.loads(result.stdout)
            if (result.returncode == 0 and receipt['job'] == job and
                    isinstance(receipt['returncode'], int) and 'ended' in receipt):
                return receipt
        except (ValueError, KeyError, TypeError):
            pass
        with log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(dict(time=time.time(), returncode=result.returncode,
                                         stdout=result.stdout, stderr=result.stderr))+'\n')
        # Reconnect a failed transport; each successful connection blocks in
        # the queue's event wait rather than periodically asking job status.
        time.sleep(5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wait-pid', type=int, action='append', required=True)
    parser.add_argument('--route', type=Path, required=True, help='existing ws.sh route')
    parser.add_argument('--lane', type=Path, required=True, help='existing local lane directory')
    parser.add_argument('--job', required=True)
    parser.add_argument('--home', default='/workspaces/store/queue')
    parser.add_argument('--remote-lane', required=True)
    parser.add_argument('--resume', type=Path, required=True, help='JSON with exact argv and cwd')
    args = parser.parse_args()
    config = json.loads(args.resume.read_text(encoding='utf-8'))
    ready = args.lane/('job-'+args.job+'-ready.json')
    prior = json.loads(ready.read_text())['processes'] if ready.exists() else {}
    with processes(args.wait_pid, prior) as (kernel, handles, identities):
        # Stop only this lane's old supervisor after the current CLI returns.
        (args.lane/'STOP').touch()
        publish(ready, dict(job=args.job, processes=identities, time=time.time()))
        for handle in handles:
            if kernel.WaitForSingleObject(handle, 0xffffffff) != 0:
                raise ctypes.WinError(ctypes.get_last_error())
    receipt = completion(args.route, args.job, args.home, args.remote_lane,
                         args.lane/('job-'+args.job+'-transport.log'))
    publish(args.lane/('job-'+args.job+'-result.json'), receipt)
    claim = args.lane/('job-'+args.job+'-resume.json')
    try:
        with claim.open('x', encoding='utf-8') as stream:
            json.dump(dict(job=args.job, state='launching', time=time.time()), stream)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        return  # A second adapter must not start another CLI for this job.
    # The durable claim precedes CreateProcess: a crash between them can leave
    # an undelivered resume requiring recovery, but cannot launch two writers.
    with (args.lane/('job-'+args.job+'-resume.log')).open('ab') as log:
        child = subprocess.Popen(config['argv'], cwd=config['cwd'], stdin=subprocess.DEVNULL,
                                 stdout=log, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
    publish(claim, dict(job=args.job, state='launched', pid=child.pid, time=time.time()))
    rc = child.wait()
    publish(claim, dict(job=args.job, state='finished', pid=child.pid,
                        returncode=rc, time=time.time()))


if __name__ == '__main__':
    main()
