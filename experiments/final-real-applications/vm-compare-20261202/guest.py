"""Guest coordination for the VM comparison; application commands come from network.py."""
import argparse
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import time


def mark(name, **fields):
    print('VMCOMPARE '+json.dumps(dict(event=name, monotonic_ns=time.monotonic_ns(),
                                     realtime_ns=time.time_ns(), **fields)), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--postgres', action='store_true')
    parser.add_argument('--hold', action='store_true')
    parser.add_argument('--service-ready', action='store_true')
    args = parser.parse_args()
    if args.service_ready:
        mark('service_ready')
        return
    if args.hold:
        ready = Path('/output/publication-ready.pending')
        ready.write_text(json.dumps(dict(monotonic_ns=time.monotonic_ns(), realtime_ns=time.time_ns())))
        ready.rename('/output/publication-ready.json')
        while not Path('/output/publication-release').exists():
            time.sleep(.01)
        return
    pg = publisher = None
    mark('ready')
    for line in open('/dev/ttyS0'):
        command = line.strip()
        if command == 'VM_CHANGE':
            begin = time.monotonic_ns()
            log = open('/output/publication.log', 'wb')
            publisher = subprocess.Popen([
                '/image-link', '--result', '/output/publication.json', '--jit-metadata',
                '--cgroup', '/sys/fs/cgroup/database', '/switch/image.tsv', '--',
                '/usr/bin/python3.12', '/vm-guest.py', '--hold'], stdout=log, stderr=log)
            while publisher.poll() is None and not Path('/output/publication-ready.json').exists():
                time.sleep(.01)
            ready = Path('/output/publication-ready.json')
            fields = json.loads(ready.read_text()) if ready.exists() else {}
            fields.update(begin_monotonic_ns=begin, publisher_returncode=publisher.poll())
            Path('/output/publication-time.json').write_text(json.dumps(fields))
            mark('setting_ready', **{'publication_'+key: value for key, value in fields.items()})
        elif command == 'VM_START':
            mark('window_begin')
            if args.postgres:
                timed = Path('/pgbench-command').read_text().split(' >', 1)[0]
                pg = subprocess.Popen(shlex.split(timed), stdout=open('/output/database.txt', 'wb'),
                                      stderr=open('/output/database.stderr', 'wb'))
        elif command == 'VM_END':
            mark('window_end')
            if pg is not None:
                if pg.poll() is None:
                    pg.send_signal(signal.SIGALRM)
                Path('/output/segment-pgbench.rc').write_text(str(pg.wait()))
        elif command == 'VM_FINISH':
            if pg is not None:
                if pg.poll() is None:
                    pg.send_signal(signal.SIGALRM)
                    pg.wait()
                Path('/output/segment-pgbench.rc').write_text(str(pg.wait()))
                check = subprocess.run(['pg_amcheck', '--install-missing', '--heapallindexed',
                    '--parent-check', '--jobs=4', '-h', '/data/pg/socket', '-U', 'postgres', 'postgres'],
                    stdout=open('/output/segment-pg-check.txt', 'wb'),
                    stderr=open('/output/segment-pg-check.stderr', 'wb'))
                Path('/output/segment-pg-check.rc').write_text(str(check.returncode))
            if publisher is not None:
                Path('/output/publication-release').touch()
                Path('/output/publication.rc').write_text(str(publisher.wait()))
            if args.postgres:
                status = subprocess.run(['/bin/busybox', 'su', '-s', '/bin/sh', '-c',
                    'pg_ctl -D /data/pg/data -m fast -w stop', 'postgres'],
                    stdout=open('/output/database-stop.txt', 'wb'), stderr=subprocess.STDOUT)
                Path('/output/database-stop.rc').write_text(str(status.returncode))
                subprocess.run(['/bin/busybox', 'sync'], check=True)
                subprocess.run(['/bin/busybox', 'umount', '/data'], check=True)
            mark('finished')
            return


if __name__ == '__main__':
    main()
