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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.compatibility_batch import SourceBatches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['study', 'pairs', 'reader', 'out', 'csv']:
        parser.add_argument('--'+name, type=Path, required=True)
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
        members[pair['function']] = dict(function=pair['function'], old=[pair['old']], new=pair['new'])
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
        unknown = sum(r['reason']=='unresolved_source_effects' for r in receipt['functions'])
        differing = sum(r['reason']=='source_effects_differ' for r in receipt['functions'])
        complete = bool(names) and not missing and all(
            r['co_running'] and r['reason'] not in ('unresolved_source_effects', 'source_reader_failed')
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
    print(json.dumps(dict(fixes=len(rows), complete=sum(r['complete'] for r in rows),
                         accepted=sum(r['batch_allowed'] for r in rows), source_pairs=len(pairs), kvm_runs=0)))


if __name__ == '__main__':
    main()
