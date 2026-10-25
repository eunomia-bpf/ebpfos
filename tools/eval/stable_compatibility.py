#!/usr/bin/env python3
"""Require every changed function of each stable fix in RT source preflight.

Consumes WK's shared study CSV and U's retained source-pair config. Missing
pairs refuse; neither native compilation nor one admitted body admits a fix.
"""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from runtime.link.compatibility_batch import SourceBatches


def set_whole_fix(row, verdict, raw):
    names={'complete':'effects_complete','batch_allowed':'effects_allowed'}
    fields=['required_functions','source_pairs','missing_pairs','unresolved_functions',
            'incompatible_functions','complete','batch_allowed','empty_function_list']
    row.update(**{'whole_fix_'+names.get(field,field):verdict[field]for field in fields},whole_fix_raw=str(raw))


def refresh_whole_fixes(rows, pairs, raw):
    """Conjoin existing U verdicts; never run a second source-effects analysis."""
    indexed={}
    required={row['commit']:set(filter(None,row['functions'].split(';')))for row in rows}
    for pair in pairs:
        if pair['function']not in required.get(pair['commit'],set()):
            raise ValueError('source-effects pair is outside the changed-function list')
        key=pair['commit'],pair['function']
        if key in indexed:raise ValueError('duplicate source-effects pair')
        indexed[key]=pair
    for row in rows:
        names=list(filter(None,row['functions'].split(';')))
        members=[indexed.get((row['commit'],name))for name in names]
        present=[pair for pair in members if pair is not None]
        def checkable(pair):
            if pair.get('old_complete')=='':return bool(int(pair['checkable']))
            return bool(int(pair['old_complete'])and int(pair['new_complete']))
        complete=bool(names)and len(present)==len(names)and all(checkable(pair)for pair in present)
        verdict=dict(required_functions=len(names),source_pairs=len(present),missing_pairs=len(names)-len(present),
            unresolved_functions=sum(not checkable(pair)for pair in present),
            incompatible_functions=sum(checkable(pair)and not int(pair['allowed'])for pair in present),
            complete=int(complete),batch_allowed=int(complete and all(int(pair['allowed'])for pair in present)),
            empty_function_list=int(not names))
        set_whole_fix(row,verdict,raw)
    return rows


def join_study(path, results, raw):
    """Keep the whole-fix verdict beside the per-function benchmark results."""
    before=path.read_bytes();rows=list(csv.DictReader(io.StringIO(before.decode())))
    by_commit={row['commit']:row for row in results}
    if len(by_commit)!=len(results)or set(by_commit)!={row['commit']for row in rows}:
        raise ValueError('whole-fix replay changed the commit cohort')
    for row in rows:
        verdict=by_commit[row['commit']];receipt=raw/row['commit']/'comparison.json'
        if not receipt.exists():receipt=receipt.with_suffix('.json.gz')
        data=receipt.read_bytes();data=gzip.decompress(data)if receipt.suffix=='.gz'else data
        if json.loads(data)['required_functions']!=list(filter(None,row['functions'].split(';'))):
            raise ValueError('whole-fix replay used a different changed-function list')
        set_whole_fix(row,verdict,raw)
    output=io.StringIO();writer=csv.DictWriter(output,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    from tools.eval.change_study_update import replace_unchanged
    replace_unchanged(path,before,output.getvalue().encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['study', 'pairs', 'reader', 'out', 'csv']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--join-study',action='store_true',help='write whole-fix columns into the shared study CSV')
    args = parser.parse_args()
    study_bytes = args.study.read_bytes()
    studies = list(csv.DictReader(io.StringIO(study_bytes.decode())))
    data = args.pairs.read_bytes()
    if args.pairs.suffix == '.gz':
        data = gzip.decompress(data)
    pairs = json.loads(data)['pairs']
    by_commit = {}
    for pair in pairs:
        members = by_commit.setdefault(pair['commit'], {})
        if pair['function'] in members:
            raise ValueError('duplicate retained function pair')
        members[pair['function']] = dict(function=pair['function'],
            old=[dict(pair['old'],function=pair['old'].get('function',pair['function']))],
            new=dict(pair['new'],function=pair['new'].get('function',pair['function'])))
    batches = SourceBatches(args.reader, args.out)
    (batches.out/'study.csv.gz').write_bytes(gzip.compress(study_bytes))
    (batches.out/'pairs.json.gz').write_bytes(gzip.compress(data))
    rows = []
    for row in studies:
        names = list(filter(None, row['functions'].split(';')))
        members = by_commit.get(row['commit'], {})
        if set(members)-set(names):
            raise ValueError('retained pair is outside the study changed-function list')
        plan = dict(format=1, functions=names, members=list(members.values()))
        receipt = batches.check(plan, base=args.pairs.resolve().parent, label=row['commit'])
        missing = sum(r['reason']=='source_pair_unavailable' for r in receipt['functions'])
        unknown = sum(not r.get('checkable',r['reason'] not in ('unresolved_source_effects','source_reader_failed','source_pair_unavailable')) for r in receipt['functions'])
        differing = sum(r.get('checkable',False) and not r['allowed'] for r in receipt['functions'])
        complete = bool(names) and not missing and all(
            r['co_running'] and r.get('checkable',r['reason'] not in ('unresolved_source_effects', 'source_reader_failed'))
            for r in receipt['functions'])
        rows.append(dict(commit=row['commit'], required_functions=len(names), source_pairs=len(members),
            missing_pairs=missing, unresolved_functions=unknown, incompatible_functions=differing,
            complete=int(complete), batch_allowed=int(receipt['allowed']),
            native_modules_built=int(row.get('native_version_built') or 0),
            empty_function_list=int(not names), kvm_runs=0, publications=0))
        print(row['commit'][:12], len(members), len(names), receipt['allowed'], flush=True)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    if args.join_study:join_study(args.study,rows,args.out)
    print(json.dumps(dict(fixes=len(rows), complete=sum(r['complete'] for r in rows),
                         accepted=sum(r['batch_allowed'] for r in rows), source_pairs=len(pairs), kvm_runs=0)))


if __name__ == '__main__':
    main()
