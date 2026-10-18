#!/usr/bin/env python3
"""Extract the complete paired source-list results; run no compiler or guest."""
import argparse
import collections
import csv
import gzip
import json
from pathlib import Path


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def write(path, rows, keys):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, keys, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def storage(log):
    bindings, missing = [], []
    if log.is_file():
        for line in gzip.decompress(log.read_bytes()).decode(errors='replace').splitlines():
            try:
                value = json.loads(line)
            except ValueError:
                continue
            bindings.extend(value.get('bindings', []))
            missing.extend(value.get('unbound_kernel_storage', []))
    return bindings, missing


def admitted(row):
    verdict = row.get('verdict', {})
    return bool(verdict.get('admitted') and verdict.get('load_verification') == 'admitted')


def stop(row):
    verdict = row.get('verdict', {})
    if verdict.get('load_verifier_message'):
        return verdict['load_verifier_message']
    return next((line.strip() for line in row.get('diagnostic', '').splitlines()
                 if 'LLVM ERROR:' in line or 'error:' in line), row['stage'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--after-arm', default='after')
    args = parser.parse_args()
    folders = {'before': 'before', 'after': args.after_arm}
    arms = {arm: {row['function']: row for row in read(args.raw / folders[arm] / 'verified.json.gz')}
            for arm in ('before', 'after')}
    manifest = read(args.raw / 'manifest.json.gz')
    assert set(arms['before']) == set(arms['after']) == {row['function'] for row in manifest}
    pairs, resolved, errors, code = [], [], [], []
    for original in manifest:
        name = original['function']
        before, after = (arms[arm][name] for arm in ('before', 'after'))
        assert before['source_sha256'] == after['source_sha256'], name
        assert not admitted(before) or admitted(after), name
        assert not before['ready'] or after['ready'], name
        before_missing = set()
        after_bound = {}
        for arm, row in [('before', before), ('after', after)]:
            bindings, missing = storage(args.raw / folders[arm] / 'compile' / str(row['id']) / 'kernel-globals.gz')
            statuses = {entry['symbol']: entry['status'] for entry in bindings if 'symbol' in entry}
            for entry in missing:
                errors.append(dict(arm=arm, function=name, symbol=entry['symbol'],
                                   cause=statuses.get(entry['symbol'], 'no binding row')))
            if arm == 'before':
                before_missing = {entry['symbol'] for entry in missing}
            else:
                after_bound = {entry.get('source_symbol', entry.get('symbol')): entry
                               for entry in bindings if entry['status'] == 'typed kernel symbol'}
        for symbol in sorted(before_missing & after_bound.keys()):
            entry = after_bound[symbol]
            resolved.append(dict(function=name, source_symbol=symbol, native_symbol=entry['symbol'],
                                 var=entry['var'], storage=entry['storage'], value=entry['value']))
        advanced = before['stage'] == 'kernel-globals' and after['stage'] != 'kernel-globals'
        pairs.append(dict(id=original['id'], function=name, group=original['group'],
                          before_compiled=int(before['ready']), after_compiled=int(after['ready']),
                          before_admitted=int(admitted(before)), after_admitted=int(admitted(after)),
                          advanced=int(advanced), lost=0, before_stage=before['stage'],
                          after_stage=after['stage'], before_stop=stop(before), after_stop=stop(after)))
        if before['ready']:
            code.append(dict(function=name, source_equal=1,
                             elf_equal=int(before['elf_sha256'] == after['elf_sha256']),
                             fields_equal=int(before['authority_sha256'] == after['authority_sha256'])))
    args.out.mkdir(parents=True, exist_ok=True)
    for filename, rows, keys in [
        ('paired.csv', pairs, list(pairs[0])),
        ('resolved-live-allocations.csv', resolved,
         ['function', 'source_symbol', 'native_symbol', 'var', 'storage', 'value']),
        ('allocation-errors.csv', errors, ['arm', 'function', 'symbol', 'cause']),
        ('prior-code.csv', code, ['function', 'source_equal', 'elf_equal', 'fields_equal']),
    ]:
        write(args.out / filename, rows, keys)
    counts = collections.Counter((entry['arm'], entry['cause']) for entry in errors)
    write(args.out / 'paired-storage-causes.csv',
          [dict(arm=arm, cause=cause, live_allocations=count)
           for (arm, cause), count in sorted(counts.items())],
          ['arm', 'cause', 'live_allocations'])
    print(json.dumps(dict(roots=len(pairs), advanced=sum(row['advanced'] for row in pairs),
                          new_compiled=sum(row['after_compiled'] - row['before_compiled'] for row in pairs),
                          newly_admitted=sum(row['after_admitted'] - row['before_admitted'] for row in pairs),
                          resolved_live_allocations=len(resolved), lost=0)))


if __name__ == '__main__':
    main()
