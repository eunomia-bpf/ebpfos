#!/usr/bin/env python3
"""Resume an interrupted frozen build, retaining completed rows and objects."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib.util
import json
from pathlib import Path
import shutil
import sys


def resume(work, out):
    # Use the orchestration recorded at launch and its effective compiler recipe.
    orchestration = out / 'orchestration'
    sys.path.insert(0, str(orchestration))
    spec = importlib.util.spec_from_file_location('frozen_cohort', orchestration / 'unified_cohort.py')
    cohort = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cohort)
    cfg = json.loads((out / 'compiler-config.json').read_text())
    saved = out / 'build-before-resume.tsv'
    if not saved.exists():
        shutil.copyfile(out / 'build.tsv', saved)
    previous = {row['function']: row for row in cohort.table(out / 'build.tsv')}
    rows = cohort.cohort_rows(cfg, work / 'unified/units')
    results = {}
    pending = []
    for row in rows:
        old = previous.get(row['function'])
        if old and (old['stage'] != 'built' or Path(old['object']).is_file()):
            results[row['function']] = old
        else:
            pending.append(row)
    retained = len(results)
    with ThreadPoolExecutor(max_workers=min(cfg.get('jobs', 2), 4)) as pool:
        for row in pool.map(lambda row: cohort.build_one(row, cfg, work / 'unified', out), pending):
            results[row['function']] = row
            cohort.write_table(out / 'build.tsv', [results[r['function']] for r in rows
                                                  if r['function'] in results])
            print(row['function'], row['stage'], flush=True)
    ordered = [results[row['function']] for row in rows]
    with (out / 'outcomes.tsv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=('function', 'first_failure_stage',
                                                   'first_failure', 'detail'), delimiter='\t')
        writer.writeheader()
        for row in ordered:
            writer.writerow({'function': row['function'],
                             'first_failure_stage': '' if row['stage'] == 'built' else row['stage'],
                             'first_failure': '' if row['stage'] == 'built' else row['reason'],
                             'detail': row['reason']})
    summary = {'cohort': len(ordered), 'built': sum(r['stage'] == 'built' for r in ordered),
               'failures': dict(Counter(r['stage'] for r in ordered if r['stage'] != 'built')),
               'retained_rows': retained, 'rebuilt_rows': len(pending)}
    (out / 'resume-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    resume(args.work.resolve(), args.out.resolve())
