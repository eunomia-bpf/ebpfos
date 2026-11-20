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


from scope_interval import read as json_gz


from scope_interval import rows as rows_gz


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
    observed = {row['function'] for row in originals}
    for label, selected in [('compiled', compiled), ('compiler_stopped', observed-compiled),
                            ('not_recorded', names-observed)]:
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
    result = [dict(row) for row in rows]
    positions = {row['function']: index for index,row in enumerate(result)}
    for pair in pairs:
        name = pair['function']
        before = result[positions[name]] if name in positions else dict(function=name)
        value = pair[option+'_compiled']
        after = dict(before, compiled=value == 'True', compiler_stage=pair[option+'_stage'],
                     pair_before_compiled=pair['before_compiled'], pair_compiled=value)
        for key in ('compiler_cause','compiler_diagnostic','input_ir_hash','instructions'):
            after.pop(key,None)
        after['compiler_message'] = ''
        if not after['compiled']:
            outcome = load_outcome(pair)
            after.update(compiled=outcome['compiled'],compiler_stage=outcome['stage'],
                         compiler_message=outcome.get('diagnostic',''))
            if not after['compiled']:
                after['compiler_cause'], after['compiler_diagnostic'] = compiler_cause(
                    after, after['compiler_message'])
        if name not in positions:
            positions[name] = len(result)
            result.append(after)
        else:
            result[positions[name]] = after
    return result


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
        paired_names = before.keys() & {row['function'] for row in measured}
        label = dict(option=option, post_A_D=False,
            scope='separate option compiler output; combined A-D admissions pending')
        classes.extend(dict(**label, **{k: v for k, v in row.items() if k != 'scope'})
                       for row in ranked)
        projections.extend(dict(**label, **{k: v for k, v in row.items() if k != 'scope'})
                           for row in projection)
        changes = defaultdict(list)
        for row in measured:
            name = row['function']
            if name not in names or name not in before:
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
                compiler_gains=len(selected & paired_names & (compiled-baseline_compiled)),
                compiler_losses=len(selected & paired_names & (baseline_compiled-compiled))))
        for cohort, selected in [('originals', names), ('helpers', helpers)]:
            counts.append(dict(**label, cohort=cohort, functions=len(selected),
                before_compiled=len(selected & baseline_compiled),
                after_compiled=len(selected & all_compiled),
                compiler_gains=len(selected & paired_names & (all_compiled-baseline_compiled)),
                compiler_losses=len(selected & paired_names & (baseline_compiled-all_compiled))))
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
    with gzip.open(config['write_types'], 'rt') as stream:
        coverage = writer_coverage(csv.DictReader(stream, delimiter='\t'))
    with gzip.open(config['loop_contracts'], 'rt') as stream:
        loops = {row['function']: row['E_candidate'] for row in map(json.loads, stream)}
    ranked, projection, compiled = summarize(rows, names, coverage, loops)
    policy = recipe_policy(json_gz(run/'identity.json.gz'))
    for row in ranked:
        row.update(recipe_policy=policy['recipe_policy'], post_A_D=False,
                   scope='completed original compilation only; admission pending')
    reference = (Path(config['baseline_compilation']) if config.get('baseline_compilation')
                 else Path(config['baseline'])/'per-function.jsonl.gz')
    before = {row['function']: row for row in rows_gz(reference)}
    previous = {name for name in names if name in before and before[name]['compiled']}
    paired_names = names & present & before.keys()
    delta = []
    for row in rows:
        name = row['function']
        if name in paired_names and ((name in compiled) != (name in previous)):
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
            compiler_gains=len(selected & paired_names & (compiled-previous)),
            compiler_losses=len(selected & paired_names & (previous-compiled)),
            absent=len(selected-names), scope='saved compiler results only; no binding replay'))
    counts = dict(originals=len(names), prepared_functions=len(rows),
        generated_helpers=len(present-names), compiled_originals=len(compiled),
        failed_originals=len((names & present)-compiled), unobserved_originals=len(names-present),
        checkpoint=checkpoint, failure_classes=len(ranked),
        source_E_candidates=sum(loops.get(name, False) for name in names),
        compiled_generated=sum(row['compiled'] for row in rows if row['function'] not in names),
        baseline=config['baseline'], compiler_gains=len(paired_names & (compiled-previous)),
        compiler_losses=len(paired_names & (previous-compiled)), post_A_D=False,
        whole_image_admission_measured=False, new_compiler_runs=0,
        new_verifier_runs=0, new_links=0, **policy)
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out/'failure-classes.csv', ranked, list(ranked[0]) if ranked else
          ['rank','failure_class','functions','source_E_candidates','source_written_type_functions',
           'source_unresolved_writer_functions','examples','recipe_policy','post_A_D','scope'])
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
