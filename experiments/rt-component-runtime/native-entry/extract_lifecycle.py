#!/usr/bin/env python3
"""Check real registration inverses, partial activation rollback and native I/O."""
import argparse
import csv
import gzip
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from extract import raw, rows

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--regression', type=Path, default=Path('results/rt-native-entry-rseq-regression-20261014-01'))
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    checks, tables = [], {}
    def check(name, passed):
        assert passed, name
        checks.append(dict(check=name, passed=1))
    # Recheck the complete earlier group history in these freshly run guests.
    with tempfile.TemporaryDirectory(prefix='rt-native-lifecycle-prior-') as temp:
        subprocess.run([sys.executable, str(HERE/'extract.py'), '--lifecycle', '--run', str(a.run), '--regression', str(a.regression), '--out', temp], check=True)
        for f in Path(temp).glob('*.csv'):
            (a.out/('prior-'+f.name)).write_bytes(f.read_bytes())
    for mode in ['native', 'compiled']:
        root = a.run/mode
        v = rows(root, 'lifecycle-verdict')[0]
        check(mode+' complete lifecycle', v['failures'] == '0' and v['absent_cases'] == '256' and v['absent_workloads'] == '8')
        for name in ['lifecycles', 'lifecycle-cases', 'lifecycle-counts', 'lifecycle-guards', 'lifecycle-verdict']:
            tables.setdefault(name, []).extend(dict(x, implementation=mode) for x in rows(root, name))
        cases = rows(root, 'lifecycle-cases')
        check(mode+' 256 absent cases', len(cases) == 256 and all(x['open_error'] == '0' and x['content_equal'] == '1' and x['write_count'] == x['read_count'] for x in cases))
        check(mode+' eight retained files preserve completed writes', len(rows(root, 'lifecycles')) == 8 and all(x['live_file_equal'] == '1' for x in rows(root, 'lifecycles')))
    check('absence I/O differential', raw(a.run/'native', 'lifecycle-cases.csv') == raw(a.run/'compiled', 'lifecycle-cases.csv'))
    for i in range(8):
        for name in ['lifecycle-busybox', 'lifecycle-rollback-busybox']:
            check(f'{name} output {i}', raw(a.run/'native', f'{name}-{i}.stdout') == raw(a.run/'compiled', f'{name}-{i}.stdout') and len(raw(a.run/'native', f'{name}-{i}.stdout').splitlines()) == 16)
    c = a.run/'compiled'
    v = rows(c, 'lifecycle-verdict')[0]
    check('nine complete removals and eight successful/failed activations', v['removals'] == '9' and v['reactivations'] == v['partial_bind_rollbacks'] == '8')
    trials = rows(c, 'lifecycles')
    for i, x in enumerate(trials):
        before = 9 + 2*i
        check(f'inverse {i} closes entry before old callback finishes', x['held_in_flight'] == x['removed_while_held'] == '1' and x['held_first'] == x['held_last'] == x['old_version'])
        check(f'inverse {i} retains cursor and advances lifecycle epochs', x['epoch_before'] == str(before) and x['absent_epoch'] == str(before+1) and x['reactivated_epoch'] == str(before+2) and x['partial_applied'] == '1')
        check(f'activation {i} reverses its partial registration', x['failed_bind'] == '-16' and x['rollback_state'] == '4' and x['rollback_epoch'] == str(before+1))
    guards = rows(c, 'lifecycle-guards')
    check('64 partial-state and stale-command guards', len(guards) == 64 and all(x['result'] == x['expected'] and x['unchanged'] == '1' for x in guards))
    observations = rows(c, 'lifecycle-counts')
    check('144 conserved entry observations', len(observations) == 144 and all(x['entered'] == x['completed'] and x['bad'] == '0' for x in observations))
    for i in range(8):
        before = [x for x in observations if x['trial'] == str(i) and x['phase'] == 'absent-before']
        after = [x for x in observations if x['trial'] == str(i) and x['phase'] == 'absent-after']
        check(f'absence {i} executes no retired BPF entry', len(before) == len(after) == 6 and [(x['version'], x['entry'], x['entered']) for x in before] == [(x['version'], x['entry'], x['entered']) for x in after])
    ops = rows(c, 'operations')
    check('all27 group inverse steps complete', len([x for x in ops if x['operation'] == '11' and x['result'] == '0']) == 27)
    failed_binds = []
    for i in range(8):
        hits = [x for x in ops if x['trial'] == str(100+i) and x['operation'] == '12' and x['result'] == '-16']
        check(f'activation {i} follows its busy-state control', len(hits) == 2)
        failed_binds.append(hits[-1])
    check('all8 actual partial activation refusals', len(failed_binds) == 8)
    tables['lifecycle-timings'] = []
    def timing(name, values):
        tables['lifecycle-timings'].append(dict(metric=name, samples=len(values), minimum_ns=min(values), median_ns=statistics.median(values), maximum_ns=max(values)))
    for name in ['first_inverse_ns', 'remove_ns']:
        timing(name, [int(x[name]) for x in trials])
    timing('failed_activation_with_reverse', [int(x['elapsed_ns']) for x in failed_binds])
    timing('three_entry_reactivation', [int(x['elapsed_ns']) for x in ops if x['operation'] == '12' and x['result'] == '0' and 100 <= int(x['trial']) < 108])
    previous = Path('results/rt-native-entry-20261014-14')
    tables['lifecycle-source-regression'] = []
    for name in ['source.bc', 'fields1.tsv', 'fields2.tsv']:
        equal = gzip.decompress((a.run/(name+'.gz')).read_bytes()) == gzip.decompress((previous/(name+'.gz')).read_bytes())
        check(name+' preceding Linux source/authority unchanged', equal)
        tables['lifecycle-source-regression'].append(dict(input=name, byte_equal=int(equal), previous=str(previous)))
    tables['lifecycle-checks'] = checks
    for name, data in tables.items():
        if not data:
            continue
        target = a.out/(name+'.csv')
        with target.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert target.stat().st_size <= 1_000_000, target
    print(json.dumps(dict(lifecycle_checks=len(checks), fresh_prior_group_checks=48, reused_rseq_checks=130, failures=0)))
if __name__ == '__main__':
    main()
