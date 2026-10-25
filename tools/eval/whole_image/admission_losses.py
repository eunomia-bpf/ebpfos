"""Named loss triage from completed, comparable original-function tables."""
from collections import Counter
import csv
import io


def measure(rows, before, previous, busybox_names=()):
    from report import cause, owner
    busybox_names = set(busybox_names)
    losses = []
    for row in sorted(rows, key=lambda row: row['function']):
        name = row['function']
        own_lost = name in before['admitted'] and not row['admitted']
        closure_lost = name in before['closure_complete'] and not row['closure_complete']
        if not own_lost and not closure_lost:
            continue
        if row['admitted']:
            normalized, lane = 'dependency closure incomplete', 'P/U/V/SC (callees)'
        else:
            normalized = row.get('failure_cause') or cause(row)
            lane = row.get('failure_owner') or owner(normalized, [])
        losses.append(dict(function=name, own_body_lost=own_lost,
            closure_lost=closure_lost, busybox_path=name in busybox_names,
            compiled=row['compiled'], own_body_verdict=row.get('own_body_verdict', 'not_checked'),
            cause=normalized, owner=lane,
            diagnostic=row.get('compiler_diagnostic', row.get('compiler_message', ''))
                       if not row['compiled'] else row.get('verifier_message', ''),
            responsible_commit='', attribution='cause-based triage; causal commit not isolated'))
    return dict(previous=previous, functions=losses,
        own_body_lost=sum(row['own_body_lost'] for row in losses),
        closure_lost=sum(row['closure_lost'] for row in losses),
        closure_only_lost=sum(row['closure_lost'] and not row['own_body_lost'] for row in losses),
        busybox_closure_lost=sum(row['closure_lost'] and row['busybox_path'] for row in losses),
        causes=[dict(cause=cause, owner=lane, functions=count)
                for (cause, lane), count in sorted(Counter((row['cause'], row['owner'])
                    for row in losses).items(), key=lambda item: (-item[1], item[0]))])


def line(data):
    if not data['functions']:
        return ''
    reasons = '; '.join(f'`{row["cause"]}` {row["functions"]} ({row["owner"]})'
                        for row in data['causes'][:3])
    return (f'Admission-loss triage: {data["own_body_lost"]} own-body, '
            f'{data["closure_lost"]} closure ({data["closure_only_lost"]} closure-only), '
            f'{data["busybox_closure_lost"]} BusyBox closures. {reasons}. '
            'Named diagnostics and owners are in the analysis CSVs; causal commits remain unisolated.')


def csv_parts(data, stem, max_bytes=1_000_000):
    """Keep every loss and its diagnostic, splitting extracts at the data limit."""
    if not data.get('functions'):
        return {}
    fields = ['function', 'own_body_lost', 'closure_lost', 'busybox_path', 'compiled',
              'own_body_verdict', 'cause', 'owner', 'diagnostic', 'responsible_commit', 'attribution']
    def encode(values):
        stream = io.StringIO()
        csv.writer(stream, lineterminator='\n').writerow(values)
        return stream.getvalue()
    header = encode(fields)
    parts = []
    body = header
    size = len(header.encode())
    for row in data['functions']:
        encoded = encode([row[field] for field in fields])
        length = len(encoded.encode())
        if length + len(header.encode()) > max_bytes:
            raise ValueError('one loss diagnostic exceeds CSV part size; retain raw')
        if size + length > max_bytes:
            parts.append(body)
            body, size = header, len(header.encode())
        body += encoded
        size += length
    parts.append(body)
    return {f'{stem}-losses-{index:02d}.csv': body for index, body in enumerate(parts, 1)}
