#!/usr/bin/env python3
"""Check finished scope comparisons against named stock body proofs.

Whole-image counts and changed-body raw evidence are separate. A successful
root load alone is never a body proof. This reader changes no verdict or tier.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile

from audit import saved_successes
import scope_interval as interval
from subprograms import configure_names, source_name


def proof_join(before, after):
    """Reconstruct the admission union, retaining original and helper names."""
    if before.keys() != after.keys() or any(
            row['function'] != before[index]['function'] for index, row in after.items()):
        raise ValueError('comparison changes the function inventory')
    compiled = {row['function'] for row in after.values() if row['compiled']}
    successes = {check['function'] for row in after.values()
                 for check in row.get('subprogram_verdicts', ())
                 if check['verdict'] == 'admitted'}
    admitted = {row['function'] for row in after.values() if row['admitted']}
    if admitted != successes & compiled:
        raise ValueError('admissions differ from the union of named body successes')
    changed = [dict(id=index, function=row['function'],
                    before_admitted=bool(before[index]['admitted']),
                    admitted=bool(row['admitted']), compiled=bool(row['compiled']),
                    verification=row['verification'], root_rc=row.get('rc'),
                    body_verdict=row.get('own_body_verdict', 'not_checked'))
               for index, row in sorted(after.items())
               if bool(row['admitted']) != bool(before[index]['admitted'])]
    return changed


def witnesses(after, changed, directory):
    """Keep own loads and the actual loads that prove newly admitted bodies."""
    required = set()
    for change in changed:
        row = after[change['id']]
        if row.get('rc') is not None:
            required.add(row['id'])
        evidence = row.get('own_body_evidence', {})
        if row['admitted'] and evidence.get('verdict') != 'admitted':
            raise ValueError('new body admission lacks its named load witness')
        if evidence.get('verdict') in {'admitted', 'rejected'}:
            required.add(evidence['load_id'])
    records = []
    for index in sorted(required):
        row = after[index]
        if row.get('rc') is None or not (directory/'load-objects'/f'{index}.o.gz').exists():
            raise ValueError('changed-body witness lacks its option load object: '+str(index))
        checks = [c for c in row.get('subprogram_verdicts', ()) if c['function'] == row['function']]
        if len(checks) > 1:
            raise ValueError('ambiguous own-body check in witness')
        records.append(dict(id=index, function=row['function'], rc=row['rc'],
                            own_body_verdict=checks[0]['verdict'] if checks else 'not_checked',
                            load_class=row.get('load_verifier_class')))
    return records


def check_raw_witnesses(option, needed, after, changes, raw):
    safe = {}
    rejected = {}
    for change in changes:
        row = after[change['id']]
        evidence = row.get('own_body_evidence', {})
        if not row['admitted'] and evidence.get('verdict') == 'rejected':
            rejected.setdefault(evidence['load_id'], []).append((row, evidence))
    for witness in needed:
        index = witness['id']
        with ZipFile(raw/'raw-readback'/option/(str(index)+'.zip')) as archive:
            measured = json.loads(archive.read('json'))
            text = archive.read('verifier').decode(errors='replace')
        safe[index] = saved_successes(measured, text, source_name)
        recorded = {c['function'] for c in after[index].get('subprogram_verdicts', ())
                    if c['verdict'] == 'admitted' and c['function'] is not None}
        if safe[index] != recorded:
            raise ValueError('raw named successes differ from saved witness: '+str(index))
        starts = list(re.finditer(r'^Validating (.*?)\(\) func#(\d+)\.\.\.$', text, re.M))
        for target, evidence in rejected.get(index, ()):
            if (not starts or source_name(starts[-1][1]) != target['function'] or
                    int(starts[-1][2]) != evidence['subprogram']):
                raise ValueError('rejected body differs from last raw body check')
            section = text[starts[-1].end():]
            if evidence.get('message') and evidence['message'] not in section:
                raise ValueError('saved body rejection missing from raw diagnostic')
    for change in changes:
        row = after[change['id']]
        if row['admitted'] and row['function'] not in safe[row['own_body_evidence']['load_id']]:
            raise ValueError('new body proof missing from its actual raw witness')
    return sum(len(names) for names in safe.values())


def audit_option(config, option, output, raw):
    directory = Path(config['options'][option])
    summary = interval.read(directory/'summary.json.gz')
    if summary.get('option') != option or not summary.get('whole_image_admission_gain_measured'):
        raise ValueError('option comparison is unfinished')
    source = Path(config['source'])
    identity = interval.read(directory/'identity.json.gz')
    if Path(identity['baseline']).resolve() != source.resolve():
        raise ValueError('option uses another baseline')
    original_rows = interval.rows(source/'per-function.jsonl.gz')
    originals = {row['function'] for row in original_rows}
    prior = original_rows + interval.rows(source/'auxiliary-functions.jsonl.gz')
    observed = interval.rows(directory/'outcomes.jsonl.gz')
    before = {int(row['id']): row for row in prior}
    after = {int(row['id']): row for row in observed}
    if len(before) != len(prior) or len(after) != len(observed):
        raise ValueError('duplicate function ID in comparison')
    changes = proof_join(before, after)
    for cohort in summary['summaries']:
        selected = [row for row in after.values()
                    if (row['function'] in originals) == (cohort['scope'] == 'originals')]
        subset = [row for row in changes
                  if (row['function'] in originals) == (cohort['scope'] == 'originals')]
        expected = dict(functions=len(selected), compiled=sum(row['compiled'] for row in selected),
                        own_admitted=sum(row['admitted'] for row in selected),
                        own_gains=sum(row['admitted'] for row in subset),
                        own_losses=sum(not row['admitted'] for row in subset))
        if any(cohort[key] != value for key, value in expected.items()):
            raise ValueError('named body results differ from completed summary')
    needed = witnesses(after, changes, directory)
    for row in needed:
        row['option'] = option
    proof_config = dict(options={option: dict(raw=str(directory))}, cache=config.get('cache', 'results/wk-cache'))
    checked, archives = interval.readback(proof_config, needed, raw)
    check_raw_witnesses(option, needed, after, changes, raw)
    frozen = interval.read(Path(config['frozen']))
    by_name = {row['function']: row for row in after.values()}
    old_name = {row['function']: row for row in before.values()}
    frozen_rows = []
    for label, names in frozen.items():
        if set(names)-by_name.keys():
            raise ValueError('frozen name absent from comparison')
        frozen_rows.append(dict(option=option, cohort=label, names=len(names),
            compiled=sum(by_name[n]['compiled'] for n in names),
            body_gains=sum(by_name[n]['admitted'] and not old_name[n]['admitted'] for n in names),
            body_losses=sum(old_name[n]['admitted'] and not by_name[n]['admitted'] for n in names),
            binding_replay=False))
    totals = dict(option=option, functions=len(after),
        original_functions=len(originals), helpers=len(after)-len(originals),
        compiled=sum(row['compiled'] for row in after.values()),
        body_admitted=sum(row['admitted'] for row in after.values()),
        body_gains=sum(row['admitted'] for row in changes),
        body_losses=sum(not row['admitted'] for row in changes),
        original_body_gains=sum(row['admitted'] and row['function'] in originals for row in changes),
        original_body_losses=sum(not row['admitted'] and row['function'] in originals for row in changes),
        changed_bodies=len(changes), witness_loads=len(checked), original_archives=archives,
        no_root_load_after=sum(row['root_rc'] is None for row in changes),
        whole_image_body_join_checked=True, recorded_body_witnesses_checked=True,
        new_compiler_calls=0, new_KVM_runs=0, defaults_changed=False, final_tiers_recorded=False)
    output.mkdir(parents=True, exist_ok=True)
    interval.table(output/'results.csv', [totals])
    interval.table(output/'frozen.csv', frozen_rows)
    for number in range(0, len(changes), 500):
        interval.table(output/f'changes-{number//500:02d}.csv', changes[number:number+500])
    interval.packed(raw/'changes.json.gz', changes)
    interval.packed(raw/'complete.json.gz', totals)
    (output/'config.json').write_text(json.dumps(dict(config, option=option, raw=str(raw)), indent=2)+'\n')
    for path in output.glob('*.csv'):
        if path.stat().st_size > 1_000_000:
            raise ValueError('CSV exceeds repository limit')
    (output/'analysis.md').write_text(
        f"Option {option}'s completed comparison contains {len(after):,} prepared functions, "
        f"including {len(originals):,} originals and {len(after)-len(originals):,} helpers. "
        f"The named body-success union reproduces {totals['body_admitted']:,} admissions, "
        f"with {totals['body_gains']:,} gains and {totals['body_losses']:,} losses "
        "([CSV](results.csv)). "
        f"All {len(checked):,} recorded loads needed by the changed bodies match their "
        f"original complete KVM archives across {archives:,} archives. "
        "New body admissions have explicit stock success messages in their actual witness "
        "loads; recorded rejections match the last body check and its saved diagnostic. "
        f"There are {totals['no_root_load_after']:,} changed bodies with no after root-load "
        "receipt; absence of a load is not a verifier rejection. "
        "[Frozen name counts](frozen.csv) include original and current lists without "
        "replaying entry bindings. "
        f"Raw readbacks remain under `{raw}`. This reader runs no compiler or guest, "
        "changes no default and records no final function tiers. Counts and named body "
        "proofs do not establish new in-place bindings or a fully proven tier.\n")
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'raw', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--wait', action='store_true')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    with gzip.open(Path(config['source'])/'function-debug-names.tsv.gz', 'rt') as stream:
        configure_names(list(csv.reader(stream, delimiter='\t')))
    pending = set('ABC')
    while pending:
        for option in sorted(pending):
            path = Path(config['options'][option])/'summary.json.gz'
            try:
                receipt = interval.read(path)
            except (OSError, EOFError, json.JSONDecodeError):
                continue
            if not receipt.get('whole_image_admission_gain_measured'):
                continue
            memory = subprocess.check_output(['free', '-g'], text=True)
            available = int(next(line for line in memory.splitlines()
                                 if line.startswith('Mem:')).split()[-1])
            if available < 6:
                print('waiting to read', option, ': available GB', available, flush=True)
                continue
            raw = args.raw/option
            raw.mkdir(parents=True, exist_ok=True)
            interval.packed(raw/'start-memory.json.gz', dict(free_g=memory, available_GB=available))
            try:
                result = audit_option(config, option, args.out/option, raw)
            except Exception as error:
                interval.packed(raw/'failure.json.gz', dict(error=repr(error)))
                raise
            print(json.dumps(result), flush=True)
            pending.remove(option)
        if pending:
            if not args.wait:
                parser.exit(2, 'unfinished comparisons: '+','.join(sorted(pending))+'\n')
            time.sleep(30)


if __name__ == '__main__':
    main()
