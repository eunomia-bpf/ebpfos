"""Associate retained private queue call boundaries with printed stock tokens."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path

from runtime.measure.native_trace import events, serial_json_record, workqueue_intervals


def table(path, rows, fields):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(serial=str(args.serial), present=args.serial.is_file(),
                              out=str(args.out), guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    setup = None
    with gzip.open(args.serial, 'rt', errors='replace') as stream:
        for number, line in enumerate(stream, 1):
            if 'LOADER_CALLBACK_TRACE\t' in line:
                setup, _ = serial_json_record(line, 'LOADER_CALLBACK_TRACE\t')
                setup_line = number
    if setup is None:
        raise ValueError('retained callback setup metadata absent')
    metadata = {r['address']: r for r in setup.get('work_functions', [])}
    by_symbol = {r['kernel_symbol']: r for r in metadata.values() if r.get('kernel_symbol')}
    layouts = setup.get('offsets', {}).get('worker_journals', {})
    journal_events = {'journal_release', 'journal_release_return',
                      'journal_retire', 'journal_retire_return'}
    names = journal_events | {'workqueue_queue_work', 'workqueue_execute_start', 'workqueue_execute_end'}
    calls = defaultdict(list)
    stock = defaultdict(list)
    boundaries, observations, counts, raw_lines = [], [], Counter(), set()
    for event in sorted(events(args.serial, event_names=names, decode_fields=True),
                        key=lambda r: (r['monotonic_ns'], r['line'])):
        name, fields = event['event'], event['_fields']
        context = (event['cpu'], event['pid'])
        if name in journal_events:
            counts[name] += 1
            raw_lines.add(event['line'])
            if not name.endswith('_return'):
                calls[context].append(dict(entry=event, queues=[]))
                continue
            if not calls[context]:
                observations.append(dict(reason='return_without_entry', line=event['line']))
                continue
            call = calls[context].pop()
            entry, queued = call['entry'], call['queues']
            original = entry['_fields']
            reason = None
            if entry['event']+'_return' != name:
                reason = 'different_event_role'
            elif any(original.get(key) != fields.get(key) for key in ('work', 'callback')):
                reason = 'changed_return_fields'
            elif not all(original.get(key) for key in ('work', 'callback')):
                reason = 'missing_pointer_fields'
            elif len(queued) != 1:
                reason = 'stock_queue_count_'+str(len(queued))
            if reason:
                observations.append(dict(reason=reason, entry_line=entry['line'], return_line=event['line']))
                continue
            callback = int(original['callback'], 16)
            worker = metadata.get(callback)
            if worker is None or queued[0]['_fields'].get('function') != worker.get('kernel_symbol'):
                observations.append(dict(reason='callback_metadata_mismatch', entry_line=entry['line'],
                                         return_line=event['line']))
                continue
            layout = layouts.get(worker['function'])
            raw_work = int(original['work'], 16)
            printed_work = queued[0]['detail'].split('work struct', 1)[1].lstrip('= ').split()[0].rstrip(':')
            row = dict(function=worker['function'], program_id=worker['program_id'],
                       callback_address=original['callback'], kernel_symbol=worker['kernel_symbol'],
                       raw_work=original['work'], printed_work=printed_work,
                       journal_work_offset=layout['work_offset'] if layout else None,
                       queue_associated_entry_set=hex(raw_work-layout['work_offset']) if layout else None,
                       entry_line=entry['line'], queue_line=queued[0]['line'], return_line=event['line'],
                       cpu=entry['cpu'], pid=entry['pid'], entry_ns=entry['monotonic_ns'],
                       queue_ns=queued[0]['monotonic_ns'], return_ns=event['monotonic_ns'])
            for field in ('count', 'code_count', 'active', 'published', 'programs', 'code_programs'):
                row['journal_'+field] = original.get('journal_'+field)
            boundaries.append(row)
        else:
            if name == 'workqueue_queue_work' and calls[context]:
                calls[context][-1]['queues'].append(event)
            symbol = fields.get('function')
            if symbol in by_symbol:
                counts[name] += 1
                stock[symbol].append(event)
                raw_lines.add(event['line'])
    for context, pending in calls.items():
        observations.extend(dict(reason='entry_without_return', cpu=context[0], pid=context[1],
                                 entry_line=call['entry']['line']) for call in pending)
    completed, states = [], []
    by_queue = {row['queue_line']: row for row in boundaries}
    for symbol, worker in by_symbol.items():
        triples, state = workqueue_intervals(stock[symbol], queue_after_ns=0)
        states.append(dict(function=worker['function'], completed_triples=len(triples), **state))
        for triple in triples:
            linked = by_queue.get(triple['queue_line'])
            completed.append(dict(function=worker['function'], **triple,
                                  raw_boundary_joined=linked is not None,
                                  raw_work=linked['raw_work'] if linked else None,
                                  queue_associated_entry_set=linked['queue_associated_entry_set'] if linked else None))
    aliases = defaultdict(set)
    for row in boundaries:
        aliases[row['printed_work']].add(row['raw_work'])
    table(args.out/'queue-journals.csv', boundaries,
          list(boundaries[0]) if boundaries else ['function', 'raw_work', 'queue_associated_entry_set'])
    table(args.out/'worker-callbacks.csv', completed,
          list(completed[0]) if completed else ['function', 'raw_boundary_joined'])
    retained_lines = []
    with gzip.open(args.serial, 'rt', errors='replace') as stream:
        for number, line in enumerate(stream, 1):
            if number in raw_lines:
                retained_lines.append(dict(line=number, text=line))
    (args.out/'original-lines.json').write_text(json.dumps(retained_lines, indent=2)+'\n')
    (args.out/'callback-setup.json').write_text(json.dumps(dict(serial_line=setup_line, metadata=setup), indent=2)+'\n')
    digest = hashlib.sha256()
    with args.serial.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
    summary = dict(serial=str(args.serial), serial_sha256=digest.hexdigest(), event_counts=dict(counts),
                   completed_raw_boundaries=len(boundaries), stock_states=states,
                   joined_callback_triples=sum(r['raw_boundary_joined'] for r in completed),
                   observed_printed_token_aliases={k: sorted(v) for k, v in aliases.items() if len(v)>1},
                   observations=observations, private_probe_observations=[r for r in setup['observations']
                       if 'journal_' in r.get('definition', '') or 'worker_journal_error' in r],
                   scope='Queue-entry journal headers and exact call-boundary association to printed stock tokens. Computed container bases are not worker-entry register reads, complete graph membership, callback leases or physical reclamation proof.',
                   compilation=dict(CC=0, LD=0, AR=0), guest=False)
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
