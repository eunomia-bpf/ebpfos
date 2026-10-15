"""Keep original BusyBox regressions distinct from later scheduler cuts."""
from collections import Counter
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = ROOT / 'docs/history/wk-runs/wk-module-cut-20261015T044116Z/regressions.csv'


def write_table(path, records):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    if path.stat().st_size > 1_000_000:
        raise ValueError('regression extract exceeds 1 MB')


def publish(output):
    with ORIGINAL.open() as stream:
        original = {row['function']: row for row in csv.DictReader(stream)}
    current = {}
    for part in sorted(output.glob('functions-*.csv')):
        with part.open() as stream:
            for row in csv.DictReader(stream):
                if row['module'] == 'kernel/sched':
                    current[row['function']] = row
    pairs = {}
    pair_path = output / 'first-stop-functions.csv'
    if pair_path.exists():
        with pair_path.open() as stream:
            pairs = {row['function']: row for row in csv.DictReader(stream)}
    records = []
    for name in sorted(original.keys() & current.keys()):
        origin, row = original[name], current[name]
        pair = pairs.get(name, {})
        records.append(dict(function=name, original_busybox_lost_admission=origin['lost_admission'],
            original_owner=origin['owner'], original_commits=origin['commits'],
            original_attribution=origin['attribution'], scheduler_compiled=row['compiled'],
            scheduler_own_body_admitted=row['own_body_admitted'], scheduler_closure=row['closure_complete'],
            scheduler_cause=row['cause'], scheduler_instruction=row['instruction'],
            scheduler_failed_subprogram=row['failed_subprogram'],
            previous_scheduler_cause=pair.get('previous_cause', ''),
            previous_scheduler_instruction=pair.get('previous_instruction', ''),
            scheduler_movement=pair.get('movement', 'no previous scheduler comparison'),
            remaining_mechanism=row['mechanism'], remaining_owner=row['owner']))
    if not records:
        return None
    write_table(output / 'busybox-145-scheduler.csv', records)
    causes = Counter(row['scheduler_cause'] for row in records)
    movement = Counter(row['scheduler_movement'] for row in records)
    own = sum(row['scheduler_own_body_admitted'] == 'True' for row in records)
    counts = [dict(metric='original BusyBox regressions', functions=len(original)),
              dict(metric='measured scheduler intersection', functions=len(records)),
              dict(metric='outside this module measurement', functions=len(original)-len(records)),
              dict(metric='scheduler own-body admitted', functions=own)]
    counts += [dict(metric='scheduler movement: '+key, functions=value)
               for key, value in sorted(movement.items())]
    write_table(output / 'busybox-145-scheduler-counts.csv', counts)
    frontier = '; '.join(f'{cause}: **{count}**' for cause, count in causes.most_common())
    (output / 'busybox-145-scheduler.md').write_text(
        '# Original BusyBox regressions on the scheduler cut\n\n'
        f'This completed module cut measures **{len(records)} of the original {len(original)} names**; '
        f'the other {len(original)-len(records)} are outside its scope. Own-body admissions '
        f'under the scheduler native boundary: **{own}**. This is not a new BusyBox-path measurement or '
        'a recovery claim for the original BusyBox boundary. '
        '[Names, original owners/commit evidence and current stops](busybox-145-scheduler.csv); '
        '[counts and same-module movement](busybox-145-scheduler-counts.csv).\n\n'
        f'Scheduler first stops: {frontier}. Same-module movement: {dict(movement)}. '
        'Original commit attributions remain evidence about the earlier entry/contract changes; '
        'changed compiler and registered image do not isolate the cause of later movement. '
        'Missing real internal callees remain dependency-not-compiled obligations.\n\n'
        f'This is a read-only join of the [completed scheduler result](analysis.md), '
        f'whose raw source is `results/{output.name}/sched/`, and the '
        '[original attribution](../wk-module-cut-20261015T044116Z/regressions.md). '
        'No compiler or KVM calls are added. The latest complete BusyBox comparison still '
        '[tracks all145 separately](../wk-scheduler-cut-20261015T052501Z/busybox-145-current.md).\n')
    return dict(measured=len(records), own_body=own, movement=dict(movement))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    print(publish(parser.parse_args().output))
