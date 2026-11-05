"""Measure source-contract retention across optional C and E preparation.

No compiler census, verifier, loading or publication. F's original source
types remain separate from permissions, and metadata presence is not a tier.
"""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
import argparse
from contextlib import ExitStack
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import time


def written(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt') as stream:
        return {(r['function'], r['btf_id']) for r in csv.DictReader(stream, delimiter='\t')
                if r['btf_id'] != '0'}




def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    work = Path(config['work']); work.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv, expected=0):
        argv = list(map(str, argv)); start = time.monotonic()
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, exit=result.returncode, seconds=time.monotonic()-start,
                             stdout=result.stdout, stderr=result.stderr))
        (out/'commands.json').write_text(json.dumps(commands, indent=2))
        if result.returncode != expected: raise RuntimeError(commands[-1])
        return result
    run = partial(run_logged, commands=commands, record_output=True, rc_key='exit', time_key='seconds', text=True, failure=lambda result, label, expected: RuntimeError(commands[-1]))

    source = config['source']; loops = config['loops']; C = config['C']; fields = config['fields']
    run([loops, '--input', source, '--original', source, '--mode', 'E', '--report', out / 'E.jsonl', '--output', work / 'E.bc', '--names', config['names'], '--frozen', out / 'E-frozen.csv'], record=out / 'commands.json', expected=0)
    for label, path in [('C', source), ('EC', work/'E.bc')]:
        run([C, path, config['source_btf'], work / (label + '.bc'), work / (label + '-native.bc'), out / (label + '.json'), config['image_btf']], record=out / 'commands.json', expected=0)
        run([loops, '--input', work / (label + '.bc'), '--mode', 'inventory', '--report', out / (label + '-loops.jsonl')], record=out / 'commands.json', expected=0)
    # Reordering lowering and source-contract selection must not transfer the
    # raw native module's progress assumption to a changed instruction module.
    run([loops, '--input', work / 'C.bc', '--original', source, '--mode', 'E', '--report', out / 'C-then-E.jsonl', '--output', work / 'C-then-E.bc'], record=out / 'commands.json', expected=0)
    refused = run([loops, '--input', work / 'EC.bc', '--original', source, '--mode', 'E', '--report', out / 'EC-repeat.jsonl', '--output', work / 'EC-repeat.bc'], record=out / 'commands.json', expected=3)
    if 'does not match native source' not in refused.stderr: raise RuntimeError('unexpected refusal')
    run([fields, '--input', work / 'EC.bc', '--btf', config['image_btf'], '--table', work / 'scalar.tsv', '--report', work / 'sites.tsv', '--load-table', work / 'fields.tsv', '--write-types', work / 'types.tsv'], record=out / 'commands.json', expected=0)

    def records(name):
        return {row['function']: row for row in map(json.loads, (out/name).read_text().splitlines())}
    E, EC, late = records('E.jsonl'), records('EC-loops.jsonl'), records('C-then-E.jsonl')
    if set(E) != set(EC) or set(E) != set(late): raise ValueError('original function cohort changed')
    before, after = written(Path(config['original_types'])), written(work/'types.tsv')
    names = json.loads(Path(config['names']).read_text())
    changes = json.load((out/'C.json').open()); combined = json.load((out/'EC.json').open())
    if changes != combined: raise ValueError('E metadata changed C selection or interface report')
    with ExitStack() as hash_inputs:
        comparison = dict(source_functions=len(E), C_changed_calls=combined['changed_calls'],
            C_native_entries=combined['native_entries'],
            E_before=sum(row['E_present'] for row in E.values()),
            E_after=sum(row['E_present'] for row in EC.values()),
            E_lost=sum(row['E_present'] and not EC[name]['E_present'] for name,row in E.items()),
            E_added=sum(row['E_present'] and not E[name]['E_present'] for name,row in EC.items()),
            E_after_C_declared=sum(row['E_declared'] for row in late.values()),
            source_type_pairs_before=len(before), source_type_pairs_after=len(after),
            source_type_pairs_lost=len(before-after), source_type_pairs_added=len(after-before),
            E_bitcode_matches_previous=hashlib.file_digest(hash_inputs.enter_context((work/'E.bc').open('rb')), 'sha256').hexdigest() == hashlib.file_digest(hash_inputs.enter_context((gzip.open if Path(config['previous_E']).suffix == '.gz' else open)(Path(config['previous_E']), 'rb')), 'sha256').hexdigest(),
            field_authority_matches_previous=hashlib.file_digest(hash_inputs.enter_context((work/'fields.tsv').open('rb')), 'sha256').hexdigest() == hashlib.file_digest(hash_inputs.enter_context((gzip.open if Path(config['original_fields']).suffix == '.gz' else open)(Path(config['original_fields']), 'rb')), 'sha256').hexdigest(),
            verifier_runs=0)
    (out/'comparison.json').write_text(json.dumps(comparison, indent=2))
    rows = []
    for cohort, selected in names.items():
        present = sum(name in EC for name in selected)
        selected = set(selected)
        rows.append(dict(cohort=cohort,names=len(selected),present=present,
            E_before=sum(E[name]['E_present'] for name in selected if name in E),
            E_after=sum(EC[name]['E_present'] for name in selected if name in EC),
            E_lost=sum(E[name]['E_present'] and not EC[name]['E_present'] for name in selected if name in EC),
            type_pairs_lost=sum(name in selected for name,typ in before-after),
            type_pairs_added=sum(name in selected for name,typ in after-before),
            scope='source metadata/type inventory; no compiler admission or binding replay'))
    with (out/'frozen.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(comparison))
