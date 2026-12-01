"""Apache with and without the verified HTTP fast path scoped to Apache's cgroup."""
import ctypes
import json
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import sys
import time
from tools.eval.workloads.tcp_receive_guest import bpf, map_lookup, map_open, map_update

OUT = Path('/output')
GROUP = Path('/sys/fs/cgroup/apache')
WIRE = b'GET / HTTP/1.1\r\nHost: 127.0.0.1:8080\r\n\r\n'
CONFIG = '<4I512s8192s21s36s3x'
WRK = ['wrk', '--latency', '-t4', '-c32']


def progress(text):
    with open('/dev/console', 'w') as stream:
        stream.write('APACHE_FASTPATH ' + text + '\n')


def read_response(stream):
    status = stream.readline()
    headers = []
    while True:
        line = stream.readline()
        if not line:
            raise RuntimeError('EOF in HTTP headers')
        headers.append(line)
        if line == b'\r\n':
            break
    length = int(next(l.split(b':', 1)[1] for l in headers if l.lower().startswith(b'content-length:')))
    body = stream.read(length)
    if len(body) != length:
        raise RuntimeError('short HTTP body')
    return status + b''.join(headers) + body


def exchange(wire, fragment=False):
    with socket.create_connection(('127.0.0.1', 8080), timeout=5) as connection:
        if fragment:
            connection.sendall(wire[:10])
            time.sleep(.02)
            connection.sendall(wire[10:])
        else:
            connection.sendall(wire)
        with connection.makefile('rb') as stream:
            return read_response(stream)


def oracle():
    # An extra header is outside the fixed request, so Apache itself answers.
    return exchange(WIRE[:-2] + b'X-Native-Oracle: 1\r\n\r\n')


def compare(label, fragment=False):
    attempts = []
    for _ in range(5):
        native, actual = oracle(), exchange(WIRE, fragment)
        attempts.append(dict(equal=actual == native, native_bytes=len(native), actual_bytes=len(actual)))
        if actual == native:
            return attempts
        date = lambda data: next(l for l in data.split(b'\r\n') if l.startswith(b'Date: '))
        if date(actual) == date(native):
            break
    raise RuntimeError('HTTP byte mismatch ' + label + ' ' + repr(attempts))


def stats():
    fd = map_open('uc1_http_stats')
    try:
        cpus = 0
        for part in Path('/sys/devices/system/cpu/possible').read_text().strip().split(','):
            cpus += int(part.split('-')[1]) - int(part.split('-')[0]) + 1 if '-' in part else 1
        return sum(h for h, _ in struct.iter_unpack('QQ', map_lookup(fd, bytes(4), 16 * cpus)))
    finally:
        os.close(fd)


def sockets():
    fd = map_open('uc1_http_sock')
    count, previous = 0, None
    try:
        while True:
            old = ctypes.create_string_buffer(previous) if previous is not None else None
            following = ctypes.create_string_buffer(8)
            try:
                bpf(4, struct.pack('IIQQQ', fd, 0, ctypes.addressof(old) if old else 0, ctypes.addressof(following), 0))
            except OSError as error:
                if error.errno == 2:
                    return count
                raise
            previous, count = bytes(following), count + 1
    finally:
        os.close(fd)


def configure(raw):
    offset = raw.index(b'Date: ') + 6
    assert len(raw) <= 8192 and raw[offset + 29:offset + 31] == b'\r\n', 'unexpected reply template'
    fd = map_open('uc1_http_config')
    try:
        map_update(fd, bytes(4), struct.pack(CONFIG, len(WIRE), len(raw), offset, 0, WIRE, raw,
                                             b'SunMonTueWedThuFriSat', b'JanFebMarAprMayJunJulAugSepOctNovDec'))
    finally:
        os.close(fd)


def live_pids():
    running = []
    for pid in (OUT / 'apache-pids').read_text().split():
        try:
            if Path('/proc/' + pid + '/stat').read_text().rsplit(')', 1)[1].split()[0] not in ('Z', 'X'):
                running.append(int(pid))
        except FileNotFoundError:
            pass
    return running


def shutdown(candidate):
    stop = subprocess.run(['apache2', '-f', '/tmp/apache.conf', '-k', 'graceful-stop'], capture_output=True, text=True)
    end = time.monotonic() + 60
    while live_pids() or (candidate and sockets()):
        if time.monotonic() > end:
            raise RuntimeError('Apache did not drain')
        time.sleep(.05)
    return stop.returncode


def measure(name, seconds):
    directory = OUT / name
    directory.mkdir(exist_ok=True)
    progress(name + ' window start')
    command = WRK + ['-d' + str(seconds) + 's', 'http://127.0.0.1:8080/']
    with (directory / 'wrk.txt').open('w') as out, (directory / 'wrk.stderr').open('w') as err:
        returncode = subprocess.run(command, stdout=out, stderr=err).returncode
    progress(name + ' window end')
    text = (directory / 'wrk.txt').read_text()
    p99 = re.search(r'^\s+99%\s+([\d.]+)(us|ms|s)\s*$', text, re.M)
    errors = re.search(r'Socket errors:(.*)', text)
    non_2xx = re.search(r'Non-2xx or 3xx responses: (\d+)', text)
    return dict(phase=name, returncode=returncode, requests_per_second=float(re.search(r'^Requests/sec:\s+([\d.]+)', text, re.M)[1]),
                requests=int(re.search(r'(\d+) requests in', text)[1]),
                p99_ms=float(p99[1]) * dict(us=.001, ms=1, s=1000)[p99[2]] if p99 else None,
                socket_errors=errors[1].strip() if errors else None, non_2xx=int(non_2xx[1]) if non_2xx else 0)


def component_phase():
    """Runs inside the publication made by image-link."""
    raw = oracle()
    assert raw.split(b'\r\n\r\n', 1)[1] == bytes(4096), 'Apache file differs from fixture'
    configure(raw)
    row = dict(before_bytes=compare('before'), fragment_bytes=compare('fragment', True))
    first = stats()
    row.update(measure('component', 30))
    row['fast_path_hits'] = stats() - first
    row['fast_path_share'] = row['fast_path_hits'] / row['requests']
    row['after_bytes'] = compare('after')
    row['shutdown_returncode'] = shutdown(True)
    (OUT / 'component.json').write_text(json.dumps(row) + '\n')
    return row['returncode']


def main():
    rows, publication = [], None
    try:
        pids = (GROUP / 'cgroup.procs').read_text().split()
        (OUT / 'apache-pids').write_text('\n'.join(pids) + '\n')
        assert pids and all('/apache' in Path('/proc/' + pid + '/cgroup').read_text() for pid in pids), 'Apache is outside its cgroup'
        warm = subprocess.run(WRK + ['-d5s', 'http://127.0.0.1:8080/'], capture_output=True, text=True)
        assert warm.returncode == 0, warm.stderr
        rows.append(measure('native', 30))
        result = subprocess.run(
            ['/usr/local/bin/image-link', '--result', '/output/publication.json', '--jit-metadata', '--load-verified-tiers',
             '--cgroup', str(GROUP), '/workspace/package/image.tsv', '--', sys.executable, str(Path(__file__).resolve()), 'component'],
            stdout=(OUT / 'publication.stdout').open('w'), stderr=(OUT / 'publication.stderr').open('w'))
        assert result.returncode == 0, (OUT / 'publication.stderr').read_text()[-2000:]
        rows.append(json.loads((OUT / 'component.json').read_text()))
        publication = json.loads((OUT / 'publication.json').read_text())
        assert publication['returncode'] == publication['publication_error'] == publication['restoration_error'] == 0
        assert publication['linked_entries'] == publication['restored_entries'] == 2
        assert publication['loaded_programs'] == dict(verified=2, trusted=0)
        assert all(row['returncode'] == 0 and row['non_2xx'] == 0 for row in rows)
    finally:
        summary = dict(observations=rows, publication={k: publication[k] for k in (
            'returncode', 'publication_error', 'restoration_error', 'linked_entries', 'restored_entries', 'loaded_programs')} if publication else None)
        if len(rows) == 2:
            summary['ratio'] = rows[1]['requests_per_second'] / rows[0]['requests_per_second']
        (OUT / 'result.json').write_text(json.dumps(summary) + '\n')
        print(json.dumps(summary))


if sys.argv[1:] == ['component']:
    raise SystemExit(component_phase())
main()
