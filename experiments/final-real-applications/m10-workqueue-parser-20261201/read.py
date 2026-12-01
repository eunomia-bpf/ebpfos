"""Validate the retained-trace decoder on real stock workqueue records."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

from runtime.measure.native_trace import events, workqueue_intervals
from verifier.tools.componentizer.effects.switch_records import trace_message


def write_csv(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=Path.cwd())
    parser.add_argument('--old-revision', required=True)
    parser.add_argument('--out', type=Path, default=Path(__file__).parent)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    repo = args.repository.resolve()
    source = 'verifier/tools/componentizer/effects/switch_records.py'
    arms = [(image, job, repo / 'experiments/final-real-applications/component-within-boot-20261123' /
             f'ext4-{image}-{job}' / f'{image}-guest-serial.log.gz')
            for image, job in [('native', 2528), ('aot', 2530)]]
    if args.dry_run:
        print(json.dumps(dict(inputs=[str(p) for _, _, p in arms],
                              present=sum(p.is_file() for _, _, p in arms),
                              old_revision=args.old_revision, guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    old_bytes = subprocess.check_output(['git', '-C', str(repo), 'show', args.old_revision+':'+source])
    old = dict(__name__='retained_old_switch_records')
    exec(compile(old_bytes, '<retained old switch reader>', 'exec'), old)
    old_message = old['trace_message']
    event_names = {'workqueue_queue_work', 'workqueue_execute_start', 'workqueue_execute_end'}
    expected = dict(workqueue_queue_work='work_queue', workqueue_execute_start='work_start',
                    workqueue_execute_end='work_end')
    rows, examples, inputs = [], [], []
    for image, job, path in arms:
        records = list(events(path, event_names=event_names, decode_fields=True))
        original_counts, before, after = Counter(), Counter(), Counter()
        disagreements = []
        for record in records:
            base = dict(time_ns=record['monotonic_ns'], pid=record['pid'],
                        cpu=record['cpu'], line=record['line'])
            message = record['event']+': '+record['detail']
            previous = list(old_message(base, message))
            current = list(trace_message(base, message))
            original_counts[record['event']] += 1
            before.update(row['kind'] for row in previous)
            after.update(row['kind'] for row in current)
            # The shared stock reader uses this literal printed-ID spelling.
            work = record['detail'].split('work struct', 1)[1].lstrip('= ').split()[0].rstrip(':')
            if len(current) != 1 or current[0].get('kind') != expected[record['event']] or current[0].get('work') != work:
                disagreements.append(dict(line=record['line'], original=record, decoded=current))
            if not any(e['image'] == image and e['event'] == record['event'] for e in examples):
                examples.append(dict(image=image, job=job, event=record['event'], physical_line=record['line'],
                                     message=message, before=previous, after=current))
        triples, state = workqueue_intervals(records, queue_after_ns=0)
        rows.append(dict(image=image, job=job, stock_queue=original_counts['workqueue_queue_work'],
                         stock_start=original_counts['workqueue_execute_start'],
                         stock_end=original_counts['workqueue_execute_end'],
                         before_queue=before['work_queue'], before_start=before['work_start'], before_end=before['work_end'],
                         after_queue=after['work_queue'], after_start=after['work_start'], after_end=after['work_end'],
                         decoded_field_disagreements=len(disagreements), shared_stock_triples=len(triples),
                         unmatched_stock_events=sum(state['unmatched_trace_events'].values()),
                         pending_stock_queues=state['unpaired_trace_queues'], unfinished_stock_executions=state['unfinished_trace_executions'],
                         compilation_cc_ld_ar_lines=0))
        (args.out/(image+'-disagreements.json')).write_text(json.dumps(disagreements, indent=2)+'\n')
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024), b''):
                digest.update(block)
        inputs.append(dict(image=image, job=job, path=str(path.relative_to(repo)),
                           bytes=path.stat().st_size, sha256=digest.hexdigest()))
    timer_rows = []
    for image, job in [('native', 1372), ('aot', 1374)]:
        path = repo / 'experiments/usecases/component-composition/high-frequency-20261123' / f'will-{image}-switch-{job}' / 'work_completions.jsonl.gz'
        counts, crossing, owned = Counter(), Counter(), Counter()
        with gzip.open(path, 'rt') as stream:
            for line in stream:
                row = json.loads(line)
                kind = 'hrtimer' if row['work'].startswith('hrtimer:') else 'workqueue'
                counts[kind] += 1
                crossing[kind] += bool(row['crossed_cycles'])
                owned[kind] += bool(row['crossed_cycles']) and row.get('operation_start_ns') is not None
        for kind in ('hrtimer', 'workqueue'):
            timer_rows.append(dict(image=image, job=job, kind=kind, completed=counts[kind],
                                   crossing_update=crossing[kind], operation_owned_crossing=owned[kind]))
        inputs.append(dict(image=image, job=job, path=str(path.relative_to(repo)),
                           bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    write_csv(args.out/'stock-events.csv', rows)
    write_csv(args.out/'retained-completion-kinds.csv', timer_rows)
    (args.out/'examples.json').write_text(json.dumps(examples, indent=2)+'\n')
    (args.out/'inputs.json').write_text(json.dumps(inputs, indent=2)+'\n')
    summary = dict(old_revision=args.old_revision, old_reader_sha256=hashlib.sha256(old_bytes).hexdigest(),
                   old_reader_source=source, stock_validation=rows, retained_completion_kinds=timer_rows,
                   new_guest=False, compilation=dict(CC=0, LD=0, AR=0),
                   scope='Real retained stock-event format validation and a recount of already exported completion rows. Original M10 trace archives are not available locally; no changed 1372/1374 denominator, unfinished count or guarantee is inferred.')
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
