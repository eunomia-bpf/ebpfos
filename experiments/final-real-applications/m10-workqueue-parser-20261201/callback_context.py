"""Read callback identities and contexts from original M10 source lines."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from runtime.measure.native_trace import EVENT_LINE, trace_text


def write_csv(path, rows, fields):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def source_event(line):
    found = EVENT_LINE.match(line)
    if not found:
        return dict(raw=line.rstrip(), parsed=False)
    row = found.groupdict()
    row['parsed'] = True
    row['pid'], row['cpu'] = int(row['pid']), int(row['cpu'])
    row['time_ns'] = int(row['seconds'])*10**9 + int(row['fraction'].ljust(9, '0')[:9])
    row['flags'] = re.search(r'\[\d+\]\s+(\S+)', line)[1]
    row['fields'] = dict(re.findall(r'(\w+)=([^\s]+)', row['detail']))
    callback = re.search(r'\bfunction(?:=|\s+)([^\s]+)', row['detail'])
    row['callback'] = callback[1] if callback else None
    row['raw'] = line.rstrip()
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', choices=('native', 'aot'), required=True)
    parser.add_argument('--raw', type=Path, default=Path('/workspaces/store/trees/edit-loop-native/raw/m10-workqueue-redecode-20261201'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    original = args.raw / args.image
    source = original / 'corrected-reader'
    summary = json.loads((source / 'summary.json').read_text())
    if args.dry_run:
        print(json.dumps(dict(image=args.image, source=str(source), out=str(args.out),
                              recorded_crossing=summary['counts']['deferred_completed_after_switch'],
                              recorded_temporal_operation_subset=summary['counts']['operation_owned_deferred_after_switch'],
                              trace_parts=len(list((original/'run').glob('witness.cpu*.trace.gz.gz'))),
                              guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    rows, wanted, operations = [], defaultdict(set), {}
    with (source/'work_completions.jsonl').open() as stream:
        for line in stream:
            row = json.loads(line)
            if not row['crossed_cycles']:
                continue
            row['temporal_operation_association'] = row.get('operation_start_ns') is not None
            rows.append(row)
            for prefix in ('queue', 'start'):
                if row.get(prefix+'_trace_part') and row.get(prefix+'_line'):
                    wanted[row[prefix+'_trace_part']].add(row[prefix+'_line'])
            if row['temporal_operation_association']:
                operations[(row['origin_pid'], row['operation_start_ns'])] = None
    with (source/'operations.jsonl').open() as stream:
        for line in stream:
            operation = json.loads(line)
            key = (operation['pid'], operation['start_ns'])
            if key in operations:
                operations[key] = operation
    lines = {}
    for path, numbers in wanted.items():
        last = max(numbers)
        with trace_text(Path(path)) as stream:
            for number, line in enumerate(stream, 1):
                if number in numbers:
                    lines[(path, number)] = source_event(line)
                if number >= last:
                    break
    counts, groups, compact = Counter(), Counter(), []
    with gzip.open(args.out/'crossing-source-records.jsonl.gz', 'wt', compresslevel=1) as retained:
        for row in rows:
            queue = lines.get((row.get('queue_trace_part'), row.get('queue_line')))
            start = lines.get((row.get('start_trace_part'), row.get('start_line')))
            operation = operations.get((row.get('origin_pid'), row.get('operation_start_ns')))
            row.update(queue_source=queue, start_source=start, associated_operation=operation)
            observations = {}
            for prefix, event, expected_time, expected_pid in (
                ('queue', queue, row['queue_ns'], row['origin_pid']),
                ('start', start, row['start_ns'], row['worker_pid'])):
                is_timer = row['work'].startswith('hrtimer:')
                token_field = 'hrtimer' if is_timer else 'work'
                token = row['work'].removeprefix('hrtimer:')
                token_observed = (event or {}).get('fields', {}).get(token_field)
                if not is_timer and event:
                    match = re.search(r'\bwork(?: struct)?(?:[=:]|\s+)([0-9a-fA-Fx]+)(?=\s|:|$)', event['detail'])
                    token_observed = match[1] if match else None
                expected_event = ('hrtimer_start' if prefix=='queue' else 'hrtimer_expire_entry') if is_timer else (
                    'workqueue_queue_work' if prefix=='queue' else 'workqueue_execute_start')
                agrees = bool(event and event.get('parsed') and token_observed==token and
                              event['time_ns']==expected_time and event['pid']==expected_pid and
                              event['event']==expected_event)
                observations[prefix+'_source_agrees'] = agrees
                counts[prefix+'_source_missing'] += event is None
                counts[prefix+'_source_disagreement'] += event is not None and not agrees
            queue_callback = (queue or {}).get('callback')
            start_callback = (start or {}).get('callback')
            observations['callback_agrees'] = queue_callback is not None and queue_callback==start_callback
            counts['callback_missing_or_disagreement'] += not observations['callback_agrees']
            row['source_observations'] = observations
            row['image'] = args.image
            temporal = row['temporal_operation_association']
            flags = (start or {}).get('flags', '')
            same_pid = row['origin_pid']==row['worker_pid']
            same_cpu = queue is not None and start is not None and queue.get('cpu')==start.get('cpu')
            counts['crossing_completions'] += 1
            counts['temporal_operation_subset'] += temporal
            counts['temporal_operation_missing'] += temporal and operation is None
            counts['same_pid'] += same_pid
            counts['different_pid'] += not same_pid
            counts['same_cpu'] += same_cpu
            counts['different_or_missing_cpu'] += not same_cpu
            counts['temporal_same_pid'] += temporal and same_pid
            counts['temporal_different_pid'] += temporal and not same_pid
            hardirq = len(flags)>2 and flags[2] in ('h', 'H', 'Z')
            counts['expiry_hardirq'] += hardirq
            counts['temporal_expiry_hardirq'] += temporal and hardirq
            counts['temporal_hrtick'] += temporal and queue_callback=='hrtick'
            groups[(queue_callback or 'unknown', start_callback or 'unknown', flags, temporal)] += 1
            compact.append(dict(image=args.image, work=row['work'], callback_queue=queue_callback,
                                callback_start=start_callback, temporal_operation_association=temporal,
                                origin_pid=row['origin_pid'], expiry_current_pid=row['worker_pid'],
                                same_pid=same_pid, queue_cpu=(queue or {}).get('cpu'),
                                expiry_cpu=(start or {}).get('cpu'), queue_flags=(queue or {}).get('flags'),
                                expiry_flags=flags, operation_start_ns=row.get('operation_start_ns'),
                                operation_end_ns=(operation or {}).get('end_ns'),
                                origin_version=row.get('origin_version'), queue_ns=row['queue_ns'],
                                start_ns=row['start_ns'], end_ns=row['end_ns'],
                                crossed_cycles=json.dumps(row['crossed_cycles']), **observations))
            retained.write(json.dumps(row, separators=(',', ':'))+'\n')
    write_csv(args.out/'crossing-context.csv', compact, list(compact[0]) if compact else ['image'])
    grouped = [dict(image=args.image, callback_queue=key[0], callback_start=key[1],
                    expiry_flags=key[2], temporal_operation_association=key[3], completed=count)
               for key,count in sorted(groups.items())]
    write_csv(args.out/'callback-context-counts.csv', grouped,
              ['image', 'callback_queue', 'callback_start', 'expiry_flags', 'temporal_operation_association', 'completed'])
    result = dict(image=args.image, original_job=1372 if args.image=='native' else 1374,
                  source=str(source), counts=dict(counts), source_lines_retained=len(lines),
                  source_lines_requested=sum(map(len, wanted.values())),
                  decoded_counts_unchanged=summary['counts'], report_only=True,
                  interpretation='Association by the interrupted task and an open operation is temporal; it does not establish request ownership or callback composition inheritance.',
                  new_guest=False, compilation=dict(CC=0, LD=0, AR=0))
    (args.out/'summary.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    main()
