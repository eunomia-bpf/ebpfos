#!/usr/bin/env python3
"""Extract KVM object-binding checks and bounded native text accounting."""
import argparse
import csv
import gzip
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--raw', type=Path, default=Path('results/rt-object-bindings-20261024-01'))
    p.add_argument('--out', type=Path, default=Path(__file__).parent)
    a = p.parse_args();summary = [];samples = []
    for label in ['diagnostic', 'positive']:
        root = a.raw/label/label
        assert gzip.open(root/'client.rc.gz', 'rt').read().strip() == '0'
        assert all(gzip.open(root/(name+'.gz'), 'rt').read().strip() == 'tsc' for name in ['clock-before', 'clock-after'])
        rows = list(csv.DictReader(gzip.open(root/'object-views.csv.gz', 'rt')))
        assert not any(int(r['errors']) for r in rows)
        assert not any(word in gzip.open(root/'kernel.log.gz', 'rt').read() for word in ['BUG:', 'WARNING:', 'Oops:'])
        groups = [r for r in rows if r['phase'] == 'co-running']
        assert len(groups) == 32 and len({r['pgrp'] for r in groups}) == 2
        spans = []
        for version in [0, 1]:
            own = [r for r in groups if int(r['version']) == version]
            assert len(own) == 16
            assert all(int(r['bytes']) == int(r['iterations'])*(512 if version == 0 else 1024) for r in own)
            spans.append((min(int(r['begin_ns']) for r in own), max(int(r['end_ns']) for r in own)))
        overlap = min(end for begin, end in spans)-max(begin for begin, end in spans)
        assert overlap > 0
        assert {int(r['bytes']) for r in rows if r['phase'] == 'worker'} == {512, 1024}
        assert all(r['native_id'] == '0' for r in rows if r['phase'] == 'worker')  # worker mm indicator
        assert [r['native_id'] for r in rows if r['phase'] in ['unbound-after-fix', 'after-fix']] == ['90']*3
        final = next(r for r in rows if r['phase'] == 'final-counts')
        assert final['iterations'] == '32130' and final['bytes'] == '0'
        summary += [(label, 'client_exit', 0, 'KVM; native changed-source bodies; no BPF version admission'),
                    (label, 'co_running_groups', 2, 'Different process groups and read_iter results'),
                    (label, 'co_running_overlap_ns', overlap, 'Observed execution spans overlap'),
                    (label, 'private_operation_calls', 32130, '32000 streaming;128 lifecycle;2 worker'),
                    (label, 'worker_results_bytes', '512;1024', 'Selection cleared; existing object retains version; worker mm is null'),
                    (label, 'global_change_observers', 3, 'Two bound groups plus unbound coordinator read 0x5a; private read_iter unchanged'),
                    (label, 'mismatches', 0, 'Includes inherited descriptor and selection-change controls')]
        for r in rows:samples.append(dict(run=label, **r))
    symbols = {}
    for line in gzip.open(a.raw/'final-build/symbols.gz', 'rt'):
        fields = line.split()
        if len(fields) == 4:symbols[fields[3]] = int(fields[1], 16)
    changed = sum(symbols[n] for n in ['rt_zero_read_iter_a', 'rt_zero_read_iter_b'])
    callee = symbols['iov_iter_zero']
    alloc = [r for r in samples if r['run'] == 'positive' and r['phase'] == 'allocation']
    assert {r['view_bytes'] for r in alloc} == {'40'} and {r['operations_bytes'] for r in alloc} == {'288'}
    summary += [('memory', 'changed_native_text_bytes', changed, 'Two image-resident bodies; no cloned original callee'),
                ('memory', 'shared_direct_callee_text_bytes', callee, 'Measured ELF size of iov_iter_zero; shared global entry'),
                ('memory', 'avoided_extra_callee_copy_bytes', 2*callee, 'Derived lower bound versus one private copy of this direct callee per version; not an executed clone or RSS comparison'),
                ('memory', 'per_view_requested_bytes', 40, 'One changed-function binding; allocator rounding excluded'),
                ('memory', 'per_bound_file_requested_bytes', 288, 'Copied operations and two references; code shared'),
                ('memory', 'two_view_two_file_requested_bytes', 656, 'Excludes task pointer; native text already resident; not net physical memory saving'),
                ('acceptance', 'source_compatibility_enforced', 0, 'Native ABI checked; shared effects not yet checked against co-running versions'),
                ('acceptance', 'upstream_fix_or_per_call_cost_claim', 0, 'Artificial read behavior change; serial diagnostic and buffer checks are not a dispatch-cost benchmark')]
    with (a.out/'results.csv').open('w') as f:
        w = csv.writer(f, lineterminator='\n');w.writerow(['run', 'metric', 'value', 'scope']);w.writerows(summary)
    with (a.out/'samples.csv').open('w') as f:
        w = csv.DictWriter(f, fieldnames=samples[0].keys(), lineterminator='\n');w.writeheader();w.writerows(samples)
    print('Two KVM boots pass; 64260 private calls; compatibility and net RAM saving remain unaccepted')


if __name__ == '__main__':main()
