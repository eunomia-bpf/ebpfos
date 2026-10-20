#!/usr/bin/env python3
"""Extract publication, execution and refusal evidence without combining them."""
import argparse
import csv
import gzip
import io
import json
import re
from pathlib import Path


def report(raw, output):
    rows = []

    def read(name):
        return gzip.decompress((raw / name).read_bytes()).decode()

    def add(phase, check, value, unit, evidence):
        rows.append((phase, check, value, unit, str(raw / evidence)))

    for phase in ('retained-fixed-entry', 'complete-entry', 'credential-regression'):
        name = phase + '/functions.json.gz'
        entries = json.loads(read(name))
        for entry in entries:
            add(phase, entry['function'], entry['status'], 'preparation_status', name)
    controls = json.loads(read('binding-controls-final.json.gz'))
    assert controls['rc'] == 0
    checks = int(re.search(r'checks=(\d+)', controls['stdout'])[1])
    add('host', 'binding_controls', checks, 'checks', 'binding-controls-final.json.gz')
    tests = read('runtime-tests.log.gz')
    assert tests.rstrip().endswith('OK')
    add('host', 'runtime_tests', int(re.search(r'Ran (\d+) tests', tests)[1]),
        'tests', 'runtime-tests.log.gz')

    # Keep the earlier successful run, including its different preparation,
    # separate from the completed binding pass's execution evidence.
    for phase in ('math-observed', 'math-final', 'replay/guest'):
        prefix = phase + '/'
        name = prefix + 'compiled/session-0/commands.jsonl.gz'
        replies = [json.loads(line) for line in read(name).splitlines()]
        assert len(replies) == 8 and all(reply['errno'] == 0 for reply in replies)
        for index, reply in enumerate(replies):
            if 'active' in reply:
                add(phase, f'command_{index}_{reply["op"]}', len(reply['active']),
                    'active_bindings', name)
        assert [len(replies[i]['active']) for i in (0, 2, 4, 5, 7)] == [2, 3, 0, 3, 0]
        fresh = replies[2]['functions']
        assert len(fresh) == 1 and fresh[0]['function'] == 'int_pow'
        assert fresh[0]['applied'] and fresh[0]['stage'] == 'current_image_verified'
        add(phase, 'new_names_published', 1, 'functions', name)
        name = prefix + 'differential.json.gz'
        comparisons = json.loads(read(name))
        assert len(comparisons) == 3 and all(v['equal'] for v in comparisons)
        add(phase, 'separate_native_boot_differentials', len(comparisons), 'files', name)
        oracle = read(prefix + 'native/math.csv.gz')
        cases = len(oracle.splitlines()) - 1
        assert cases == 1054
        for filename in ('math-first.csv', 'math-restored.csv'):
            name = prefix + 'compiled/' + filename + '.gz'
            assert read(name) == oracle
            add(phase, filename, cases, 'direct_compiled_body_comparisons', name)
        name = prefix + 'compiled/session-0/call-counts.csv.gz'
        counts = list(csv.DictReader(io.StringIO(read(name))))
        for function in ('__x64_sys_getuid', '__x64_sys_geteuid', 'int_pow'):
            calls = sum(int(v['calls']) for v in counts if v['function'] == function)
            assert calls > 0 if function != 'int_pow' else calls == 0
            add(phase, function, calls, 'published_entry_calls', name)

    prefix = 'batches/compiled/'
    name = prefix + 'command-replies.jsonl.gz'
    refused = [json.loads(line) for line in read(name).splitlines()]
    assert all(not v['active'] for v in refused)
    add('unicode-refusals', 'published_bindings', 0, 'functions', name)
    for reply in refused[:2]:
        for function in reply['functions']:
            add('unicode-refusals', function['function'], function['errno'],
                function['reason'], name)
    for candidate, function, diagnostic in (
            (3, 'ucs_is_double_width', 'access beyond struct'),
            (4, 'cp_in_range16', 'unbounded min value'),
            (5, 'cp_in_range32', 'unbounded min value')):
        name = prefix + f'candidate{candidate}.verifier.gz'
        log = read(name)
        assert diagnostic in log
        add('unicode-refusals', function, int(re.search(r'processed (\d+) insns', log)[1]),
            'processed_instructions_before_refusal', name)
    oracle = read('batches/native/workload-0.log.gz')
    for index in range(6):
        name = prefix + f'workload-{index}.log.gz'
        assert read(name) == oracle
        add('unicode-refusals', f'workload_{index}', len(oracle.splitlines()) - 1,
            'unchanged_native_tty_records_no_compiled_credit', name)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w') as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(('phase', 'check', 'value', 'unit', 'evidence'))
        writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, default=Path('results/rt-unicode-batches-20261020-01'))
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('results.csv'))
    args = parser.parse_args()
    report(args.raw, args.out)
