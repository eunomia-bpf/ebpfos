#!/usr/bin/env python3
"""Scan every compiled original for experimental A/B argument contracts.

Candidate counts never stand in for verifier admission gains. The compiler
pipeline is unchanged; generated variants remain on node scratch.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import subprocess


def read_rows(path, fields=None):
    with gzip.open(path, 'rt') as stream:
        result = []
        for line in stream:
            row = json.loads(line)
            result.append({key: row[key] for key in fields} if fields else row)
        return result


def write_csv(path, rows, fields):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def summarize(originals, scans):
    expected = {str(row['id']): row['function'] for row in originals if row['compiled']}
    actual = {str(row['id']): row['function'] for row in scans}
    if len(actual) != len(scans) or actual != expected:
        raise ValueError('scope scan must retain every compiled original exactly once')
    counts = Counter(row['status'] for row in scans)
    return dict(originals=len(originals), compiled=len(expected), statuses=dict(counts),
        A_candidate_functions=sum(bool(row.get('A_candidates')) for row in scans),
        B_candidate_functions=sum(bool(row.get('B_candidates')) for row in scans),
        D_context_functions=sum(bool(row.get('D_candidate')) for row in scans),
        existing_untrusted_argument_functions=sum(bool(row.get('existing_untrusted')) for row in scans),
        admission_gain_measured=False, new_KVM_runs=0, default_pipeline_changed=False)


def scan(config, work, raw, mode):
    source = Path(config['source_run']).resolve()
    originals = read_rows(source / config.get('input_rows','per-function.jsonl.gz'), ['id', 'function', 'compiled'])
    selected = [row for row in originals if row['compiled']]
    jobs = config.get('jobs', 8)
    targets = work / mode
    targets.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    def shard(number):
        manifest = work / f'manifest-{number}.tsv'
        manifest.write_text(''.join(f"{row['id']}\t{row['function']}\t{source / 'units' / str(row['id'])}.bc.gz\n"
                                    for row in selected[number::jobs]))
        tool_mode='D-record'if mode=='D'and config.get('record_only')else mode
        argv = [str(Path(config['tool']).resolve()), str(Path(config['image_btf']).resolve()),
                str(manifest), tool_mode, str(targets)]
        result = subprocess.run(argv, capture_output=True)
        (raw / f'{mode}-{number}.jsonl.gz').write_bytes(gzip.compress(result.stdout, mtime=0))
        (raw / f'{mode}-{number}.stderr.gz').write_bytes(gzip.compress(result.stderr, mtime=0))
        (raw / f'{mode}-{number}.command.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            argv=argv, returncode=result.returncode)).encode(), mtime=0))
        result.check_returncode()
        return [json.loads(line) for line in result.stdout.splitlines()]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        scans = [row for shard_rows in pool.map(shard, range(jobs)) for row in shard_rows]
    return originals, scans


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--mode', choices=['inventory', 'A', 'B', 'D'], default='inventory')
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--read-saved', action='store_true')
    args = p.parse_args()
    config = json.loads(args.config.read_text())
    args.work = args.work.resolve()
    if args.work.is_relative_to(Path('/workspaces')):
        p.error('compiler scratch must be on node disk')
    args.work.mkdir(parents=True, exist_ok=True)
    args.report.mkdir(parents=True, exist_ok=True)
    if args.read_saved:
        originals = read_rows(Path(config['source_run']) / config.get('input_rows','per-function.jsonl.gz'), ['id', 'function', 'compiled'])
        scans = [row for number in range(config.get('jobs', 8))
                 for row in read_rows(args.raw / f'{args.mode}-{number}.jsonl.gz')]
    else:
        originals, scans = scan(config, args.work, args.raw, args.mode)
    totals = summarize(originals, scans)
    if config.get('include_helpers'):
        with gzip.open(Path(config['source_run'])/'source-names.gz','rt')as stream:
            names={line.split('\t',1)[0]for line in stream if '\t'in line}
        totals.update(input_functions=len(originals),originals=sum(r['function']in names for r in originals),
            helpers=sum(r['function']not in names for r in originals),
            compiled_originals=sum(r['compiled']and r['function']in names for r in originals),
            compiled_helpers=sum(r['compiled']and r['function']not in names for r in originals))
    (args.raw / f'{args.mode}-summary.json.gz').write_bytes(gzip.compress(json.dumps(totals).encode(), mtime=0))
    fields = ['id', 'function', 'status', 'A_candidates', 'B_candidates', 'existing_untrusted',
              'changed_arguments', 'indirect_calls', 'cpu_named_calls', 'D_candidate', 'D_direct_operations', 'D_metadata_functions']
    compact = [{key: row.get(key, '') for key in fields} for row in sorted(scans, key=lambda row: int(row['id']))]
    # Keep every committed table under the repository's 1 MB limit.
    for offset in range(0, len(compact), 4000):
        write_csv(args.report / f'{args.mode}-arguments-{offset // 4000:02d}.csv', compact[offset:offset+4000], fields)
    print(json.dumps(totals))


if __name__ == '__main__':
    main()
