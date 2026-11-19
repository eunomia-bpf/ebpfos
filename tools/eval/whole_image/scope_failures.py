"""Rank saved whole-image first failures; never infer an option's gain.

Reads saved census rows or explicitly selected load outcomes. An entry/closure failure and an
own-body failure remain separate. Earlier stops censor later loop and write
checks, so observed E/F candidates are not estimates of all affected bodies.
Selected outcomes always have whole_image=false and cannot supply post_A_D.
include_helpers reads the complete prepared inventory and reports originals,
compiler helpers and their combined failure ranking separately.
"""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
CHECK_PASSES = {'ebpfos-checked-null-uses', 'ebpfos-checked-loop-backedges',
                'ebpfos-checked-global-words', 'ebpfos-checked-percpu-arrays'}
from retention import RawDirectory


def recipe_policy(identity):
    stages = identity.get('lowering_stages')
    if not isinstance(stages, list):
        return dict(recipe_policy='unrecorded', retired_check_passes=[],
                    direct_recipe_recorded=False)
    pipelines = [stage[2] for stage in stages if isinstance(stage, (list, tuple))
                 and len(stage) == 3 and isinstance(stage[2], str)]
    tokens = set(re.findall(r'[A-Za-z0-9_.-]+', ','.join(pipelines)))
    inserted = sorted(tokens & CHECK_PASSES)
    direct = not inserted and any('ebpfos-check-scope<>' in pipeline for pipeline in pipelines)
    policy = ('inserted checks recorded' if inserted else
              'direct recipe recorded' if direct else 'internal check scope unrecorded')
    return dict(recipe_policy=policy, retired_check_passes=inserted,
                direct_recipe_recorded=direct)


def observed_option(message):
    if re.search(r'pointer store: field authority missing\b', message):
        return 'F'
    if re.search(r'infinite loop|back-edge|loop is not bounded', message, re.I):
        return 'E'
    return ''


def writer_coverage(rows):
    result = defaultdict(lambda: dict(typed=False, unresolved=False))
    for row in rows:
        if row['btf_id'] != '0':
            result[row['function']]['typed'] = True
        elif row['source'] == 'unresolved':
            result[row['function']]['unresolved'] = True
    return result


def preparation_stops(run, rows, lowering_stages):
    """Read terminal host commands separately from body or load verdicts."""
    stages = list(dict.fromkeys(['compiled-dependencies', 'source', 'driver',
        *[stage[0] for stage in lowering_stages], 'codegen']))
    stops = {}
    with RawDirectory(run/'link') as saved:
        for row in rows:
            if not row['compiled'] or row.get('rc') is not None:
                continue
            last = None
            for stage in stages:
                data = saved.read(str(row['id'])+'/'+stage+'.gz')
                if data is None:
                    continue
                header, _, text = gzip.decompress(data).partition(b'\n')
                command = json.loads(header)
                last = stage, command, text
            if last is None:
                continue
            stage, command, text = last
            code = command['rc']
            if code == -9 or (code == 124 and b'BATCH_TIMEOUT' in text):
                stops[int(row['id'])] = dict(id=int(row['id']), function=row['function'],
                    command_stage=stage, return_code=code,
                    failure_class='host_killed' if code == -9 else 'host_timeout',
                    own_body_verdict=row.get('own_body_verdict', 'not_checked'),
                    command_is_verifier_rejection=False)
    return stops


def rank(rows, coverage=None, loops=None):
    counts = Counter()
    typed = Counter()
    unresolved = Counter()
    protocol = Counter()
    examples = defaultdict(list)
    candidates = []
    totals = Counter()
    for row in rows:
        totals['functions'] += 1
        totals['compiled'] += bool(row['compiled'])
        for scope in ('own', 'load'):
            if scope == 'own':
                admitted = row.get('own_body_verdict') == 'admitted'
            elif 'rc' in row:
                admitted = row['rc'] == 0
            else:
                admitted = row.get('load_verification', row.get('verification')) == 'admitted'
            if admitted:
                totals[scope + '_admitted'] += 1
                continue
            if not row['compiled']:
                stage = 'compiler'
                category = row.get('compiler_stage') or 'unknown'
                message = row.get('compiler_message', '')
            elif row.get('host_preparation_stop') and row.get('rc') is None and (
                    scope == 'load' or row.get('own_body_verdict') != 'rejected'):
                stage = 'host preparation'
                category = row['host_preparation_stop']['failure_class']
                message = ''
            elif scope == 'load' and 'rc' in row and row['rc'] is None and \
                    not row.get('load_verification') and row.get('verification') == 'admitted':
                stage = 'root load not recorded'
                category = 'independent_body_proof'
                message = ''
            elif scope == 'own' and row.get('own_body_verdict') != 'rejected':
                stage = 'body not checked'
                category = row.get('verifier_class') or row.get('verification') or 'unknown'
                message = row.get('verifier_message', '')
            else:
                stage = 'verifier or load preparation'
                prefix = 'load_' if scope == 'load' else ''
                category = row.get(prefix + 'verifier_class') or row.get('verifier_class') or row.get('verification') or 'unknown'
                message = row.get(prefix + 'verifier_message', row.get('verifier_message', ''))
            key = (scope, stage, category)
            counts[key] += 1
            if coverage is not None:
                writers = coverage.get(row['function'], {})
                typed[key] += writers.get('typed', False)
                unresolved[key] += writers.get('unresolved', False)
            if loops is not None:
                protocol[key] += loops.get(row['function'], False)
            if len(examples[key]) < 3:
                examples[key].append(row['function'])
            option = observed_option(message)
            # Entry and callee failures can copy their message into the own
            # row even when this body was never checked. They establish an
            # observed load stop only, not an own-body option requirement.
            if option and (scope == 'load' or row.get('own_body_verdict') == 'rejected'):
                candidates.append(dict(function=row['function'], scope=scope,
                    option=option, stage=stage, failure_class=category, message=message))
    ranked = []
    for scope in ('own', 'load'):
        selected = sorted((key for key in counts if key[0] == scope),
                          key=lambda key: (-counts[key], key[1:]))
        for position, key in enumerate(selected, 1):
            ranked.append(dict(scope=scope, rank=position, stage=key[1],
                failure_class=key[2], functions=counts[key],
                written_type_functions=typed[key] if coverage is not None else '',
                unresolved_writer_functions=unresolved[key] if coverage is not None else '',
                protocol_candidate_functions=protocol[key] if loops is not None else '',
                examples=';'.join(examples[key])))
    return ranked, candidates, dict(totals)


def write(path, rows, fields=None):
    with path.open('w') as stream:
        fields = list(rows[0]) if fields is None else fields
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def census_rows(run, include_helpers=False):
    """Read only diagnostic fields; transitive closure lists are not needed."""
    keys = {'id', 'function', 'compiled', 'compiler_stage', 'compiler_message', 'rc',
            'own_body_verdict', 'verification', 'verifier_class', 'verifier_message',
            'load_verification', 'load_verifier_class', 'load_verifier_message'}
    def read(path):
        with gzip.open(path, 'rt') as stream:
            result = []
            for line in stream:
                row = json.loads(line)
                value = {key: item for key, item in row.items() if key in keys}
                # A source-wide body proof can exist without a root load;
                # its verification label is not a successful load return.
                value['rc'] = row.get('rc')
                result.append(value)
            return result
    originals = read(run/'per-function.jsonl.gz')
    rows = originals + read(run/'auxiliary-functions.jsonl.gz') if include_helpers else originals
    with gzip.open(run/'summary.json.gz', 'rt') as stream:
        summary = json.load(stream)
    if summary.get('diagnostic') or len(originals) != summary['denominator'] or summary['measured'] != len(originals):
        raise ValueError('census is incomplete; use its existing partial report')
    if include_helpers:
        with gzip.open(run/'functions.tsv.gz', 'rt') as stream:
            inventory = {row['function'] for row in csv.DictReader(stream, delimiter='\t')}
        names = [row['function'] for row in rows]
        if len(set(names)) != len(names) or set(names) != inventory:
            raise ValueError('census lacks original or helper outcomes')
    return rows, {row['function'] for row in originals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    selected = config.get('outcomes')
    run = Path(selected).parent if selected else Path(config['census'])
    include_helpers = bool(config.get('include_helpers'))
    if selected:
        if include_helpers:
            parser.error('include_helpers requires a completed census')
        with gzip.open(Path(selected), 'rt') as stream:
            rows = [json.loads(line) for line in stream]
    else:
        rows, originals = census_rows(run, include_helpers)
    stops = {}
    if config.get('preparation_commands'):
        if selected:
            parser.error('preparation_commands requires a completed census')
        with gzip.open(run/'identity.json.gz', 'rt') as stream:
            stages = json.load(stream).get('lowering_stages', [])
        stops = preparation_stops(run, rows, stages)
        for row in rows:
            if int(row['id']) in stops:
                row['host_preparation_stop'] = stops[int(row['id'])]
    coverage = None
    if config.get('write_types'):
        path = Path(config['write_types'])
        opener = gzip.open if path.suffix == '.gz' else open
        with opener(path, 'rt') as stream:
            coverage = writer_coverage(csv.DictReader(stream, delimiter='\t'))
    loops = None
    if config.get('loop_contracts'):
        path = Path(config['loop_contracts'])
        opener = gzip.open if path.suffix == '.gz' else open
        with opener(path, 'rt') as stream:
            loops = {row['function']: row['E_candidate'] for row in map(json.loads, stream)}
    ranked, candidates, totals = rank(rows, coverage, loops)
    # Selected load controls are useful feedback but never a whole-image
    # table. Census input still requires the complete recorded denominator.
    whole_image = not selected
    identity = run / 'identity.json.gz'
    policy = recipe_policy({})
    if identity.exists():
        with gzip.open(identity, 'rt') as stream:
            policy = recipe_policy(json.load(stream))
    post_A_D = whole_image and config['applied_options'] == 'ABCD' and policy['direct_recipe_recorded']
    for row in ranked:
        row.update(recipe_policy=policy['recipe_policy'], post_A_D=post_A_D,
                   whole_image=whole_image)
    args.out.mkdir(parents=True, exist_ok=True)
    if config.get('preparation_commands'):
        write(args.out/'host-preparation.csv', list(stops.values()),
              ['id', 'function', 'command_stage', 'return_code', 'failure_class',
               'own_body_verdict', 'command_is_verifier_rejection'])
    unit_counts = []
    if include_helpers:
        ranked = []
        for unit_scope, subset in [('originals', [row for row in rows if row['function'] in originals]),
                                   ('helpers', [row for row in rows if row['function'] not in originals]),
                                   ('all', rows)]:
            classes, _, counts = rank(subset, coverage, loops)
            ranked.extend(dict(unit_scope=unit_scope, **row, recipe_policy=policy['recipe_policy'],
                               post_A_D=post_A_D, whole_image=True) for row in classes)
            unit_counts.append(dict(unit_scope=unit_scope, **{key: counts.get(key, 0) for key in
                ['functions', 'compiled', 'own_admitted', 'load_admitted']}))
        write(args.out/'unit-counts.csv', unit_counts,
              ['unit_scope', 'functions', 'compiled', 'own_admitted', 'load_admitted'])
    write(args.out / 'failure-classes.csv', ranked,
          (['unit_scope'] if include_helpers else []) + ['scope', 'rank', 'stage', 'failure_class', 'functions',
           'written_type_functions', 'unresolved_writer_functions',
           'protocol_candidate_functions', 'recipe_policy', 'post_A_D', 'whole_image', 'examples'])
    write(args.out / 'observed-options.csv', candidates,
          ['function', 'scope', 'option', 'stage', 'failure_class', 'message'])
    totals.update(applied_options=config['applied_options'], census=str(run),
                  include_helpers=include_helpers,
                  whole_image=whole_image, selected_outcomes=selected,
                  post_A_D=post_A_D,
                  post_A_D_requested=config['applied_options'] == 'ABCD',
                  **policy,
                  source_written_types_measured=coverage is not None,
                  source_loop_candidates_measured=loops is not None,
                  new_verifier_runs=0, new_links=0)
    if config.get('preparation_commands'):
        totals.update(host_preparation_stops=len(stops),
            host_killed=sum(row['return_code'] == -9 for row in stops.values()),
            host_timeouts=sum(row['return_code'] == 124 for row in stops.values()))
    (args.out / 'counts.json').write_text(json.dumps(totals, indent=2) + '\n')
    print(json.dumps(totals))
