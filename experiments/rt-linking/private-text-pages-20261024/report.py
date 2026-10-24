#!/usr/bin/env python3
"""Extract the retired experiment's actual result; a failing client stays failed."""
import argparse
import csv
import gzip
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, default=Path('results/rt-private-text-pages-20261024-01'))
    parser.add_argument('--out', type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    sample = args.raw / 'canonical-frame-run/diagnostic'
    rows = list(csv.DictReader(gzip.open(sample / 'text-pages.csv.gz', 'rt')))
    rc = int(gzip.open(sample / 'client.rc.gz', 'rt').read())
    contexts = [r for r in rows if r['kind'] == 'context']
    calls = [r for r in rows if int(r['iterations'])]
    groups = [r for r in calls if r['phase'] == 'co-running']
    last = rows[-1]
    # Cross-check independent checksums, shared counts, and the recorded failure.
    assert all(r['sum'] == r['expected'] for r in calls)
    assert all(r['errors'] == '0' for r in rows)
    assert len({r['pgrp'] for r in groups}) == 2
    assert len({r['data_pfn'] for r in rows}) == 1
    assert sum(int(r['iterations']) for r in calls) + 4 * len(contexts) == sum(int(last['count' + str(i)]) for i in range(3))
    assert rc == 5 and last['live_views'] == '2' and last['released_views'] == '3'
    assert {r['irq_result'] for r in contexts} == {'7', '9'}
    extracted = [
        ('design', 'status', 'retired', 'Replaced by syscall and object bindings on 2026-10-24'),
        ('canonical-frame-run', 'client_exit', rc, 'Failed: two of five view allocations not released within three seconds'),
        ('canonical-frame-run', 'rows', len(rows), 'Raw diagnostic serial tee; excluded from performance claims'),
        ('canonical-frame-run', 'call_checksum_failures', sum(r['sum'] != r['expected'] for r in calls), 'Dedicated added native export; not a replaced Linux function'),
        ('canonical-frame-run', 'explicit_calls', sum(int(r['iterations']) for r in calls), 'Includes fork/exec/shared-mm checks'),
        ('canonical-frame-run', 'shared_counter_calls', sum(int(last['count' + str(i)]) for i in range(3)), 'Includes eight context calls'),
        ('canonical-frame-run', 'process_groups', len({r['pgrp'] for r in groups}), 'Eight million calls per group; shared data frame'),
        ('canonical-frame-run', 'live_views_after_drain', last['live_views'], 'Retirement fails; no lifetime correctness claim'),
        ('canonical-frame-run', 'released_views_after_drain', last['released_views'], 'Expected five'),
        ('canonical-frame-run', 'worker_context_samples', len(contexts), 'Finite samples only; lazy borrowed-mm selection race not tested'),
        ('canonical-frame-run', 'hard_interrupt_results', '7;9', 'Interrupt follows interrupted process view: rejected design'),
        ('canonical-frame-run', 'worker_global_results', ';'.join(r['work_result'] for r in contexts), 'Both worker samples use init_mm'),
        ('canonical-frame-run', 'worker_attached_results', ';'.join(r['work_attached_result'] for r in contexts), 'Explicit mm attachment changes text version'),
        ('canonical-frame-run', 'worker_detached_results', ';'.join(r['work_detached_result'] for r in contexts), 'Both return to baseline'),
        ('wrap-guard-run', 'client_exit', gzip.open(args.raw / 'wrap-guard-run/diagnostic/client.rc.gz', 'rt').read().strip(), 'Fork copied selected virtual text; canonical physical frame fixes that observed mismatch'),
        ('first-run', 'failure', 'ENOEXEC', 'CONFIG_BINFMT_SCRIPT absent'),
        ('script-init-run', 'failure', 'clock_and_archive', 'Clock refused; missing tmp directory blocked archive'),
        ('clock-readback-run', 'failure', 'refined-jiffies', 'One CPU and unavailable reliable timer; no execution credit'),
        ('first-text-run;monitor-run', 'failure', 'last_PGD_wrap', 'Two registration stalls; separately published generic kernel fix acdac1621'),
        ('acceptance', 'live_compatibility_enforced', 0, 'Independent source preflight not wired into publication'),
        ('acceptance', 'performance_or_livepatch_claim', 0, 'Diagnostic observer; no valid comparison or memory-saving claim'),
    ]
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / 'results.csv').open('w') as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(['run', 'metric', 'value', 'scope']); w.writerows(extracted)
    with (args.out / 'samples.csv').open('w') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n"); w.writeheader()
        w.writerows(r for r in rows if r['phase'] != 'drain')
        w.writerow(last)
    print(f'Extracted {len(rows)} rows; client exit {rc}; retired design remains failed')


if __name__ == '__main__':
    main()
