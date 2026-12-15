# SPDX-License-Identifier: GPL-2.0-only
"""Replay one guest's publications, recovery windows and execution samples."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import sys


def stamp(line):
    return float(re.search(r'(\d+\.\d+):', line)[1])


def direct_expiry(trace, first, second, samples, worker):
    """Match the second retransmission and every sample to one timer callback."""
    before, after = trace.split(second)
    start = next(line for line in reversed(before.splitlines())
                 if '[001]' in line and 'timer_expire_entry:' in line)
    timer = re.search(r'timer=(\w+) function=tcp_write_timer ', start)[1]
    end = next(line for line in after.splitlines() if f'timer_expire_exit: timer={timer}' in line)
    assert f'timer_expire_exit: timer={timer}' not in before.split(start)[1]
    pid = int(re.search(r'-(\d+)\s+\[001\]', second)[1])
    assert all(re.search(rf'-{pid}\s+\[001\]', line) for line in (start, end))
    previous, gap = before.split(start)[0].split(first)
    first_start = next(line for line in reversed(previous.splitlines())
                       if '[001]' in line and 'timer_expire_entry:' in line)
    assert f'timer={timer} function=tcp_write_timer ' in first_start
    assert f'timer_expire_exit: timer={timer}' not in previous.split(first_start)[1]
    assert gap.index(f'timer_start: timer={timer} ') < gap.index(f'timer_expire_exit: timer={timer}')
    assert gap.index(f'timer_expire_exit: timer={timer}') < gap.index('stage second ')
    assert stamp(start) <= stamp(second) <= stamp(end)
    last = stamp(start)
    for block in samples.split('\n\n') if samples else []:
        header = block.splitlines()[0]
        assert re.search(rf'\s{pid} \[001\]', header)
        assert last <= stamp(header) <= stamp(end)
        last = stamp(header)
        assert 'tcp_write_timer+' in block and 'run_timer_softirq+' in block
    # Native software events remain visible during the temporary global view.
    lines = trace.splitlines()
    native = [i for i, line in enumerate(lines) if 'native_body:' in line]
    if native:
        left, split, right = map(lines.index, (start, second, end))
        a, b, c = native
        assert left < a < b < split < c < right
        for i in native:
            assert re.search(rf'-{pid}\s+\[001\]', lines[i])
            assert 'native_body: (retransmits_timed_out+0x7/' in lines[i]
            assert stamp(start) <= stamp(lines[i]) <= stamp(end)
            frames = lines[i + 1:i + 16]
            assert '<stack trace>' in frames[0]
            index = frames.index(' => retransmits_timed_out')
            assert frames[index + 1:index + 5] == [
                ' => tcp_retransmit_timer', ' => tcp_write_timer',
                ' => call_timer_fn', ' => run_timer_softirq']
    task = 'worker' if pid == worker else 'idle' if pid == 0 else 'other'
    return task, len(native)


def callbacks(read, mode, worker, timer, trace, loss, second, recovery, samples):
    """Count only rate and state hits on the retransmission stack during loss."""
    def probe(name, offset):
        row, = [r.split() for r in read('live.info').splitlines() if r.split()[1] == name]
        assert offset < int(row[3])
        return int(row[2], 16) + offset

    caller = int(timer[2], 16)
    sites = {'state': probe('cubictcp_state', 119), 'rate': probe('tcp_rate_skb_se', 343),
             'local': int(timer[7], 16) + 29}
    if mode.startswith('a'):
        sites['init'] = probe('cubictcp_init', 12)
    else:
        sites['entry'] = caller + 35
    assert len(set(sites.values())) == 4
    assert sorted(int(v, 16) for v in read('live-' + mode + '.sites').split()) == sorted(sites.values())
    send, first, _ = [stamp(line) for line in trace.splitlines() if 'tracing_mark_write: stage ' in line]
    hits = []
    entries = 0
    for block in samples.split('\n\n') if samples else []:
        header, *frames = block.splitlines()
        assert re.search(rf'^work\s+{worker} \[001\]', header)
        ip = int(re.search(r'mem:0x([a-f0-9]+):x:', header)[1], 16)
        assert int(frames[0].split()[0], 16) == ip
        name, = [k for k, v in sites.items() if v == ip]
        when = stamp(header)
        if name == 'init':
            assert send <= when <= first and 'tcp_init_congestion_control+' in block
        else:
            if name == 'rate' and not stamp(loss) <= when <= stamp(second):
                assert 'tcp_retransmit_timer+' not in block
                continue
            assert 'tcp_retransmit_timer+' in block and 'tcp_release_cb+' in block
            if name == 'entry':
                entries += 1
                continue
            if name == 'local':
                assert int(frames[1].split()[0], 16) == caller + 151
                assert stamp(second) <= when <= stamp(recovery)
            else:
                assert stamp(loss) <= when <= stamp(second)
                if name == 'state':
                    assert 'tcp_set_ca_state+' in block and 'tcp_enter_loss+' in block
                else:
                    assert '__tcp_retransmit_skb+' in block
        hits.append((when, name))
    assert hits == sorted(hits, key=lambda hit: hit[0])
    order = ['init', 'state', 'rate', 'local']
    observed = [name for _, name in hits]
    assert observed == [name for name in order if name in observed]
    return [int(name in observed) if name in sites else '' for name in order] + [
        entries if 'entry' in sites else '']


def replay(directory, callback_report=False):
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
    direct = (directory / 'direct.gz').exists()
    probed = (directory / 'native_probe.gz').exists()
    if callback_report:
        assert not direct and '[mono]' in read('clock').split()
    if probed:
        assert direct and read('native_probe') == 'p:timeout/native_body retransmits_timed_out+7'
    scope = read('direct') if direct else 'cgroup'
    assert scope in ('cgroup', 'global')
    timers, cubic = doc('rate.json'), doc('publish.json')
    for pub, config in [(timers, 'rate'), (cubic, 'readers')]:
        spec = json.loads(Path(__file__).with_name(config + '.json').read_text())
        assert pub['component'] == spec['id'] and pub['policy'] == 'safe'
        assert pub['scope'] == scope
        assert pub['cgroup'] == ('/sys/fs/cgroup/inside' if scope == 'cgroup' else None)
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
    if direct:
        modes = ['ciiisb', 'cooosb', 'cooisb', 'ciiosb', 'ciiiss']
        assert [case.splitlines()[0] for case in cases] == ['aiiisb'] + modes * 2 + ['aiiisb']
        phases = ['before'] + ['live'] * 5 + ['partial'] * 5 + ['after']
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
        recovery = next(line for line in trace.split(second)[1].splitlines()
                        if f' sport={port} ' in line and 'cong_state=0' in line)
        assert not read(label + '.decode') and not read(label + '.err')
        samples = read(label + '.samples')
        stack = trace.split(second)[1].splitlines()[1:14]
        context = 'unknown'
        if ' => tcp_release_cb' in stack:
            context = 'release'
        elif ' => tcp_write_timer' in stack:
            context = 'timer'
        if phase == 'live' and not mode.startswith('c'):
            if callback_report:
                yield (mode, port, context, *callbacks(read, mode, worker, timer, trace, loss,
                                             second, recovery, samples))
            continue
        native, = [int(r.split()[0], 16) for r in read(phase + '.syms').splitlines()
                   if r.split()[2] == 'retransmits_timed_out']
        control = phase in ('before', 'after')
        if direct:
            task, native_count = direct_expiry(trace, first, second, '' if control else samples, worker)
            if not probed:
                assert not native_count
        if control:
            if probed:
                assert native_count == 3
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
            if not direct:
                assert all(re.search(rf'^work\s+{worker} \[001\]', b)
                           for b in samples.split('\n\n'))
            path = 'compiled'
        elif hits and set(hits) == {0}:
            path = 'native'
        elif hits:
            path = 'incomplete'
        if probed:
            if native_count:
                assert not hits or hits == [0, 0, 0]
                path = 'native'
            else:
                assert 0 not in hits
        row = phase, mode, port, context, path, *(hits.count(i) for i in range(4))
        if direct:
            assert context == 'timer'
            row += (scope, task)
            if probed:
                row += (native_count,)
        if not callback_report:
            yield row


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('job', type=int)
    parser.add_argument('out', type=Path)
    parser.add_argument('--callbacks', action='store_true', help='report ordered recovery callbacks')
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    directory = args.out / 'guest'
    header = ['job', 'phase', 'case', 'port', 'context', 'path', 'native', 'call', 'local', 'return']
    if (directory / 'direct.gz').exists():
        header += ['scope', 'interrupted']
    if (directory / 'native_probe.gz').exists():
        header.append('native_trace')
    if args.callbacks:
        header = ['job', 'case', 'port', 'context', 'init', 'loss_state', 'rate', 'local', 'timeout_entry_hits']
    rows = list(replay(directory, args.callbacks))
    writer.writerow(header)
    for row in rows:
        writer.writerow([args.job, *row])
