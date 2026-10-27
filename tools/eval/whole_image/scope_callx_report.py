"""Report the complete indirect-call class and retained compiler controls."""
import argparse
import csv
import gzip
import json
from collections import Counter
from pathlib import Path


def write_csv(path, rows):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    if path.stat().st_size > 1024 * 1024:
        raise ValueError('split the CSV: ' + str(path))


def tier(record):
    preparation = record.get('preparation_scope_record', {})
    options = set(preparation.get('verifier_scope_options') or [])
    options.update((preparation.get('scope_argument_contracts') or {}).get('options') or [])
    if record.get('D_candidate'):
        options.add('D')
    return '+'.join(sorted(options)) or 'unrecorded'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    source = Path(config['source'])
    with gzip.open(source/'compilation-only.jsonl.gz', 'rt') as stream:
        current = {row['function']: row for line in stream if (row := json.loads(line))}
    with gzip.open(source/'scope/context-records.jsonl.gz', 'rt') as stream:
        retained_scope = {row['function']: row for line in stream if (row := json.loads(line))}
    records = json.loads((Path(config['class_raw'])/'compilation.json').read_text())
    before = {r['function']: r for r in records if r['mode'] == 'before'}
    after = {r['function']: r for r in records if r['mode'] == 'after'}
    selected = json.loads(Path(config['selection']).read_text())
    names = {r['function'] for r in selected}
    if set(before) != names or set(after) != names or len(records) != 2 * len(names):
        raise ValueError('the class experiment is incomplete')
    class_scope = {r['function']: r for line in Path(config['class_scope']).read_text().splitlines()
                   if (r := json.loads(line))}
    if set(class_scope) != {n for n in names if after[n]['compiled']}:
        raise ValueError('scope readback is incomplete')
    functions = []
    for name in sorted(names):
        a, b, old = before[name], after[name], current[name]
        functions.append(dict(function=name, source_id=b['source_id'],
                              before_compiled=a['compiled'], after_compiled=b['compiled'],
                              before_stage=a['stage'], after_stage=b['stage'],
                              saved_current_compiled=old['compiled'], saved_current_stage=old['compiler_stage'],
                              observed_tier=tier(class_scope[name]) if b['compiled'] else 'uncompiled',
                              tier_complete=False, verifier_admission='not_run'))
    write_csv(out/'functions.csv', functions)
    cohorts = json.loads(Path(config['frozen']).read_text())
    frozen_rows = []
    for label, cohort in cohorts.items():
        affected = names & set(cohort)
        frozen_rows.append(dict(cohort=label, names=len(cohort), affected_names=len(affected),
                                class_before=sum(before[n]['compiled'] for n in affected),
                                class_after=sum(after[n]['compiled'] for n in affected),
                                saved_current_compiled=sum(current[n]['compiled'] for n in affected),
                                losses_vs_saved_current=sum(current[n]['compiled'] and not after[n]['compiled']
                                                            for n in affected)))
    write_csv(out/'class-frozen.csv', frozen_rows)
    failures = Counter(r['stage'] for r in after.values() if not r['compiled'])
    write_csv(out/'failure-classes.csv', [dict(rank=i+1, stage=s, functions=n)
                                         for i, (s, n) in enumerate(failures.most_common())])
    summaries = [dict(step='C_class', names=len(names), compiled_before=sum(r['compiled'] for r in before.values()),
                      compiled_after=sum(r['compiled'] for r in after.values()),
                      gains=sum(not before[n]['compiled'] and after[n]['compiled'] for n in names),
                      losses=sum(before[n]['compiled'] and not after[n]['compiled'] for n in names)),
                 dict(step='C_class_vs_saved_current', names=len(names),
                      compiled_before=sum(current[n]['compiled'] for n in names),
                      compiled_after=sum(after[n]['compiled'] for n in names),
                      gains=sum(not current[n]['compiled'] and after[n]['compiled'] for n in names),
                      losses=sum(current[n]['compiled'] and not after[n]['compiled'] for n in names))]
    for label, key in [('all_retained', 'retained_raw'), ('new_backend_frozen', 'retained_new_backend_raw')]:
        raw = Path(config[key])
        rows = list(map(json.loads, (raw/'functions.jsonl').read_text().splitlines()))
        summaries.append(dict(step=label, names=len(rows), compiled_before=len(rows),
                              compiled_after=sum(r['compiled_after'] for r in rows), gains=0,
                              losses=sum(not r['compiled_after'] for r in rows)))
        write_csv(out/(label+'-frozen.csv'), json.loads((raw/'summary.json').read_text()))
        for part in range(0, len(rows), 1000):
            write_csv(out/f'{label}-functions-{part//1000+1:03d}.csv', [
                dict(function=r['function'], source_id=r['source_id'], compiled_before=True,
                     compiled_after=r['compiled_after'], ELF_equal=r['ELF_equal'],
                     preserved_calls=r['preserved_calls'],
                     observed_tier=tier(retained_scope.get(r['function'], {})), tier_complete=False,
                     verifier_admission='not_replayed') for r in rows[part:part+1000]])
    write_csv(out/'results.csv', summaries)
    write_csv(out/'tiers.csv', [dict(observed_tier=t, functions=n, complete=False)
                               for t, n in Counter(r['observed_tier'] for r in functions).most_common()])
    print(json.dumps(summaries))
