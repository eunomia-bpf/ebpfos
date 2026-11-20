"""Rank available A-D observations; unavailable outcomes remain unranked.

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
from tools.common import read_packed_json as read_json, write_csv_stream
from tools.common import json_lines


class Pending(RuntimeError):
    pass


def read(path):
    try:
        return read_json(path)
    except (FileNotFoundError, EOFError, json.JSONDecodeError) as error:
        raise Pending(str(path)) from error


def rows(paths):
    result = {}
    for path in paths:
        try:
            for row in json_lines(path):
                index = int(row['id'])
                result[index] = {key: row[key] for key in
                    ['id', 'function', 'compiled', 'admitted', 'closure_complete'] if key in row}
        except (FileNotFoundError, EOFError, json.JSONDecodeError) as error:
            raise Pending(str(path)) from error
    return result


def compare(before, after, originals, option):
    common = {index for index in before.keys() & after.keys()
              if before[index]['function'] == after[index]['function']}
    output = []
    for label, indices in [('originals', common & originals), ('helpers', common-originals),
                           ('all', common)]:
        def count(data, key):
            return sum(bool(data[index][key]) for index in indices)
        record = dict(option=option, scope=label, functions=len(indices), verifier_inputs_equal='',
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
    with gzip.open(source/'functions.tsv.gz', 'rt') as stream:
        graph = {row['function']: row for row in csv.DictReader(stream, delimiter='\t')}
    before = rows([source/'per-function.jsonl.gz', source/'auxiliary-functions.jsonl.gz'])
    original_rows = rows([source/'per-function.jsonl.gz'])
    originals = set(original_rows)
    complete = complete_functions(list(before.values()), graph)
    for row in before.values():
        row['closure_complete'] = row['function'] in complete
    output = []
    for option in 'ABC':
        directory = Path(config['options'][option])
        after = rows([directory/'outcomes.jsonl.gz'])
        observed = compare(before, after, originals, option)
        output.extend(observed)
    # D has no new load result. Equality is a recorded observation; changed
    # or incomplete input tables leave its after-values and rank unknown.
    inputs = []
    for path in config['D_input_tables']:
        with Path(path).open() as stream:
            inputs.extend(csv.DictReader(stream))
    equal = {int(row['id']): row['function'] for row in inputs}
    compiled = {index: row['function'] for index, row in before.items() if row['compiled']}
    same = equal == compiled and all(row['same_verifier_input'] == 'True' for row in inputs)
    for record in compare(before, before, originals, 'D'):
        record['verifier_inputs_equal'] = same
        if not same:
            for key in ('compiled','own_after','own_gains','own_losses','own_net_gain',
                        'closure_after','closure_gains','closure_losses','closure_net_gain'):
                record[key] = ''
        output.append(record)
    gains = sorted({r['own_net_gain'] for r in output
                    if r['scope'] == 'all' and isinstance(r['own_net_gain'], int)}, reverse=True)
    ranks = {gain: index+1 for index, gain in enumerate(gains)}
    totals = {r['option']: r for r in output if r['scope'] == 'all'}
    for row in output:
        row.update(gain_rank=ranks.get(totals[row['option']]['own_net_gain'], ''),
                   default_enabled=False, final_tiers_recorded=False)
    frozen = read(Path(config['frozen']))
    return sorted(output, key=lambda r: (r['gain_rank'] or float('inf'), r['option'], r['scope'])), {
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
        write_csv_stream(stream, result, list(result[0]))
    temporary.replace(target)
    print(json.dumps(dict(frozen_names_requested=frozen,
                         options_ranked=len({row['option'] for row in result if row['gain_rank'] != ''}),
                         default_pipeline_changed=False, final_tiers_recorded=False)), flush=True)
