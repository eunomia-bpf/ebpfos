#!/usr/bin/env python3
"""Extract native comparisons, actual component calls and retained refusals."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path


def report(raw, destination):
    rows = []
    def read(name):
        return gzip.decompress((raw / name).read_bytes()).decode()
    def add(check, value, unit, evidence):
        rows.append((check, value, unit, str(raw / evidence)))
    name = 'prepare/functions.json.gz'
    prepared = json.loads(read(name))
    assert len(prepared) == 3
    for entry in prepared:
        add(entry['function'], entry['status'], 'preparation_status', name)
        if entry['function'] == 'bpf_strncmp':
            assert entry['status'] == 'emitted'
        else:
            assert entry['reason'] == 'native-entry: no_entry_trace_site'
            add(entry['function'], entry['reason'], 'refusal_before_verification', name)
    name = 'guest/native/launch.rc.gz'
    assert read(name).strip() == '13'
    add('initial_fixture_native_failure', 13, 'launch_rc_before_publication', name)
    name = 'guest/native-serial.log.gz'
    assert 'case 0 row 1 size 8: -1 expected -76' in read(name)
    add('initial_fixture_expected_result', '-76; actual -1', 'fixture_error', name)
    root = 'guest-covered/'
    name = root + 'compiled/session-0/commands.jsonl.gz'
    replies = [json.loads(line) for line in read(name).splitlines()]
    assert len(replies) == 10 and all(v['errno'] == 0 for v in replies)
    for i in (0, 2, 5, 6, 9):
        add('command_' + str(i) + '_' + replies[i]['op'], len(replies[i]['active']),
            'active_bindings', name)
    assert [len(replies[i]['active']) for i in (0, 2, 5, 6, 9)] == [2, 3, 0, 3, 0]
    published = replies[2]['functions']
    assert len(published) == 1 and published[0]['function'] == 'bpf_strncmp'
    assert published[0]['applied'] and published[0]['stage'] == 'current_image_verified'
    add('new_names_published', 1, 'functions', name)
    for i in (1, 3, 4, 7, 8):
        assert replies[i]['children_drained'] and replies[i]['differential']['equal']
    name = root + 'differential.json.gz'
    differentials = json.loads(read(name))
    assert len(differentials) == 5 and all(v['equal'] for v in differentials)
    add('separate_native_boot_differentials', len(differentials), 'files', name)
    oracle = read(root + 'native/strings.csv.gz')
    cases = list(csv.DictReader(io.StringIO(oracle)))
    assert len(cases) == 12288
    assert {v['result'] for v in cases} == {'-1', '0', '1'}
    assert {v['size'] for v in cases} == {'8', '16', '32', '64'}
    for phase in ('first', 'restored'):
        name = root + 'compiled/' + phase + '.csv.gz'
        assert read(name) == oracle
        add(phase, len(cases), 'exact_helper_result_comparisons', name)
    name = root + 'compiled/session-0/sample-attachments.csv.gz'
    assert all(v['rc'] == '0' for v in csv.DictReader(io.StringIO(read(name))))
    name = root + 'compiled/session-0/call-counts.csv.gz'
    counts = list(csv.DictReader(io.StringIO(read(name))))
    for function, expected in [('bpf_strncmp', 24576), ('__x64_sys_getuid', 771),
                               ('__x64_sys_geteuid', 771)]:
        calls = sum(int(v['calls']) for v in counts if v['function'] == function)
        assert calls == expected, (function, calls, expected)
        add(function, calls, 'observed_published_entry_calls', name)
    name = root + 'compiled/session-0/candidate5.load-attempts.csv.gz'
    loads = list(csv.DictReader(io.StringIO(read(name))))
    assert len(loads) == 1 and loads[0]['load_rc'] == '0'
    add('new_component_stock_loads', 1, 'successful_load_attempts', name)
    name = root + 'compiled/session-0/link-journal.csv.gz'
    journal = list(csv.DictReader(io.StringIO(read(name))))
    assert all(v['transport_rc'] == v['result'] == '0' for v in journal)
    assert len([v for v in journal if v['step'].startswith('close-')]) == 3
    add('closed_component_descriptors', 3, 'descriptors', name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('check', 'value', 'unit', 'evidence'))
        writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, default=Path('results/rt-string-batches-20261020-01'))
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('results.csv'))
    args = parser.parse_args()
    report(args.raw, args.out)
