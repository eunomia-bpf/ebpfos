# SPDX-License-Identifier: GPL-2.0-only
"""Replay one guest's publications, recovery windows and execution samples."""
import csv
import gzip
import json
from pathlib import Path
import re
import sys


def replay(directory):
    def read(name):
        return gzip.open(directory / (name + '.gz'), 'rt').read().strip()

    def doc(name):
        return json.loads(read(name))

    def listing(phase):
        items = doc(phase + '.list')
        for item in items:
            assert not item.pop('kernel')['detached']
        return sorted(items, key=lambda p: p['id'])

    assert read('launch.rc') == '0' and not read('worker.err')
    timers, cubic = doc('rate.json'), doc('publish.json')
    for pub, config in [(timers, 'rate'), (cubic, 'readers')]:
        spec = json.loads(Path(__file__).with_name(config + '.json').read_text())
        assert pub['component'] == spec['id'] and pub['policy'] == 'safe'
        assert pub['scope'] == 'cgroup' and pub['cgroup'] == '/sys/fs/cgroup/inside'
        assert pub['tier'] == 'verified'
        assert pub['entry_tiers'] == dict.fromkeys(spec['entry_points'], 'verified')
    assert timers['id'] != cubic['id']
    assert listing('before') == listing('after') == []
    assert listing('live') == sorted([timers, cubic], key=lambda p: p['id'])
    assert doc('rollback.json')['rolled_back'] == cubic['id']
    assert doc('rate-rollback.json')['rolled_back'] == timers['id']
    assert listing('partial') == [timers]

    def timer_info(phase):
        row, = [r.split() for r in read(phase + '.info').splitlines()
                if r.split()[1] == 'retransmits_tim']
        return row

    timer = timer_info('timer')
    assert timer == timer_info('live') == timer_info('partial')
    base, local = int(timer[2], 16), int(timer[7], 16)
    code = gzip.open(directory / 'timer.bin.gz', 'rb').read()
    assert code == gzip.open(directory / 'partial.bin.gz', 'rb').read()
    assert len(code) == int(timer[3]) == int(timer[6]) + int(timer[8])
    assert code[146] == 0xe8 and base + 151 + int.from_bytes(code[147:151], 'little', signed=True) == local

    worker = int(read('target'))
    cases = read('worker.log').split('case=')[1:]
    phases = ['before'] + ['live'] * 17 + ['partial'] * 5 + ['after']
    seen = set()
    for phase, case in zip(phases, cases, strict=True):
        mode, *events = case.splitlines()
        label = phase + '-' + mode
        assert label not in seen
        seen.add(label)
        port = int(re.search(rf'sender={worker} port=(\d+)', case)[1])
        assert [e for e in events if e.startswith('pending=')] == [
            f'pending=1 retrans_at_move={i}' for i in range(2)]
        assert events[-1] == 'retrans=2 cwnd=10/1/10 ssthresh=2147483647/7/2147483647'
        trace = read(label + '.trace')
        saved, total = re.search(r'entries-in-buffer/entries-written: (\d+)/(\d+)', trace).groups()
        assert saved == total and 'LOST EVENTS' not in trace
        stages = re.findall(rf'work-{worker}\s+.*tracing_mark_write: stage (\w+) (\w+)', trace)
        assert stages == list(zip(['send', 'first', 'second'],
                                  ['inside' if c == 'i' else 'outside' for c in mode[1:4]]))
        first, second = [line for line in trace.splitlines()
                         if 'tcp_retransmit_skb:' in line and f' sport={port} ' in line]
        assert all('err=0' in line for line in [first, second])
        assert re.search(r'skaddr=(\w+)', first)[1] == re.search(r'skaddr=(\w+)', second)[1]
        loss, = [line for line in trace.splitlines()
                 if f' sport={port} ' in line and 'cong_state=4' in line]
        assert trace.index('stage first ') < trace.index(first) < trace.index('stage second ')
        assert trace.index('stage second ') < trace.index(loss) < trace.index(second)
        assert any(f' sport={port} ' in line and 'cong_state=0' in line
                   for line in trace.split(second)[1].splitlines())
        assert not read(label + '.decode') and not read(label + '.err')
        samples = read(label + '.samples')
        if phase == 'live' and not mode.startswith('c'):
            continue
        native, = [int(r.split()[0], 16) for r in read(phase + '.syms').splitlines()
                   if r.split()[2] == 'retransmits_timed_out']
        if phase in ('before', 'after'):
            assert f'mem:0x{native + 7:x}:x:' in samples
            continue
        sites = [native + 7, base + 146, local + 29, base + 151]
        assert [int(v, 16) for v in read(label + '.sites').split()] == sites
        hits = []
        for block in samples.split('\n\n') if samples else []:
            header, *frames = block.splitlines()
            ip = int(re.search(r'mem:0x([a-f0-9]+):x:', header)[1], 16)
            assert int(frames[0].split()[0], 16) == ip
            if ip == local + 29:
                assert int(frames[1].split()[0], 16) == base + 151
            assert 'tcp_retransmit_timer+' in block
            hits.append(sites.index(ip))
        path = 'unobserved'
        if hits == [1, 2, 3]:
            assert all(re.search(rf'^work\s+{worker} \[001\]', b)
                       for b in samples.split('\n\n'))
            path = 'compiled'
        elif hits and set(hits) == {0}:
            path = 'native'
        elif hits:
            path = 'incomplete'
        stack = trace.split(second)[1].splitlines()[1:14]
        context = 'unknown'
        if ' => tcp_release_cb' in stack:
            context = 'release'
        elif ' => tcp_write_timer' in stack:
            context = 'timer'
        yield phase, mode, port, context, path, *(hits.count(i) for i in range(4))


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['job', 'phase', 'case', 'port', 'context', 'path', 'native', 'call', 'local', 'return'])
    for row in replay(Path(sys.argv[2]) / 'guest'):
        writer.writerow([int(sys.argv[1]), *row])
