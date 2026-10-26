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
    before = {row['function']: row for row in rows_gz(Path(config['baseline'])/'per-function.jsonl.gz')}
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
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
