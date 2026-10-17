#!/usr/bin/env python3
"""Extract actual native buffer moves/splits and future methods after RCU."""
import argparse
import csv
import gzip
from pathlib import Path
import re

STAGES = ('start', 'transferred', 'bound', 'file_closed', 'source_drained', 'source_closed', 'grace', 'held', 'done')
ATTRS = ('present', 'slots', 'len', 'offset', 'flags', 'refs', 'mapping', 'version', 'page_match')


def queue(r, stage, q, present, size, offset=0, flags=0, refs=0, mapping=0, version=0):
    wanted = (present, 1, size, offset, flags, refs, mapping, version, 1) if size else (present, 0, 0, 0, 0, 0, 0, 0, 0)
    assert tuple(r[f'{stage}_q{q}_{k}'] for k in ATTRS) == wanted, (r['index'], stage, q)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--failed-run', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    raw = gzip.decompress((a.run/'console.log.gz').read_bytes()).decode()
    assert 'PX1_EXIT=0' in raw and not any(x in raw for x in ('PX1_FAIL', 'WARNING:', 'Oops:', 'kernel BUG'))
    assert re.findall(r'PX1_RESULT cases=(\d+) calls=(\d+) active=(\d+) status=(\w+)', raw) == [('72', '732', '0', 'pass')]
    assert re.findall(r'PX1_CLIENT cases=(\d+) old_future_cases=(\d+) get_entries=(\d+) old_releases=(\d+) new_releases=(\d+) received_bytes=(\d+) status=(\w+)', raw) == [('72', '36', '48', '36', '84', '98880', 'pass')]
    # An intact notice inserted before an existing value; raw stays unchanged.
    pattern = r'(?<=file_closed_q1_len=)\[\s*3\.816069\] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3\r?\n(?=7 file_closed_q1_offset=0)'
    insertions = list(re.finditer(pattern, raw))
    assert len(insertions) <= 1
    parsed = raw
    for match in insertions:
        assert re.findall(r'PX1_ROW index=(\d+)', raw[:match.start()])[-1] == '0'
        parsed = parsed.replace(match.group(), '', 1)
    rows = []
    for line in parsed.splitlines():
        if 'PX1_ROW' not in line:
            continue
        assert line.startswith('PX1_ROW ')
        pairs = re.findall(r'(\w+)=([^\s]+)', line[len('PX1_ROW '):])
        assert len(pairs) == 307, (len(pairs), line)
        r = {k: int(v) for k, v in pairs}
        assert len(r) == len(pairs)
        rows.append(r)
    assert len(rows) == 72 and [r['index'] for r in rows] == list(range(72))
    for r in rows:
        kind, transfer, method, size, repeat = (r[k] for k in ('kind', 'transfer', 'method', 'bytes', 'repeat'))
        assert kind in (0, 1) and transfer in (0, 1, 2) and method in (0, 1) and size in (7, 17, 4096) and repeat in (0, 1)
        assert r['index'] == kind*36+transfer*12+method*6+(7, 17, 4096).index(size)*2+repeat
        moved = size if transfer == 0 else 1 if transfer == 1 else size//2
        offset = 123 if kind and size == 7 else 17 if kind and size == 17 else 0
        assert r['offset'] == offset and r['moved'] == moved
        base, flags = r['start_q0_refs'], 0 if kind else 16
        assert base >= 1+kind
        destination_flags = flags if transfer == 0 else 0
        queue(r, 'start', 0, 1, size, offset, flags, base, kind, 1)
        queue(r, 'start', 1, 1, 0)
        for stage in ('transferred', 'bound', 'file_closed'):
            refs = base+int(transfer != 0) if stage != 'file_closed' else 1+int(transfer != 0)
            mapping = kind if stage != 'file_closed' else 0
            queue(r, stage, 0, 1, size-moved, offset+moved, flags, refs, mapping, 1 if stage == 'transferred' else 2)
            queue(r, stage, 1, 1, moved, offset, destination_flags, refs, mapping, 2 if stage != 'transferred' and method else 1)
        for stage in ('source_drained', 'source_closed', 'grace', 'held'):
            queue(r, stage, 0, int(stage == 'source_drained'), 0)
            queue(r, stage, 1, 1, moved, offset, destination_flags, 1, 0, 2 if method else 1)
        queue(r, 'done', 0, 0, 0)
        queue(r, 'done', 1, 1, 0)
        source_reads = 0 if transfer == 0 else 2
        destination_reads = 1+int(moved > 1)
        after_source = ('source_drained', 'source_closed', 'grace', 'held', 'done')
        for stage in STAGES:
            for version in ('old', 'new'):
                assert r[f'{stage}_{version}_gets'] == (int(transfer != 0) if stage != 'start' and version == 'old' else 0)
                confirms = source_reads if stage in after_source and version == 'new' else 0
                releases = int(transfer != 0) if stage in after_source and version == 'new' else 0
                if stage == 'done' and (version == 'new') == bool(method):
                    confirms += destination_reads
                    releases += 1
                assert r[f'{stage}_{version}_confirms'] == confirms
                assert r[f'{stage}_{version}_releases'] == releases
                assert r[f'{stage}_{version}_steals'] == 0
                for hook, count in (('confirm', confirms), ('release', releases)):
                    stamp = r[f'{stage}_{version}_{hook}_ns']
                    if not count:
                        assert stamp == 0
                    elif stage == 'done' and (version == 'new') == bool(method):
                        assert r['destination_drain_begin_ns'] <= stamp <= r['destination_drain_end_ns']
                    else:
                        assert r['source_drain_begin_ns'] <= stamp <= r['source_drain_begin_ns']+r['source_drain_ns']
        assert r['bind_count'] == int(transfer != 0)+method
        assert r['bind_call_ns'] >= r['bind_store_ns'] >= 0
        if not r['bind_count']:
            assert r['bind_call_ns'] == r['bind_store_ns'] == 0
        for name in ('transfer', 'grace', 'destination_drain'):
            assert r[name+'_ns'] == r[name+'_end_ns']-r[name+'_begin_ns'] > 0
        assert r['source_drain_ns'] > 0 and r['source_close_ns'] > 0
        timeline = [r['start_observed_ns'], r['transfer_begin_ns'], r['transfer_end_ns'], r['transferred_observed_ns'],
                    r['bound_observed_ns'], r['file_closed_observed_ns'], r['source_drain_begin_ns'],
                    r['source_drain_begin_ns']+r['source_drain_ns'], r['source_drained_observed_ns'], r['source_closed_observed_ns'],
                    r['grace_begin_ns'], r['grace_end_ns'], r['grace_observed_ns'], r['held_observed_ns'],
                    r['destination_drain_begin_ns'], r['destination_drain_end_ns'], r['done_observed_ns']]
        assert 0 < timeline[0] and timeline == sorted(timeline)
        assert r['old_future'] == int(not method) and r['received_bytes'] == size and r['eof_pipes'] == 2
        assert r['source_errors'] == r['history_errors'] == 0
        r['observed_hold_ns'] = r['held_observed_ns']-r['grace_observed_ns']
        r['old_release_after_grace_ns'] = r['done_old_release_ns']-r['grace_end_ns'] if not method else 0
        r['get_free_transfer'] = int(transfer == 0 and r['transferred_old_gets'] == 0)
        r['added_reference'] = r['transferred_q1_refs']-r['start_q0_refs']
    totals = dict(cases=72, whole_transfers=sum(r['get_free_transfer'] for r in rows),
                  old_future_cases=sum(r['old_future'] for r in rows), get_entries=sum(r['done_old_gets'] for r in rows),
                  old_confirms=sum(r['done_old_confirms'] for r in rows), new_confirms=sum(r['done_new_confirms'] for r in rows),
                  old_releases=sum(r['done_old_releases'] for r in rows), new_releases=sum(r['done_new_releases'] for r in rows),
                  received_bytes=sum(r['received_bytes'] for r in rows), eof_pipes=sum(r['eof_pipes'] for r in rows), calls=732)
    assert totals == dict(cases=72, whole_transfers=24, old_future_cases=36, get_entries=48, old_confirms=60,
                         new_confirms=156, old_releases=36, new_releases=84, received_bytes=98880, eof_pipes=144, calls=732)
    failures = []
    if a.failed_run:
        log = gzip.decompress((a.failed_run/'build.log.gz').read_bytes()).decode()
        source = gzip.decompress((a.failed_run/'client-first-failure.cpp.gz').read_bytes()).decode()
        assert '[-Werror=misleading-indentation]' in log and 'client.cpp:49:3: error:' in log
        assert 'if (transfer!=0) bind(0); if (method==1) bind(1);' in source
        assert not (a.failed_run/'console.log.gz').exists()
        failures.append(dict(run=str(a.failed_run), record='host-build-failure', failure_stage='native-C++-client',
                             failure_flag='-Werror=misleading-indentation', error_count=1, compiler_returncode=1, kvm_executed=0))
    fields = ['run', 'record']+list(rows[0])+['inserted_fragment', 'console_reassemblies', 'failure_stage', 'failure_flag',
              'error_count', 'compiler_returncode', 'kvm_executed']+['total_'+k for k in totals]
    with a.out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow(dict(run=str(a.run), record='case', **r))
        w.writerow(dict(run=str(a.run), record='client-result', total_cases=72, total_old_future_cases=36,
                        total_get_entries=48, total_old_releases=36, total_new_releases=84, total_received_bytes=98880))
        w.writerow(dict(run=str(a.run), record='module-result', total_cases=72, total_calls=732))
        w.writerow(dict(run=str(a.run), record='derived-totals', **{'total_'+k: v for k, v in totals.items()}))
        for failure in failures:
            w.writerow(failure)
        for match in insertions:
            w.writerow(dict(run=str(a.run), record='console-reassembly', index=0,
                            inserted_fragment=match.group().rstrip(), console_reassemblies=1))
    assert a.out.stat().st_size <= 1_000_000
    print(totals)
    print('CSV', len(rows)+3+len(failures)+len(insertions), 'records', a.out.stat().st_size, 'bytes')
    for transfer in (0, 1, 2):
        for method in (0, 1):
            subset = [r for r in rows if r['transfer'] == transfer and r['method'] == method]
            print('transfer', transfer, 'method', method, 'cases', len(subset))
            for name in ('transfer_ns', 'bind_call_ns', 'bind_store_ns', 'grace_ns', 'observed_hold_ns', 'old_release_after_grace_ns'):
                print(name, min(r[name] for r in subset), max(r[name] for r in subset))


if __name__ == '__main__':
    main()
