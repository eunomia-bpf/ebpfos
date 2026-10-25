"""Read ordinary getgroups intervals separately from complete BusyBox jobs."""
from pathlib import Path
import argparse, gzip, json, statistics, sys, zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.measure.measurement import report, rows, table, table_rows


def extract(raw, out):
    out.mkdir(parents=True, exist_ok=True)
    report(raw / 'matched-v2', out / 'matched-v2')
    samples, costs, contrasts, functional, engagement, rounds, brackets = [], [], [], [], [], [], []
    for boot in sorted((raw / 'matched-v2/kvm').iterdir()):
        if not boot.is_dir():
            continue
        jobs = rows(boot / 'measurement-jobs.csv.gz')
        selection_path = boot / 'server/selection-kernel-times.csv.gz'
        if selection_path.exists():
            commands = rows(boot / 'command-times.csv.gz')
            for selection in rows(selection_path):
                if selection['observed'] != '1':
                    continue
                begin, end = int(selection['begin_ns']), int(selection['end_ns'])
                matches = [c for c in commands if int(c['begin_ns']) <= int(selection['clock_begin_ns'])
                           <= begin <= end <= int(c['end_ns'])]
                assert len(matches) == 1
                command = matches[0]
                assert command['clock'] == selection['clock'] == 'CLOCK_MONOTONIC'
                assert command['operation'] == ('link' if selection['operation'] == 'select' else 'unlink')
                brackets.append(dict(arm=boot.name, command=command['command'], operation=selection['operation'],
                    command_begin_ns=command['begin_ns'], clock_control_begin_ns=selection['clock_begin_ns'],
                    kernel_begin_ns=begin, kernel_end_ns=end, command_end_ns=command['end_ns'],
                    kernel_span_ns=end-begin, API_ns=command['elapsed_ns'], clock=command['clock'],
                    contained=1, scope='same-clock interval containment; not an isolated global pause'))
        counts = {}
        if boot.name == 'counted':
            for r in rows(boot / 'server/call-counts-pid.csv.gz'):
                pid = int(r['tgid'])
                counts[pid] = counts.get(pid, 0) + int(r['calls'])
        busybox_checks = syscall_checks = 0
        local = []
        for job in jobs:
            peer = rows(boot / ('job-' + job['job'] + '-peer-receipt.csv.gz'))[0]
            for suffix, who, receipt in [('', 'selected', job), ('-peer', 'native-peer', peer)]:
                pid = int(receipt['pid'])
                hits = counts.get(pid, 0)
                if job['workload'] == 'busybox-id':
                    values = list(map(int, gzip.decompress((boot / ('job-' + job['job'] + suffix + '.log.gz')).read_bytes()).decode().split()))
                    assert len(values) == 257 and sorted(values) == list(range(257))
                    busybox_checks += 1
                    if boot.name == 'counted':
                        assert hits == (3 if who == 'selected' and job['linked'] == '1' else 0)
                else:
                    assert job['workload'] == 'ordinary-getgroups'
                    c = rows(boot / ('job-' + job['job'] + suffix + '-getgroups-calls.csv.gz'))[0]
                    assert c['clock'] == receipt['clock'] == 'CLOCK_MONOTONIC'
                    assert (c['calls'], c['groups'], c['buffer_alignment'], c['errors']) == ('8192', '257', '64', '0')
                    begin, end = int(c['begin_ns']), int(c['end_ns'])
                    assert int(receipt['begin_ns']) <= begin < end <= int(receipt['end_ns'])
                    assert end - begin == int(c['elapsed_ns'])
                    if boot.name == 'counted':
                        assert hits == (8192 if who == 'selected' and job['linked'] == '1' else 0)
                    sample = dict(arm=boot.name, job=job['job'], round=job['round'], phase=job['phase'],
                                  variant=job['variant'], warmup=job['warmup'], who=who, pid=pid,
                                  compiled_entries=hits if boot.name == 'counted' else '', **c,
                                  ns_per_call=int(c['elapsed_ns']) / 8192,
                                  scope='ordinary syscall loop; includes libc/syscall/user loop; not binding-only')
                    samples.append(sample)
                    if who == 'selected':
                        local.append(sample)
                    syscall_checks += 1
                if boot.name == 'counted':
                    engagement.append(dict(arm=boot.name, job=job['job'], workload=job['workload'],
                                           variant=job['variant'], who=who, pid=pid, compiled_entries=hits))
        functional.append(dict(arm=boot.name, busybox_jobs_and_peers_checked=busybox_checks,
                               ordinary_loop_jobs_and_peers_checked=syscall_checks,
                               group_count=257, group_values='0..256', errors=0))
        for who in ['selected', 'native-peer']:
            for variant in ['native', 'original', 'proposal']:
                pop = [r['ns_per_call'] for r in samples if r['arm'] == boot.name and
                       r['who'] == who and r['variant'] == variant and r['warmup'] == '0']
                costs.append(dict(arm=boot.name, who=who, variant=variant, jobs=len(pop),
                                  calls_per_job=8192, median_ns_per_call=statistics.median(pop),
                                  min_ns_per_call=min(pop), max_ns_per_call=max(pop),
                                  clock='CLOCK_MONOTONIC', scope='ordinary syscall loop; not binding-only'))
        for rnd in range(4):
            pop = [r for r in local if int(r['round']) == rnd and r['warmup'] == '0']
            by_variant = {v: [r['ns_per_call'] for r in pop if r['variant'] == v]
                          for v in ['native', 'original', 'proposal']}
            for i, proposal in enumerate(by_variant['proposal']):
                native = min(by_variant['native'][i::12])
                original = by_variant['original'][i]
                contrasts.append(dict(arm=boot.name, round=rnd, sample=i, native_ns_per_call=native,
                                      original_ns_per_call=original, proposal_ns_per_call=proposal,
                                      proposal_over_native=proposal / native,
                                      proposal_over_original=proposal / original,
                                      scope='matched ordinary syscall-loop intervals; faster native phase'))
        d = rows(boot / 'measurement-decision.csv.gz')[0]
        future = [r for r in jobs if int(r['round']) == 4]
        assert len(future) == 5000 and all(r['variant'] == 'native' and r['linked'] == '0' for r in future)
        assert d['keep'] == '0'
        rounds.append(dict(arm=boot.name, actual_primary_jobs=len(jobs), actual_native_peer_jobs=len(jobs),
                           completed_future_jobs=len(future), selected_future_version='native',
                           proposal_rejected=1, **{k: d[k] for k in ['median_gain', 'wins', 'samples',
                               'known_cost_ns', 'predecision_guest_ns', 'charged_cost_ns', 'clock']}))
    summary = []
    for arm in ['counted', 'native-before', 'priced', 'native-after']:
        pop = [r for r in contrasts if r['arm'] == arm]
        summary.append(dict(arm=arm, pairs=len(pop),
                            proposal_over_native=statistics.median(r['proposal_over_native'] for r in pop),
                            proposal_over_original=statistics.median(r['proposal_over_original'] for r in pop),
                            scope='same inputs and MONOTONIC clock; native-only arms retain sham variation'))
    for name, data in [('ordinary-call-samples', samples), ('ordinary-call-costs', costs),
                       ('ordinary-call-contrasts', contrasts), ('ordinary-call-summary', summary),
                       ('functional-outputs', functional), ('counted-process-membership', engagement),
                       ('loop-rounds', rounds), ('selection-command-brackets', brackets)]:
        table(out, name, data)
    # Retain the earlier failed protocols as diagnostics, never pooled timings.
    attempts = []
    for folder, meaning in [('measurement', 'mixed RAW application/MONOTONIC kernel; matched reader refused'),
                            ('matched', 'one counted boot; duplicate plan.json archive name; next arm refused'),
                            ('matched-v2', 'four complete matched MONOTONIC arms')]:
        for boot in sorted((raw / folder / 'kvm').iterdir()):
            if not boot.is_dir():
                continue
            rc = boot / 'controller.rc.gz'
            if rc.exists():
                attempts.append(dict(cohort=folder, arm=boot.name,
                                     controller_rc=int(gzip.decompress(rc.read_bytes())), meaning=meaning))
    table(out, 'measurement-attempts', attempts)
    facts = json.loads(gzip.decompress((raw / 'configured-proposal-facts.json.gz').read_bytes()))
    table(out, 'configured-proposal-facts', [facts])
    wall = json.loads(gzip.decompress((raw / 'launch-wall-proxy.json.gz').read_bytes()))
    table(out, 'launch-wall-proxy', [wall])
    return dict(matched_KVM_guests=4, diagnostic_KVM_guests=len(attempts) - 4,
                matched_primary_jobs=sum(r['actual_primary_jobs'] for r in rounds),
                matched_peer_jobs=sum(r['actual_native_peer_jobs'] for r in rounds), new_linked_names=0)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('raw', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(extract(a.raw, a.out)))
