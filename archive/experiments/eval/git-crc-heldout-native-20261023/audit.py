#!/usr/bin/env python3
"""Independently check Git child counters, outputs, comparisons and retention."""
import argparse, collections, csv, gzip, json, math, sys, tarfile
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path):
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'rt')as stream:return list(csv.DictReader(stream))


def median(values):
    v = sorted(values)
    return (v[len(v)//2]+v[(len(v)-1)//2])/2


def busy_hash(iterations):
    mask = (1 << 64)-1
    a, c, value = 1664525, 1013904223, 7
    while iterations:
        if iterations & 1:
            value = (a*value+c) & mask
        a, c = a*a & mask, c*(a+1) & mask
        iterations >>= 1
    return value


def audit(raw, report=None):
    plan, state = record(raw/'plan.json.gz'), record(raw/'state.json.gz')
    assert state['complete'] and state['KVM_boots'] == 2
    output = table(report or raw/'report.csv.gz')
    facts = record(raw/'pack-fixtures.json.gz')
    numeric = jobs = boundaries = groups = requests = archives = zero = 0
    controls, inputs, prices = [], [], {}
    for copy in [1, 2]:
        guest = raw/f'heldout-{copy}'
        assert gzip.decompress((guest/'control.rc.gz').read_bytes()).strip() == b'0'
        assert table(guest/'clock.csv.gz') == [dict(start='hpet', end='hpet')]
        assert gzip.decompress((guest/'native-differential.rc.gz').read_bytes()).strip() == b'0'
        assert table(guest/'native-differential.csv.gz') == [dict(cases='2624', errors='0')]
        counter = table(guest/'cpu-counter.csv.gz')[0]
        assert counter['counter'] == 'PERF_COUNT_SW_TASK_CLOCK' and counter['inherit'] == '1' and counter['sampling'] == '0'
        probe = table(guest/'cpu-inheritance-probe.csv.gz')[0]
        assert probe['status'] == '0' and int(probe['grandchild_iterations']) == 20000000
        assert int(probe['grandchild_hash']) == busy_hash(20000000)
        controls.append(dict(copy=copy, direct_ns=int(probe['direct_ns']), inherited_ns=int(probe['inherited_ns'])))
        owners = table(guest/'owners.csv.gz')
        assert len(owners) == len({r['map_id'] for r in owners}) == 32
        assert {(int(r['worker']), r['arm'], int(r['cpu'])) for r in owners} == {(w, a, w % 8) for w in range(16) for a in ['original', 'selected']}
        for worker in range(16):
            checks = table(guest/f'checks-{worker}.csv.gz')
            assert len(checks) == 120 and all(r['expected'] == r['result'] for r in checks)
            boundaries += len(checks)
        by_batch = collections.defaultdict(list)
        for r in table(guest/'jobs.csv.gz'):
            key = tuple(r[k] for k in ['stage', 'workers', 'arm', 'block', 'replay', 'ordinal'])
            by_batch[key].append(r)
            expected = facts[r['pack']]
            assert r['hash'] == expected['expected_hash'] and int(r['index_bytes']) == expected['index_bytes'] and r['index_match'] == '1'
            assert r['pack'] == plan['mix_slots'][(int(r['block'])+int(r['worker'])) % 4]
            assert int(r['compiled']) == int(r['arm'] in ['original', 'selected'])
            assert int(r['version']) == (3 if r['arm'] == 'selected' else 1)
            assert int(r['calls'])>0 and int(r['bytes'])>0 and int(r['commands'])>0
            zero += int(r['task_clock_ns']) == 0
            requests += int(r['commands'])*int(r['compiled'])
            jobs += 1
        batches = table(guest/'batches.csv.gz')
        assert len(batches) == len(by_batch) == 1924
        for r in batches:
            key = tuple(r[k] for k in ['stage', 'workers', 'arm', 'block', 'replay', 'ordinal'])
            part = by_batch[key]
            start = 4*int(r['block'])+int(r['replay'])
            assert {int(j['worker']) for j in part} == {(start+i) % 16 for i in range(int(r['workers']))}
            assert len(part) == int(r['jobs']) == int(r['workers'])
            assert sum(int(j['task_clock_ns']) for j in part) == int(r['task_clock_ns'])
            groups += 1
        indexed = {(r['arm'], int(r['workers']), int(r['block']), int(r['replay'])): r for r in batches if r['stage'] == 'timed'}
        assert len(indexed) == 1920
        for workers in [1, 2, 4, 8, 16]:
            for arm in plan['arms']:
                cpu = [int(indexed[arm, workers, b, r]['task_clock_ns']) for b in range(24) for r in range(4)]
                wall = [int(indexed[arm, workers, b, r]['batch_ns']) for b in range(24) for r in range(4)]
                prices[copy, workers, arm] = cpu, wall
    for row in output:
        kind = row['kind']
        if kind not in ['cpu_price', 'pack_cpu_price', 'cpu_native_comparison', 'native_comparison', 'forced_cpu_gain','native_cpu_gain','native_wall_gain']:
            continue
        copy, workers = int(row['copy']), int(row['workers'])
        expected = {}
        if kind in ['cpu_price', 'cpu_native_comparison', 'native_comparison']:
            cpu, wall = prices[copy, workers, row['arm']]
        if kind == 'cpu_price':
            expected = dict(mean_batch_ns=F(sum(cpu), 96), mean_ns_per_job=F(sum(cpu), 96*workers),
                            median_block_ns=median(list(map(F, cpu))),
                            paired_batch_ratio_median=median([F(c, w) for c, w in zip(cpu, wall)]))
        elif kind == 'pack_cpu_price':
            values = [int(r['task_clock_ns']) for r in table(raw/f'heldout-{copy}'/'jobs.csv.gz') if r['stage'] == 'timed' and int(r['workers']) == workers and r['arm'] == row['arm'] and r['pack'] == row['pack']]
            expected = dict(mean_ns_per_job=F(sum(values), len(values)))
        elif kind in ['cpu_native_comparison', 'native_comparison']:
            left = cpu if kind == 'cpu_native_comparison' else wall
            right = prices[copy, workers, row['native']][0 if kind == 'cpu_native_comparison' else 1]
            if sum(right):
                expected['ratio'] = F(sum(left), sum(right))
            if min(right) > 0:
                values = sorted(F(a, b) for a, b in zip(left, right))
                expected['paired_batch_ratio_median'] = median(values)
                expected['paired_batch_ratio_p95'] = values[math.ceil(.95*len(values))-1]
        else:
            clock=1 if kind=='native_wall_gain' else 0
            a = sum(prices[copy, workers, 'native-original' if kind.startswith('native_') else 'original'][clock]); b = sum(prices[copy, workers, 'native-candidate' if kind.startswith('native_') else 'selected'][clock])
            if a:
                expected['percent'] = 100*(1-F(b, a))
        for key, value in expected.items():
            assert math.isclose(float(row[key]), float(value), rel_tol=1e-12, abs_tol=1e-9), (kind, key, row[key], value)
            numeric += 1
    assert requests>0 and zero==0
    expected_comparisons={(str(c),str(w),a,n,k)for c in[1,2]for w in[1,2,4,8,16]for a in['original','selected']for n in['native-original','native-candidate']for k in['native_comparison','cpu_native_comparison']}
    reported=[(row['copy'],row['workers'],row['arm'],row['native'],row['kind'])for row in output if row['kind']in['native_comparison','cpu_native_comparison']]
    assert len(reported)==len(set(reported))==80 and set(reported)==expected_comparisons
    for kind in ['native_cpu_gain','native_wall_gain']:
        assert {(row['copy'],row['workers'])for row in output if row['kind']==kind}=={(str(c),str(w))for c in[1,2]for w in[1,2,4,8,16]}
    # Every comparison carries its algorithm match, independently checked.
    for row in output:
        if row['kind'] in ['native_comparison','cpu_native_comparison']:
            assert int(row['matched'])==int((row['arm'],row['native'])in [('original','native-original'),('selected','native-candidate')])
    heldout=Path(plan['heldout_run']);fixture=retained_work_members(heldout,{'heldout.pack','heldout.expected.idx','heldout.expected.hash'})
    for name,data in fixture.items():assert (raw/'work'/name).read_bytes()==data
    ids=record(raw/'fixture-disjointness.json.gz');assert len(set(ids['calibration_object_ids']))==len(set(ids['heldout_object_ids']))==32 and not set(ids['calibration_object_ids'])&set(ids['heldout_object_ids'])
    for copy in [1,2]:
        for name in ['git','ld.so','libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:
            assert (raw/f'work/heldout-{copy}-guest/fs'/name).read_bytes()==(heldout/'work/copy-1-control-guest/fs'/name).read_bytes()
    source = Path(plan['source_run'])
    restored = retained_work_members(source, {'base.o', 'unchanged.o', 'proposal.o', 'manager.o', 'required.bin', 'candidate.bin', 'native-source.o'})
    for name, data in restored.items():
        assert (raw/'work'/name).read_bytes() == data
        inputs.append(name)
    for name in ['candidate.cpp', 'provider.cpp', 'test_native.cpp']:
        assert (raw/'work'/name).read_bytes() == gzip.decompress((source/(name+'.gz')).read_bytes())
    with tarfile.open(raw/'work.tar.gz', 'r:gz') as archive:
        for member in archive:
            if member.isfile():
                assert archive.extractfile(member).read() == (raw/member.name).read_bytes()
                archives += 1
    assert (jobs, boundaries, groups, requests) == (23936, 3840, 3848, int(next(r['value'] for r in output if r['kind']=='count' and r['metric']=='compiled_provider_requests')))
    proof = dict(independent_numeric_fields=numeric, exact_Git_jobs=jobs, CRC_boundaries=boundaries,
                 child_counter_sum_groups=groups, zero_child_counters=zero, compiled_provider_requests=requests,
                 frozen_input_artifacts_equal=len(inputs), retained_heldout_fixture_files_equal=3, disjoint_objects=32, matched_comparison_rows=sum(r['kind']in ['native_comparison','cpu_native_comparison']and r['matched']=='1'for r in output), application_files_equal=11, native_differential_cases=5248, candidate_source_byte_equal=True, provider_source_byte_equal=True, archive_files_byte_equal=archives,
                 inheritance_probes=controls, KVM_guests=2, new_agent_credit_ns=0)
    (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()))
    (raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps(proof), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('raw', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    audit(args.raw.absolute(), args.report)
