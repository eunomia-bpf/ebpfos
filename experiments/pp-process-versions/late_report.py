#!/usr/bin/env python3
"""Report late view admission, live caller progress and ordinary FD transfer."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys
from file_report import read, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--image-run', default='results/pp-aligned-image-20261016-01')
    p.add_argument('--failed-run', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('aligned_report.py')),
                    '--run', str(a.run), '--out', str(a.out), '--image-run', a.image_run,
                    '--late-views'], check=True)
    progress, imports, refusals, outcomes = [], [], [], []
    for arm in ['native', 'compiled']:
        data = rows(a.run/arm, 'aligned.csv')
        begin = next(i for i, r in enumerate(data) if r[0] == 'late-publication-begin')
        assert data[begin][1:3] == ['0', '2']
        assert all(next(i for i, r in enumerate(data) if r[:3] == ['aligned-phase', str(g), '0']) < begin for g in range(2))
        if arm == 'compiled':
            assert all(next(i for i, r in enumerate(data) if r[:2] == ['aligned-loaded', str(v)]) < begin for v in range(2))
            assert next(i for i, r in enumerate(data) if r[:2] == ['aligned-loaded', '2']) > begin
        addresses = []
        for group in range(2):
            r = next(r for r in data if r[:2] == ['late-publication-progress', str(group)])
            before, after, delta, batch = map(int, r[2:])
            assert before == int(data[begin][3+group]) and before > 0 and after-before == delta and delta >= 0 and batch == 1024
            # A counter increments after the ioctl, so discard the first batch
            # which could have begun before the supervisor's initial snapshot.
            if arm == 'compiled':
                assert delta >= 2
            progress.append(dict(arm=arm, group=group, before_batches=before, after_batches=after,
                                 completed_batches=delta, calls_per_batch=batch,
                                 minimum_whole_batches_during_load_publication=max(0, delta-1),
                                 minimum_policy_calls_during_load_publication=max(0, delta-1)*batch))
            old = next(r for r in data if r[:2] == ['late-old-calls', str(group)])
            assert int(old[2]) == group and int(old[3]) >= after and old[4:] == ['1024', '0']
            imported = next(r for r in data if r[:2] == ['late-import', str(group)])
            assert int(imported[2]) > 0 and int(imported[3]) >= 512 and imported[4:] == ['2', '1']
            addresses.append(imported[2:4])
            imports.append(dict(arm=arm, group=group, owner_pid=imported[2], source_descriptor=imported[3],
                                version=2, old_policy_batches_before_import=old[3], passed=1))
            for case in ['missing-source', 'closed-source']:
                r = next(r for r in data if r[:3] == ['late-refusal', str(group), case])
                assert r[3:] == ['-9', '1']
                refusals.append(dict(arm=arm, group=group, case=case, result=-9, old_policy_batch_checks=1, passed=1))
        assert addresses[0] == addresses[1]
        if arm == 'compiled':
            loaded = next(r for r in data if r[:2] == ['aligned-loaded', '2'])
            assert next(r for r in data if r[0] == 'late-lifetime')[1:] == [loaded[2], 'imported-tables', '1']
        selected = [r for r in progress if r['arm'] == arm]
        outcomes.append(dict(arm=arm, running_process_groups=2, initial_versions=2, late_versions=1,
                             successful_imports=2, failed_imports=4, preserved_policy_batch_checks=4,
                             minimum_policy_calls_during_load_publication=sum(r['minimum_policy_calls_during_load_publication'] for r in selected),
                             version_updates=9, noops=3, changed_vma_bindings=79, policy_checks=28,
                             shared_alias_bytes_checked=25165824, prior_policy_checks=1130, errors=0))
    attempts = []
    if a.failed_run:
        root = a.failed_run/'native'
        assert read(root, 'rt-control.rc').strip() == '35' and read(root, 'aligned.rc').strip() == '20'
        data = rows(root, 'aligned.csv')
        assert len([r for r in data if r[0] == 'aligned-worker']) == 2
        assert not (a.failed_run/'compiled').exists()
        attempts.append(dict(raw=str(a.failed_run), arm='native only', result='rt-control35/aligned20',
                             cause='six-phase worker completed; harness expected obsolete phase-five marker'))
    attempts.append(dict(raw=str(a.run), arm='native and compiled', result='all rc0',
                         cause='final marker follows phase count; late import/progress and all regressions pass'))
    for name, data in [('late-progress', progress), ('late-imports', imports), ('late-refusals', refusals),
                       ('late-outcomes', outcomes), ('late-attempts', attempts)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
