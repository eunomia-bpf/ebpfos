"""Snapshot finished, separate scope cohorts without assigning whole-image gains.

The config lists immutable prior rows and completed additions explicitly. Before
joins include actual compiler and preparation failures; an absent load remains pending. This
reader changes no compiler input, verifier outcome, option or function tier.
"""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

from scope_failures import rank, writer_coverage
from verifier_diagnostics import classify


def records(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]


def write(path, rows, fields=None):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fields or list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def admitted(row, scope):
    key = 'own_body_verdict' if scope == 'own' else 'load_verification'
    return row.get(key, row.get('verification') if scope == 'load' else None) == 'admitted'


def delta(rows, before):
    known = [row for row in rows if row['function'] in before]
    result = dict(selected=len(rows), known_before=len(known),
        known_compiler_stops=sum(not before[r['function']]['compiled'] for r in known),
        known_preparation_stops=sum(before[r['function']].get('verification') ==
            'dependency_not_compiled' for r in known),
        pending_before=len(rows)-len(known))
    for scope in ['own', 'load']:
        result[scope+'_gain'] = sum(admitted(r, scope) and not admitted(before[r['function']], scope) for r in known)
        result[scope+'_loss'] = sum(not admitted(r, scope) and admitted(before[r['function']], scope) for r in known)
    return result


def before_rows(compiler, preparation, loads):
    """Keep observed preparation refusals, superseded by later actual loads."""
    result = {name: dict(row) for name, row in compiler.items()}
    if any(row['compiled'] for row in result.values()):
        raise ValueError('compiler-before contains successful rows')
    for receipt in preparation:
        name = receipt['function']
        if name in result:
            raise ValueError('preparation refusal overlaps compiler failure: '+name)
        # Decode an archived host-refusal receipt. This historical reader
        # neither decides admission nor schedules a program load.
        row = dict(receipt, compiled=True, verification='dependency_not_compiled',
                   own_body_verdict='not_checked', dependency_status='dependency not compiled',
                   verifier_class='uncompiled_callee', verifier_message='',
                   stock_verifier_attempted=False, emitted_uncompiled_callees=receipt['callees'])
        result[name] = row
    for row in loads:
        name = row['function']
        if name in compiler:
            raise ValueError('compiler failures overlap completed baseline loads')
        result[name] = row
    return result


def extend(prior, additions):
    result = {r['function']: dict(r) for r in prior}
    if len(result) != len(prior): raise ValueError('duplicate prior function')
    indices = {int(r['id']) for r in prior}
    for row in additions:
        name = row['function']
        if name in result or int(row['id']) in indices:
            raise ValueError('overlapping completed addition: '+name)
        result[name] = dict(row); indices.add(int(row['id']))
    return list(result.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'raw', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    raw, out = args.raw, args.out
    raw.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    frozen = json.loads(Path(config['frozen_names']).read_text())
    with gzip.open(config['source_names'], 'rt') as stream:
        originals = {line.split('\t')[0] for line in stream if '\t' in line}
    with gzip.open(config['write_types'], 'rt') as stream:
        coverage = writer_coverage(csv.DictReader(stream, delimiter='\t'))
    loops = {r['function']: r['E_candidate'] for r in records(config['loops'])}
    cohorts = {}; totals = []; failures = []; observed = []; batches = []; labels = Counter()
    for cohort, source in config['cohorts'].items():
        additions = []
        for path in source['additions']:
            rows = records(path)
            if cohort != 'WK':
                with gzip.open(Path(path).with_name('summary.json.gz'), 'rt') as stream:
                    summary = json.load(stream)
                if len(rows) != summary.get('programs', summary.get('completed_programs')):
                    raise ValueError('unfinished finite batch: '+path)
            batches.append(dict(cohort=cohort, path=path, records=len(rows)))
            additions.extend(rows)
        rows = extend(records(source['prior']), additions)
        # Only expand the formerly unspecified diagnostic family. Preserve all
        # admission, root-proof, message and instruction fields verbatim.
        for row in rows:
            for prefix in ['', 'load_']:
                key = prefix+'verifier_class'
                if row.get(key) == 'other':
                    revised = classify(row.get(prefix+'verifier_message', ''))
                    if revised != 'other':
                        row[key] = revised; labels[cohort, key, revised] += 1
        cohorts[cohort] = rows
        (raw/(cohort+'-rows.jsonl.gz')).write_bytes(gzip.compress(
            ''.join(json.dumps(r)+'\n' for r in rows).encode(), mtime=0))
        ranked, candidates, counts = rank(rows, coverage, loops)
        failures.extend(dict(cohort=cohort, **r, whole_image=False, post_A_D=False) for r in ranked)
        observed.extend(dict(cohort=cohort, **r) for r in candidates)
        counts.update(cohort=cohort, whole_image=False, post_A_D=False)
        for label, names in [('canonical_originals', originals), ('added_units', {r['function'] for r in rows}-originals)]:
            subset = [r for r in rows if r['function'] in names]
            counts.update({label: len(subset), label+'_own_admitted': sum(admitted(r, 'own') for r in subset),
                           label+'_complete_loads': sum(admitted(r, 'load') for r in subset)})
        totals.append(counts)
    with gzip.open(config['compiler_before'], 'rt') as stream:
        compiler = json.load(stream)
    preparation = []
    if config.get('before_preparation'):
        with gzip.open(config['before_preparation'], 'rt') as stream:
            preparation = json.load(stream)['rows']
    before = before_rows(compiler, preparation, cohorts['WK'])
    deltas = []; subsets = []; changes = []
    for option in ['A', 'B', 'C']:
        rows = cohorts[option]
        deltas.append(dict(option=option, **delta(rows, before), whole_image=False, causal_rule_attribution=False))
        for label, names in frozen.items():
            subsets.append(dict(option=option, list=label, list_names=len(names),
                **delta([r for r in rows if r['function'] in names], before),
                whole_frozen_replay=False, in_place_binding=False))
        for row in rows:
            old = before.get(row['function'])
            if old is not None and any(admitted(row, s) != admitted(old, s) for s in ['own', 'load']):
                changes.append(dict(option=option, function=row['function'],
                    before_verification=old.get('verification', ''),
                    before_own_verdict=old.get('own_body_verdict', 'not_checked'),
                    before_verifier_attempted=old.get('stock_verifier_attempted', False),
                    before_own=admitted(old, 'own'), after_own=admitted(row, 'own'),
                    before_load=admitted(old, 'load'), after_load=admitted(row, 'load')))
    with Path(config['compiler_classes']).open() as stream:
        for row in csv.DictReader(stream):
            failures.insert(0, dict(cohort=row['option'], scope='compiler', rank=int(row['rank']), stage='compiler',
                failure_class=row['failure_class'], functions=int(row['functions']),
                written_type_functions=row['source_written_type_functions'],
                unresolved_writer_functions=row['source_unresolved_writer_functions'],
                protocol_candidate_functions=row['source_E_candidates'], examples=row['examples'],
                whole_image=False, post_A_D=False))
    failures.sort(key=lambda r: (r['cohort'], r['scope'], r['rank']))
    for leaf, rows in [('results', totals), ('failure-classes', failures), ('observed-options', observed),
                       ('option-deltas', deltas), ('frozen-subsets', subsets), ('changed-outcomes', changes),
                       ('new-batches', batches)]:
        write(out/(leaf+'.csv'), rows)
    write(out/'diagnostic-labels.csv', [dict(cohort=k[0], field=k[1], failure_class=k[2], fields=v)
          for k,v in sorted(labels.items())] or [dict(cohort='', field='', failure_class='', fields=0)])
    print(json.dumps(dict(totals=totals, deltas=deltas, added_records=len(batches))), flush=True)
