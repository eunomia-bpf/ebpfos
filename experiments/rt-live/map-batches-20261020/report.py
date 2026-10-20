#!/usr/bin/env python3
"""Extract real callback calls, map compatibility failures and shared state."""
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
    def table(name):
        return list(csv.DictReader(io.StringIO(read(name))))
    def add(check, value, unit, evidence):
        rows.append((check, value, unit, str(raw / evidence)))
    name = 'prepare/functions.json.gz'
    prepared = json.loads(read(name))
    targets = {'array_map_check_btf', 'fd_array_map_alloc_check', 'bpf_map_meta_equal'}
    assert {v['function'] for v in prepared} == targets
    assert all(v['status'] == 'emitted' for v in prepared)
    add('new_prepared_functions', 3, 'functions', name)
    root = 'guest/'
    name = root + 'compiled/session-0/commands.jsonl.gz'
    replies = [json.loads(line) for line in read(name).splitlines()]
    assert len(replies) == 10 and all(v['errno'] == 0 for v in replies)
    assert [len(replies[i]['active']) for i in (0, 2, 5, 6, 9)] == [2, 5, 0, 5, 0]
    for i in (0, 2, 5, 6, 9):
        add('command_' + str(i) + '_' + replies[i]['op'], len(replies[i]['active']),
            'active_bindings', name)
    assert {v['function'] for v in replies[2]['functions']} == targets
    assert all(v['applied'] and v['stage'] == 'current_image_verified'
               for v in replies[2]['functions'])
    add('new_names_published', 3, 'functions', name)
    for i in (1, 3, 4, 7, 8):
        assert replies[i]['children_drained'] and replies[i]['differential']['equal']
    name = root + 'differential.json.gz'
    differentials = json.loads(read(name))
    assert len(differentials) == 5 and all(v['equal'] for v in differentials)
    add('separate_native_boot_differentials', len(differentials), 'files', name)
    oracle = read(root + 'native/maps.csv.gz')
    cases = table(root + 'native/maps.csv.gz')
    assert len(cases) == 80
    assert len([v for v in cases if v['section'] == 'create']) == 16
    for phase in ('first', 'restored'):
        name = root + 'compiled/' + phase + '.csv.gz'
        assert read(name) == oracle
        add(phase, sum(int(v['accepted']) for v in cases), 'accepted_map_operations', name)
        add(phase, sum(int(v['rejected']) for v in cases), 'expected_EINVAL_refusals', name)
        add(phase, sum(int(v['state_checks']) for v in cases), 'retained_map_and_value_checks', name)
    name = root + 'compiled/session-0/sample-attachments.csv.gz'
    assert len(table(name)) == 5 and all(v['rc'] == '0' for v in table(name))
    name = root + 'compiled/session-0/call-counts.csv.gz'
    counts = table(name)
    for function, expected in [('fd_array_map_alloc_check', 194), ('array_map_check_btf', 64),
                               ('bpf_map_meta_equal', 516), ('__x64_sys_getuid', 771),
                               ('__x64_sys_geteuid', 771)]:
        calls = sum(int(v['calls']) for v in counts if v['function'] == function)
        assert calls == expected, (function, calls, expected)
        add(function, calls, 'observed_published_entry_calls', name)
    pid_counts = table(root + 'compiled/session-0/call-counts-pid.csv.gz')
    for phase in ('first', 'restored'):
        name = root + 'compiled/map-processes-' + phase + '.csv.gz'
        processes = table(name)
        assert len(processes) == 2 and len({v['pgrp'] for v in processes}) == 2
        for process in processes:
            assert process['pid'] == process['pgrp']
            calls = sum(int(v['calls']) for v in pid_counts if v['pid'] == process['pid']
                        and v['function'] == 'bpf_map_meta_equal')
            assert calls == 128
            add(phase + '-group-' + process['slot'], calls, 'compatibility_component_calls', name)
    name = root + 'compiled/session-0/link-journal.csv.gz'
    journal = table(name)
    assert all(v['transport_rc'] == v['result'] == '0' for v in journal)
    assert len([v for v in journal if v['step'].startswith('close-')]) == 5
    add('closed_component_descriptors', 5, 'descriptors', name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('check', 'value', 'unit', 'evidence'))
        writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, default=Path('results/rt-map-batches-20261020-01'))
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('results.csv'))
    args = parser.parse_args()
    report(args.raw, args.out)
