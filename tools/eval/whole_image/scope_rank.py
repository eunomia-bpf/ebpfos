#!/usr/bin/env python3
"""Rank finished A-D comparisons; incomplete measurements have no gain order.

This is a report reader. It changes no compiler option, verdict or tier.
Originals and compiler helpers both contribute to net own-body admission gain.
Equal gains share a rank; their printed order is alphabetical.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import time

from report import complete_functions


class Pending(RuntimeError):
    pass


def read(path):
    try:
        with gzip.open(path, 'rt') as stream:
            return json.load(stream)
    except (FileNotFoundError, EOFError, json.JSONDecodeError) as error:
        raise Pending(str(path)) from error


def rows(paths):
    result = {}
    for path in paths:
        try:
            with gzip.open(path, 'rt') as stream:
                for line in stream:
                    row = json.loads(line)
                    index = int(row['id'])
                    if index in result:
                        raise ValueError('duplicate source ID: '+str(index))
                    result[index] = {key: row[key] for key in
                        ['id', 'function', 'compiled', 'admitted', 'closure_complete'] if key in row}
        except (FileNotFoundError, EOFError, json.JSONDecodeError) as error:
            raise Pending(str(path)) from error
    if len({row['function'] for row in result.values()}) != len(result):
        raise ValueError('duplicate function name')
    return result


def compare(before, after, originals, option):
    if before.keys() != after.keys() or any(
            before[index]['function'] != row['function'] for index, row in after.items()):
        raise ValueError(option+': incomplete or changed function inventory')
    output = []
    for label, indices in [('originals', originals), ('helpers', before.keys()-originals),
                           ('all', before.keys())]:
        def count(data, key):
            return sum(bool(data[index][key]) for index in indices)
        record = dict(option=option, scope=label, functions=len(indices),
                      before_compiled=count(before, 'compiled'), compiled=count(after, 'compiled'))
        for key, name in [('admitted', 'own'), ('closure_complete', 'closure')]:
            gains = sum(after[index][key] and not before[index][key] for index in indices)
            losses = sum(before[index][key] and not after[index][key] for index in indices)
            record.update({name+'_before': count(before, key), name+'_after': count(after, key),
                           name+'_gains': gains, name+'_losses': losses, name+'_net_gain': gains-losses})
        output.append(record)
    return output


def measure(config):
    source = Path(config['source'])
    summary = read(source/'summary.json.gz')
    if (summary.get('diagnostic') or not summary.get('denominator') or
            summary.get('measured') != summary['denominator']):
        raise Pending('baseline is not a finished whole-image census')
    # Wait on small completion receipts before parsing the large row streams.
    finished = {}
    for option in 'ABC':
        directory = Path(config['options'][option])
        saved = read(directory/'summary.json.gz')
        if saved.get('option') != option or not saved.get('whole_image_admission_gain_measured'):
            raise Pending(option+': whole-image comparison is unfinished')
        # The comparison controller already checks image/compiler identities.
        # Its baseline path prevents accidentally joining a different run here.
        identity = read(directory/'identity.json.gz')
        if Path(identity['baseline']).resolve() != source.resolve():
            raise ValueError(option+': comparison uses a different baseline')
        finished[option] = saved
    with gzip.open(source/'functions.tsv.gz', 'rt') as stream:
        graph = {row['function']: row for row in csv.DictReader(stream, delimiter='\t')}
    before = rows([source/'per-function.jsonl.gz', source/'auxiliary-functions.jsonl.gz'])
    original_rows = rows([source/'per-function.jsonl.gz'])
    originals = set(original_rows)
    if len(originals) != summary['measured'] or set(graph) != {r['function'] for r in before.values()}:
        raise ValueError('baseline lacks original or helper outcomes')
    complete = complete_functions(list(before.values()), graph)
    for row in before.values():
        row['closure_complete'] = row['function'] in complete
    output = []
    for option in 'ABC':
        directory = Path(config['options'][option])
        saved = finished[option]
        after = rows([directory/'outcomes.jsonl.gz'])
        observed = compare(before, after, originals, option)
        for actual in observed[:2]:
            expected = next(r for r in saved['summaries'] if r['scope'] == actual['scope'])
            for report_key, saved_key in [('functions', 'functions'), ('before_compiled', 'before_compiled'),
                    ('compiled', 'compiled'), ('own_before', 'before_own_admitted'),
                    ('own_after', 'own_admitted'), ('own_gains', 'own_gains'), ('own_losses', 'own_losses'),
                    ('closure_before', 'before_closure'), ('closure_after', 'closure')]:
                if actual[report_key] != expected[saved_key]:
                    raise ValueError(option+': summary differs from named rows: '+report_key)
        output.extend(observed)
    # D is report-only: its committed input-equality table covers every
    # baseline compiled body, so the identical inputs reuse baseline verdicts.
    equal = {}
    for path in config['D_input_tables']:
        with Path(path).open() as stream:
            for row in csv.DictReader(stream):
                index = int(row['id'])
                if index in equal or row['same_verifier_input'] != 'True':
                    raise ValueError('D: duplicate or changed verifier input')
                equal[index] = row['function']
    compiled = {index: row['function'] for index, row in before.items() if row['compiled']}
    if equal != compiled:
        raise ValueError('D: identical-input report lacks a compiled body')
    output.extend(compare(before, before, originals, 'D'))
    gains = sorted({r['own_net_gain'] for r in output if r['scope'] == 'all'}, reverse=True)
    ranks = {gain: index+1 for index, gain in enumerate(gains)}
    totals = {r['option']: r for r in output if r['scope'] == 'all'}
    for row in output:
        row.update(gain_rank=ranks[totals[row['option']]['own_net_gain']],
                   default_enabled=False, final_tiers_recorded=False)
    frozen = read(Path(config['frozen']))
    names = {r['function'] for r in before.values()}
    if any(set(cohort)-names for cohort in frozen.values()):
        raise ValueError('frozen name absent from whole-image comparison')
    return sorted(output, key=lambda r: (r['gain_rank'], r['option'], r['scope'])), {
        label: len(cohort) for label, cohort in frozen.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--wait', action='store_true')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    while True:
        try:
            result, frozen = measure(config)
        except Pending as error:
            if not args.wait:
                parser.exit(2, 'pending: '+str(error)+'\n')
            print('pending:', error, flush=True)
            time.sleep(30)
        else:
            break
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out/'results.csv'
    temporary = args.out/'results.csv.tmp'
    with temporary.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(result)
    temporary.replace(target)
    print(json.dumps(dict(frozen_names_covered=frozen, options_ranked=4,
                         default_pipeline_changed=False, final_tiers_recorded=False)), flush=True)


if __name__ == '__main__':
    main()
