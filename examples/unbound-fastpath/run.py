"""Unbound DNS over TCP with and without the verified fast path scoped to Unbound's cgroup."""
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
GROUP = Path('/sys/fs/cgroup/unbound')
CONFIG = '<4I512s8192s21s36s3x'
DNSPERF = ['dnsperf', '-m', 'tcp', '-s', '127.0.0.1', '-p', '5353', '-d', '/tmp/dns-queries.txt', '-T', '4', '-c', '4', '-q', '4']


def progress(text):
    with open('/dev/console', 'w') as stream:
        stream.write('UNBOUND_FASTPATH ' + text + '\n')


def dns_wire(identifier=0x4242, kind=1, name='benchmark.test.', flags=0x100):
    question = b''.join(bytes([len(label)]) + label.encode() for label in name.rstrip('.').split('.')) + b'\0' + struct.pack('!HH', kind, 1)
    packet = struct.pack('!6H', identifier, flags, 1, 0, 0, 0) + question
    return struct.pack('!H', len(packet)) + packet


WIRE = dns_wire()


def read_response(stream):
    prefix = stream.read(2)
    if len(prefix) != 2:
        raise RuntimeError('short DNS TCP prefix')
    packet = stream.read(struct.unpack('!H', prefix)[0])
    if len(packet) != struct.unpack('!H', prefix)[0]:
        raise RuntimeError('short DNS TCP packet')
    return prefix + packet


def response(wire, native=False):
    with socket.create_connection(('127.0.0.1', 5353), timeout=5) as connection, connection.makefile('rb') as stream:
        if native:
            # A different type delegates this socket to Unbound for good, so the reply is Unbound's own.
            connection.sendall(dns_wire(kind=28))
            read_response(stream)
        connection.sendall(wire)
        return read_response(stream)


def compare(label, fragment=False):
    expected = response(WIRE, native=True)
    with socket.create_connection(('127.0.0.1', 5353), timeout=5) as connection, connection.makefile('rb') as stream:
        if fragment:
            connection.sendall(WIRE[:5])
            time.sleep(.02)
            connection.sendall(WIRE[5:])
        else:
            connection.sendall(WIRE)
        actual = read_response(stream)
    if actual != expected:
        raise RuntimeError('DNS byte mismatch ' + label)
    return dict(equal=True, bytes=len(actual))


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
    assert len(raw) <= 8192 and raw[2:4] == WIRE[2:4] and len(raw) >= 14, 'unexpected reply template'
    fd = map_open('uc1_http_config')
    try:
        map_update(fd, bytes(4), struct.pack(CONFIG, len(WIRE), len(raw), 0, 0, WIRE, raw,
                                             b'SunMonTueWedThuFriSat', b'JanFebMarAprMayJunJulAugSepOctNovDec'))
    finally:
        os.close(fd)


def live_pids():
    running = []
    for pid in (OUT / 'unbound-pids').read_text().split():
        try:
            if Path('/proc/' + pid + '/stat').read_text().rsplit(')', 1)[1].split()[0] not in ('Z', 'X'):
                running.append(int(pid))
        except FileNotFoundError:
            pass
    return running


def shutdown(candidate):
    stop = subprocess.run(['/bin/busybox', 'kill', '-TERM', Path('/tmp/unbound.pid').read_text().strip()], capture_output=True, text=True)
    end = time.monotonic() + 60
    while live_pids() or (candidate and sockets()):
        if time.monotonic() > end:
            raise RuntimeError('Unbound did not drain')
        time.sleep(.05)
    return stop.returncode


def measure(name, seconds):
    directory = OUT / name
    directory.mkdir(exist_ok=True)
    progress(name + ' window start')
    with (directory / 'dnsperf.txt').open('w') as out, (directory / 'dnsperf.stderr').open('w') as err:
        returncode = subprocess.run(DNSPERF + ['-l', str(seconds)], stdout=out, stderr=err).returncode
    progress(name + ' window end')
    text = (directory / 'dnsperf.txt').read_text()

    def number(label):
        found = re.search(re.escape(label) + r'\s*:\s*([0-9]+(?:\.[0-9]+)?)', text, re.I)
        return float(found[1]) if found else None
    latency = number('Average Latency (s)')
    combined = re.search(r'\(min ([0-9.]+), max ([0-9.]+)\)', text, re.I)
    return dict(phase=name, returncode=returncode, queries_per_second=number('Queries per second'),
                queries_sent=int(number('Queries sent')), queries_completed=int(number('Queries completed')),
                queries_lost=int(number('Queries lost')), mean_latency_ms=latency * 1000 if latency is not None else None,
                maximum_latency_ms=float(combined[2]) * 1000 if combined else None,
                response_codes=next((l.split(':', 1)[1].strip() for l in text.splitlines() if 'Response codes:' in l), None))


def component_phase():
    """Runs inside the publication made by image-link."""
    raw = response(WIRE, native=True)
    configure(raw)
    row = dict(before_bytes=compare('before'), fragment_bytes=compare('fragment', True))
    first = stats()
    row.update(measure('component', 30))
    row['fast_path_hits'] = stats() - first
    row['fast_path_share'] = row['fast_path_hits'] / row['queries_completed']
    row['after_bytes'] = compare('after')
    row['shutdown_returncode'] = shutdown(True)
    (OUT / 'component.json').write_text(json.dumps(row) + '\n')
    return row['returncode']


def main():
    rows, publication = [], None
    try:
        for _ in range(100):
            try:
                socket.create_connection(('127.0.0.1', 5353), timeout=.1).close()
                break
            except OSError:
                time.sleep(.05)
        pids = (GROUP / 'cgroup.procs').read_text().split()
        (OUT / 'unbound-pids').write_text('\n'.join(pids) + '\n')
        assert pids and all('/unbound' in Path('/proc/' + pid + '/cgroup').read_text() for pid in pids), 'Unbound is outside its cgroup'
        warm = subprocess.run(DNSPERF + ['-l', '5'], capture_output=True, text=True)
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
        assert all(row['returncode'] == 0 and row['queries_lost'] == 0 for row in rows)
    finally:
        summary = dict(observations=rows, publication={k: publication[k] for k in (
            'returncode', 'publication_error', 'restoration_error', 'linked_entries', 'restored_entries', 'loaded_programs')} if publication else None)
        if len(rows) == 2:
            summary['ratio'] = rows[1]['queries_per_second'] / rows[0]['queries_per_second']
        (OUT / 'result.json').write_text(json.dumps(summary) + '\n')
        print(json.dumps(summary))


if sys.argv[1:] == ['component']:
    raise SystemExit(component_phase())
main()
