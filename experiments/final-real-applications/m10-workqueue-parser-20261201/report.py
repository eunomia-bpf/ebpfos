"""Compare corrected original-trace outputs while preserving historical results."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from runtime.measure.native_trace import trace_text


def digest(stream):
    result, size = hashlib.sha256(), 0
    for block in iter(lambda: stream.read(1024*1024), b''):
        result.update(block)
        size += len(block)
    return dict(bytes=size, sha256=result.hexdigest())


def table(path, rows, fields=None):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields or list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, default=Path('/workspaces/store/trees/edit-loop-native/raw/m10-workqueue-redecode-20261201'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--repository', type=Path, default=Path.cwd())
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(raw=str(args.raw), summaries_present=sum(
            (args.raw/image/'corrected-reader/summary.json').is_file() for image in ('native','aot')),
            out=str(args.out), guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    results, callbacks, remaining, crossings = [], [], [], []
    for image, original_job, reader_job in [('native',1372,2532),('aot',1374,2533)]:
        source = args.raw/image/'corrected-reader'
        old = args.repository/'experiments/usecases/component-composition/high-frequency-20261123'/f'will-{image}-switch-{original_job}'
        out = args.out/image
        out.mkdir(exist_ok=True)
        summary = json.loads((source/'summary.json').read_text())
        old_summary = json.loads((old/'summary.json').read_text())
        with gzip.open(old/'operations.jsonl.gz','rb') as stream:
            old_operations = digest(stream)
        with (source/'operations.jsonl').open('rb') as stream:
            new_operations = digest(stream)
        timers, ordinary, callback_counts = Counter(), [], Counter()
        timer_differences = 0
        with gzip.open(old/'work_completions.jsonl.gz','rt') as previous, (source/'work_completions.jsonl').open() as current:
            old_rows = (json.loads(line) for line in previous)
            for line in current:
                row = json.loads(line)
                if row['work'].startswith('hrtimer:'):
                    timers['completed'] += 1
                    timers['crossing_update'] += bool(row['crossed_cycles'])
                    reference = next(old_rows, None)
                    timer_differences += reference is None or {k:row.get(k) for k in reference} != reference
                else:
                    found = re.search(r'function=([^\s]+)',row.get('queue_message') or '')
                    row['callback'] = found[1] if found else None
                    ordinary.append(row)
                    callback_counts[row['callback']] += 1
                    if row['crossed_cycles']:
                        crossings.append(dict(image=image, **row))
            old_timer_tail = sum(1 for _ in old_rows)
        pending = [json.loads(line) for line in (source/'unfinished_work_rows.jsonl').open()]
        wanted = defaultdict(dict)
        for row in pending:
            if row.get('queue_trace_part') and row.get('queue_line'):
                wanted[Path(row['queue_trace_part'])][row['queue_line']] = row
        for path, locations in wanted.items():
            with trace_text(path) as stream:
                for number,line in enumerate(stream,1):
                    if number in locations:
                        row = locations[number]
                        row['original_queue_line'] = line.rstrip()
                        found = re.search(r'function=([^\s]+)',line)
                        row['callback'] = found[1] if found else None
                    if number >= max(locations):
                        break
        remaining.extend(dict(image=image, **row) for row in pending)
        table(out/'ordinary-work-completions.csv',[
            dict(work=r['work'],callback=r['callback'],origin_pid=r['origin_pid'],origin_scope=r['origin_scope'],
                 operation_start_ns=r.get('operation_start_ns'),origin_version=r.get('origin_version'),
                 queue_ns=r['queue_ns'],start_ns=r['start_ns'],end_ns=r['end_ns'],
                 crossed_cycles=json.dumps(r['crossed_cycles']),queue_trace_part=r.get('queue_trace_part'),
                 queue_line=r.get('queue_line'),queue_message=r.get('queue_message'),
                 start_trace_part=r.get('start_trace_part'),start_line=r.get('start_line')) for r in ordinary])
        callbacks.extend(dict(image=image,callback=name,completed=count) for name,count in callback_counts.items())
        for name in ('work_completions','unfinished_work_rows','switches','gaps'):
            with (source/(name+'.jsonl')).open('rb') as incoming, gzip.open(out/(name+'.jsonl.gz'),'wb',compresslevel=1) as retained:
                shutil.copyfileobj(incoming,retained,1024*1024)
        for name in ('summary.json','counts.csv'):
            shutil.copyfile(source/name,out/name)
        shutil.copyfile(args.raw/image/'restore.json',out/'restore.json')
        shutil.copyfile(args.raw/image/'reader-command.json',out/'reader-command.json')
        validation = dict(old_operations=old_operations,new_operations=new_operations,
                          operations_byte_identical=old_operations==new_operations,
                          old_timer_row_differences=timer_differences,unmatched_old_timer_rows=old_timer_tail,
                          source=str(source),historical_results=str(old))
        (out/'comparison.json').write_text(json.dumps(validation,indent=2)+'\n')
        counts = summary['counts']
        results.append(dict(image=image,original_job=original_job,reader_job=reader_job,
                            complete_operations=counts['paired_selected_operations'],mixed_operations=counts['mixed_selected_operations'],
                            successful_updates=counts['successful_transitions'],peer_entries=counts['other_scope_entries'],
                            operations_byte_identical=old_operations==new_operations,
                            hrtimer_completed=timers['completed'],hrtimer_crossing_update=timers['crossing_update'],
                            ordinary_work_completed=len(ordinary),ordinary_work_crossing_update=sum(bool(r['crossed_cycles']) for r in ordinary),
                            deferred_completed_crossing_update=counts['deferred_completed_after_switch'],
                            operation_owned_crossing_update=counts['operation_owned_deferred_after_switch'],
                            old_unfinished_selected=old_summary['counts']['unfinished_selected_work'],
                            corrected_unfinished_selected=counts['unfinished_selected_work'],
                            all_scope_unfinished=counts['unfinished_work'],
                            remaining_peer=sum(r.get('origin_scope')=='peer' for r in pending),
                            remaining_unknown=sum(r.get('origin_scope')=='unknown' for r in pending),
                            lost_counter_sum=summary['capture_loss']['lost_counter_sum'],
                            old_timer_row_differences=timer_differences,unmatched_old_timer_rows=old_timer_tail))
    table(args.out/'results.csv',results)
    table(args.out/'ordinary-callbacks.csv',callbacks)
    table(args.out/'remaining-work.csv',[
        dict(image=r['image'],work=r['work'],state=r['state'],origin_pid=r.get('origin_pid'),
             origin_scope=r.get('origin_scope'),callback=r.get('callback'),queue_ns=r.get('queue_ns'),
             source=r.get('queue_trace_part'),source_line=r.get('queue_line'),
             original_queue_line=r.get('original_queue_line')) for r in remaining])
    (args.out/'remaining-work.json').write_text(json.dumps(remaining,indent=2)+'\n')
    (args.out/'ordinary-crossing-work.json').write_text(json.dumps(crossings,indent=2)+'\n')
    (args.out/'summary.json').write_text(json.dumps(dict(results=results,new_guest=False,
        compilation=dict(CC=0,LD=0,AR=0),
        scope='Corrected host decoding of original 1372/1374 captures. Historical reports retained; finite completion timing does not prove callback composition inheritance, physical reclamation or all-CPU quiescence.'),indent=2)+'\n')
    print(json.dumps(dict(results=results)))


if __name__=='__main__':
    main()
