#!/usr/bin/env python3
"""Extract the real entry-group differential, including observed refusals."""
import argparse
import csv
import gzip
import json
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent

def raw(root, name):
    return gzip.decompress((root / (name + '.gz')).read_bytes()).decode()

def rows(root, name):
    return list(csv.DictReader(raw(root, name + '.csv').splitlines()))

def target_id(run, name, historical):
    """BTF IDs belong to an image; old runs retain their measured IDs."""
    path = run / 'native-entry-types.csv.gz'
    if not path.exists():
        return historical
    matches = [r for r in rows(run, 'native-entry-types') if r['function'] == name]
    assert len(matches) == 1 and int(matches[0]['btf_id']) > 0, name
    return matches[0]['btf_id']


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--regression', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--lifecycle', action='store_true')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    checks, tables = [], {}
    def check(name, passed):
        assert passed, name
        checks.append(dict(check=name, passed=1))
    for mode in ['native', 'compiled']:
        root = a.run / mode
        check(mode + ' controller completed', raw(root, 'control.rc').strip() == '0')
        verdict = rows(root, 'verdict')[0]
        check(mode + ' full differential completed', verdict['failures'] == '0' and verdict['explicit_cases'] == '256' and verdict['workloads'] == '8')
        cases = rows(root, 'cases')
        check(mode + ' 256 successful live file cases', len(cases) == 256 and all(x['open_error'] == '0' and x['content_equal'] == '1' and x['write_count'] == x['read_count'] for x in cases))
        for name in ['verdict', 'cases', 'trials', 'counts', 'programs', 'operations', 'call-times', 'controls']:
            tables.setdefault(name, []).extend(dict(x, implementation=mode) for x in rows(root, name))
    check('explicit file differential', raw(a.run/'native', 'cases.csv') == raw(a.run/'compiled', 'cases.csv'))
    for i in range(8):
        check(f'BusyBox output {i}', raw(a.run/'native', f'busybox-{i}.stdout') == raw(a.run/'compiled', f'busybox-{i}.stdout'))
    compiled = a.run / 'compiled'
    trials = rows(compiled, 'trials')
    check('eight switches and reversals', len(trials) == 8 and rows(compiled, 'verdict')[0]['switches'] == rows(compiled, 'verdict')[0]['rollbacks'] == '8')
    for i, x in enumerate(trials):
        check(f'publication {i} waits for old whole call', x['held_in_flight'] == '1' and x['update_result'] == '0' and x['held_first'] == x['held_last'] == x['old_version'])
        check(f'publication {i} and rollback journal', x['epoch'] == str(i+2) and x['state'] == '0' and x['rollback_result'] == '-22' and x['rollback_epoch'] == str(i+1) and x['rollback_applied'] == '0')
    counts = rows(compiled, 'counts')
    check('all observation exits conserved', len(counts) == 48 and all(x['bad'] == '0' and x['entered'] == x['completed'] and int(x['entered']) == int(x['zero']) + int(x['nonzero']) for x in counts))
    final = [x for x in counts if x['trial'] == '7']
    check('three actual entries execute in both versions', len(final) == 6 and all(int(x['entered']) > 0 for x in final))
    check('eight held callbacks finish in their original version', sum(int(x['held_entered']) for x in final) == sum(int(x['held_completed']) for x in final) == 8)
    controls = rows(compiled, 'controls')
    check('nineteen refusal/return controls', len(controls) == 19 and all(x['passed'] == '1' and x['result'] == x['expected'] for x in controls))
    ops = rows(compiled, 'operations')
    if a.lifecycle:
        check('twenty-seven group registration inverses', len([x for x in ops if x['operation'] == '11' and x['result'] == '0']) == 27)
    else:
        check('three final registration inverses', len([x for x in ops if x['trial'] == '8' and x['operation'] == '4' and x['result'] == '0']) == 3)
    tables['verifier'] = []
    for f in sorted(compiled.glob('*verifier.log.gz')):
        text = gzip.decompress(f.read_bytes()).decode()
        m = re.search(r'processed (\d+) insns \(limit (\d+)\)', text)
        check(f.name + ' completed at unchanged budget', m is not None and m[2] == '1000000')
        tables['verifier'].append(dict(program=f.name, processed=m[1], limit=m[2]))
    tables['timings'] = []
    def timing(name, values, unit):
        tables['timings'].append(dict(metric=name, samples=len(values), minimum=min(values), median=statistics.median(values), maximum=max(values), unit=unit))
    timing('whole_three_entry_update', [int(x['update_ns']) for x in trials], 'ns')
    timing('refused_partial_update_and_reverse', [int(x['elapsed_ns']) for x in ops if x['operation'] == '6' and x['result'] == '-22'], 'ns')
    for mode in ['native', 'compiled']:
        data = rows(a.run/mode, 'call-times')
        check(mode + ' eight ordinary open-close batches', len(data) == 8 and all(x['calls'] == '256' for x in data))
        timing(mode + '_ordinary_open_close', [int(x['elapsed_ns']) / int(x['calls']) for x in data], 'ns/call')
    with tempfile.TemporaryDirectory(prefix='rt-native-inverse-extract-') as temp:
        subprocess.run([sys.executable, str(HERE.parent/'rseq-entry/extract_remove.py'), '--run', str(a.regression), '--out', temp], check=True)
        all_checks = []
        for name in ['remove-prior-checks.csv', 'inverse-checks.csv']:
            with (Path(temp)/name).open() as f:
                all_checks.extend(list(csv.DictReader(f)))
        check('earlier inverse/switch 130 checks', len(all_checks) == 130 and all(x['passed'] == '1' for x in all_checks))
        tables['regression-checks'] = all_checks
        with (Path(temp)/'inverse-regression.csv').open() as f:
            tables['source-regression'] = list(csv.DictReader(f))
    tables['checks'] = checks
    for name, data in tables.items():
        if not data:
            continue
        target = a.out/(name + '.csv')
        with target.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert target.stat().st_size <= 1_000_000, target
    print(json.dumps(dict(checks=len(checks), regression_checks=130, failures=0)))
if __name__ == '__main__':
    main()
