#!/usr/bin/env python3
"""Rank a completed compiler checkpoint separately from pending admission.

Original source names select the denominator; generated helpers stay separate.
E loop shapes and F written types are source inventories, never admission gains.
"""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path

from scope_failures import recipe_policy, writer_coverage, write


def json_gz(path):
    with gzip.open(path, 'rt') as stream:
        return json.load(stream)


def rows_gz(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]


def failure_class(row):
    # Compiler telemetry after the normalized cause (for example natural
    # spill-slot counts) must not split the same refusal by function name.
    cause = row.get('compiler_cause')
    return cause.splitlines()[0] if cause else row.get('compiler_stage') or 'unknown'


def summarize(rows, names, coverage, loops):
    originals = [row for row in rows if row['function'] in names]
    groups = defaultdict(list)
    for row in originals:
        if not row['compiled']:
            groups[failure_class(row)].append(row['function'])
    ranked = []
    for rank, (cause, functions) in enumerate(sorted(groups.items(),
            key=lambda item: (-len(item[1]), item[0])), 1):
        ranked.append(dict(rank=rank, failure_class=cause, functions=len(functions),
            source_E_candidates=sum(loops.get(name, False) for name in functions),
            source_written_type_functions=sum(coverage.get(name, {}).get('typed', False) for name in functions),
            source_unresolved_writer_functions=sum(coverage.get(name, {}).get('unresolved', False) for name in functions),
            examples=';'.join(functions[:3])))
    compiled = {row['function'] for row in originals if row['compiled']}
    projection = []
    for label, selected in [('compiled', compiled), ('compiler_stopped', names-compiled)]:
        projection.append(dict(compiler_state=label, functions=len(selected),
            source_E_candidates=sum(loops.get(name, False) for name in selected),
            source_written_type_functions=sum(coverage.get(name, {}).get('typed', False) for name in selected),
            source_unresolved_writer_functions=sum(coverage.get(name, {}).get('unresolved', False) for name in selected),
            scope='original source inventory joined to compiler output; no verifier gain'))
    return ranked, projection, compiled


def apply_compiler_pairs(rows, pairs, option, load_outcome):
    """Replace selected compiler outcomes; retain every unchanged function.

    Pair names belong to the producer's prepared inventory. Its numeric ID
    selects only that producer's saved outcome, never the original census.
    Failed-to-failed pairs need their new diagnostic too: fixing one compiler
    class can expose another without producing code yet.
    """
    from report import compiler_cause
    by_name = {row['function']: row for row in rows}
    selected = set()
    for pair in pairs:
        name = pair['function']
        if name not in by_name or name in selected:
            raise ValueError('compiler pair has an unknown or duplicate function: '+name)
        selected.add(name)
        before = by_name[name]
        if pair['before_compiled'] not in ('True', 'False') or (
                pair['before_compiled'] == 'True') != before['compiled']:
            raise ValueError('compiler pair before outcome differs from baseline: '+name)
        value = pair[option+'_compiled']
        if value not in ('True', 'False'):
            raise ValueError('invalid compiler pair verdict: '+name)
        after = dict(before, compiled=value == 'True',
                     compiler_stage=pair[option+'_stage'])
        after.pop('compiler_cause', None)
        after.pop('compiler_diagnostic', None)
        after.pop('input_ir_hash', None)
        after.pop('instructions', None)
        after['compiler_message'] = ''
        if not after['compiled']:
            outcome = load_outcome(pair)
            if outcome['compiled'] or outcome['stage'] != after['compiler_stage']:
                raise ValueError('saved compiler outcome differs from pair: '+name)
            after['compiler_message'] = outcome['diagnostic']
            # Cached pairs can omit the diagnostic while naming the exact
            # baseline input they reused. Empty text alone must not replace a
            # recorded cause with a bare stage, or borrow a different input's
            # earlier failure after a lowering exposes the next one.
            same_input = (outcome.get('reused_from') and before.get('input_ir_hash')
                          and outcome.get('input_SHA256') == before['input_ir_hash']
                          and after['compiler_stage'] == before['compiler_stage'])
            if not outcome['diagnostic'] and same_input:
                for field in ('compiler_message', 'compiler_cause', 'compiler_diagnostic'):
                    if field in before:
                        after[field] = before[field]
            else:
                after['compiler_cause'], after['compiler_diagnostic'] = compiler_cause(
                    after, outcome['diagnostic'])
        by_name[name] = after
    return [by_name[row['function']] for row in rows]


def variant_reports(specifications, rows, names, coverage, loops, cohorts, out):
    classes, projections, frozen, counts, transitions = [], [], [], [], []
    baseline_compiled = {row['function'] for row in rows if row['compiled']}
    before = {row['function']: row for row in rows}
    helpers = {row['function'] for row in rows} - names
    for option, specification in specifications.items():
        if specification.get('unchanged'):
            measured = rows
        else:
            with Path(specification['pairs']).open() as stream:
                pairs = list(csv.DictReader(stream))
            directory = Path(specification['outcomes'])
            measured = apply_compiler_pairs(rows, pairs, option,
                lambda pair: json_gz(directory/(pair['id']+'.json.gz')))
        ranked, projection, compiled = summarize(measured, names, coverage, loops)
        label = dict(option=option, post_A_D=False,
            scope='separate option compiler output; combined A-D admissions pending')
        classes.extend(dict(**label, **{k: v for k, v in row.items() if k != 'scope'})
                       for row in ranked)
        projections.extend(dict(**label, **{k: v for k, v in row.items() if k != 'scope'})
                           for row in projection)
        changes = defaultdict(list)
        for row in measured:
            name = row['function']
            if name not in names:
                continue
            previous = before[name]
            first = 'compiled' if previous['compiled'] else failure_class(previous)
            last = 'compiled' if row['compiled'] else failure_class(row)
            if first != last:
                changes[(first, last)].append(name)
        for (first, last), functions in sorted(changes.items(),
                key=lambda item: (-len(item[1]), item[0])):
            transitions.append(dict(**label, before_class=first, after_class=last,
                functions=len(functions),
                source_E_candidates=sum(loops.get(name, False) for name in functions),
                source_written_type_functions=sum(coverage.get(name, {}).get('typed', False)
                                                  for name in functions),
                examples=';'.join(functions[:3])))
        all_compiled = {row['function'] for row in measured if row['compiled']}
        for cohort, selected in cohorts.items():
            selected = set(selected)
            frozen.append(dict(**label, cohort=cohort, names=len(selected),
                present=len(selected & names),
                before_compiled=len(selected & baseline_compiled),
                after_compiled=len(selected & compiled),
                compiler_gains=len(selected & (compiled-baseline_compiled)),
                compiler_losses=len(selected & (baseline_compiled-compiled))))
        for cohort, selected in [('originals', names), ('helpers', helpers)]:
            counts.append(dict(**label, cohort=cohort, functions=len(selected),
                before_compiled=len(selected & baseline_compiled),
                after_compiled=len(selected & all_compiled),
                compiler_gains=len(selected & (all_compiled-baseline_compiled)),
                compiler_losses=len(selected & (baseline_compiled-all_compiled))))
    for filename, table in [('variant-failure-classes.csv', classes),
                            ('variant-source-projection.csv', projections),
                            ('variant-frozen.csv', frozen),
                            ('variant-counts.csv', counts),
                            ('variant-class-transitions.csv', transitions)]:
        if not table:
            continue
        write(out/filename, table, list(table[0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text()); run = Path(config['census'])
    rows = rows_gz(run/'compilation-only.jsonl.gz')
    checkpoint = json_gz(run/'compiler-checkpoint.json.gz')
    with gzip.open(config['originals'], 'rt') as stream:
        names = {row['function'] for row in csv.DictReader(stream, delimiter='\t')}
    present = {row['function'] for row in rows}
    if (len(names) != checkpoint['original_denominator'] or not names <= present
            or len(rows) != checkpoint['inventory'] or len(present) != len(rows)):
        raise ValueError('compiler checkpoint does not cover its original and prepared inventories')
    with gzip.open(config['write_types'], 'rt') as stream:
        coverage = writer_coverage(csv.DictReader(stream, delimiter='\t'))
    with gzip.open(config['loop_contracts'], 'rt') as stream:
        loops = {row['function']: row['E_candidate'] for row in map(json.loads, stream)}
    ranked, projection, compiled = summarize(rows, names, coverage, loops)
    if len(compiled) != checkpoint['compiled_originals']:
        raise ValueError('original compiler count differs from checkpoint')
    policy = recipe_policy(json_gz(run/'identity.json.gz'))
    for row in ranked:
        row.update(recipe_policy=policy['recipe_policy'], post_A_D=False,
                   scope='completed original compilation only; admission pending')
    reference = (Path(config['baseline_compilation']) if config.get('baseline_compilation')
                 else Path(config['baseline'])/'per-function.jsonl.gz')
    before = {row['function']: row for row in rows_gz(reference)}
    previous = {name for name in names if name in before and before[name]['compiled']}
    delta = []
    for row in rows:
        name = row['function']
        if name in names and ((name in compiled) != (name in previous)):
            delta.append(dict(function=name, before_compiled=name in previous,
                after_compiled=name in compiled, compiler_stage=row['compiler_stage'],
                failure_class='' if row['compiled'] else failure_class(row),
                extracted_input_unchanged=row.get('input_ir_hash') == before.get(name, {}).get('input_ir_hash'),
                diagnostic=row.get('compiler_message', ''),
                scope='compiler output comparison; recipe changed; no causal rule or admission gain'))
    frozen = []
    for cohort, selected in json.loads(Path(config['names']).read_text()).items():
        selected = set(selected)
        frozen.append(dict(cohort=cohort, names=len(selected), present=len(selected & names),
            before_compiled=len(selected & previous), after_compiled=len(selected & compiled),
            compiler_gains=len(selected & (compiled-previous)),
            compiler_losses=len(selected & (previous-compiled)),
            absent=len(selected-names), scope='saved compiler results only; no binding replay'))
    counts = dict(originals=len(names), prepared_functions=len(rows),
        generated_helpers=len(present-names), compiled_originals=len(compiled),
        failed_originals=len(names-compiled), failure_classes=len(ranked),
        source_E_candidates=sum(loops.get(name, False) for name in names),
        compiled_generated=sum(row['compiled'] for row in rows if row['function'] not in names),
        baseline=config['baseline'], compiler_gains=len(compiled-previous),
        compiler_losses=len(previous-compiled), post_A_D=False,
        whole_image_admission_measured=False, new_compiler_runs=0,
        new_verifier_runs=0, new_links=0, **policy)
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out/'failure-classes.csv', ranked, list(ranked[0]))
    write(args.out/'source-projection.csv', projection, list(projection[0]))
    write(args.out/'frozen.csv', frozen, list(frozen[0]))
    write(args.out/'compiler-transitions.csv', delta, ['function', 'before_compiled',
        'after_compiled', 'compiler_stage', 'failure_class',
        'extracted_input_unchanged', 'diagnostic', 'scope'])
    (args.out/'counts.json').write_text(json.dumps(counts, indent=2)+'\n')
    if config.get('compiler_variants'):
        variant_reports(config['compiler_variants'], rows, names, coverage, loops,
                        json.loads(Path(config['names']).read_text()), args.out)
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
