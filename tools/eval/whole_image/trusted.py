"""Prepare trusted bytecode and compare optional LLVM frame metadata.

This reuses the census's final lowered IR. It performs no safety census and
does not convert compilation success into a load or execution claim.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import subprocess
import tempfile

from scope_object_report import code_sections
from scope_codegen import sections
from tools.common import thread_map


def replay(args):
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('trusted compiler preparation needs 6 GiB available')
    args.raw.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.raw / 'memory.txt').write_text(memory)
    rows = [json.loads(line) for line in gzip.open(args.source / 'compilation-only.jsonl.gz', 'rt')]
    cohorts = json.loads(args.frozen.read_text())
    names = set().union(*map(set, cohorts.values()))
    chosen = [r for r in rows if r['compiled'] and (args.all or r['function'] in names)]
    def one(row):
        index = str(row['id'])
        with tempfile.TemporaryDirectory(prefix='trusted-', dir=args.scratch) as temp:
            folder = Path(temp)
            source = args.source / 'units' / (index + '.bc.gz')
            (folder / 'unit.bc').write_bytes(gzip.decompress(source.read_bytes()))
            result = dict(id=row['id'], function=row['function'], before=False, after=False,
                          same_code=False, stack_metadata=False)
            for label, extra in [('before', []), ('after', ['-stack-size-section'])]:
                command = [str(args.codegen), '-mtriple=bpf', '-mcpu=v4', '-filetype=obj',
                           *extra, str(folder / 'unit.bc'), '-o', str(folder / (label + '.o'))]
                run = subprocess.run(command, capture_output=True, timeout=120)
                (args.raw / (index + '-' + label + '.log.gz')).write_bytes(gzip.compress(run.stdout + run.stderr))
                result[label] = run.returncode == 0
            if result['before'] and result['after']:
                before = (folder / 'before.o').read_bytes()
                after = (folder / 'after.o').read_bytes()
                result['same_code'] = code_sections(before) == code_sections(after)
                result['stack_metadata'] = '.stack_sizes' in sections(after)
                (args.out / (index + '.o.gz')).write_bytes(gzip.compress(after))
            return result
    args.scratch.mkdir(parents=True, exist_ok=True)
    with thread_map(one, chosen, jobs=args.jobs) as mapped_results:
        results = list(mapped_results)
    with (args.raw / 'replay.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]) if results else ['id'],lineterminator='\n')
        writer.writeheader(); writer.writerows(results)
    by_name = {r['function']: r for r in results}
    summary = []
    for cohort, group in cohorts.items():
        part = [by_name[n] for n in group if n in by_name]
        summary.append(dict(cohort=cohort,names=len(group),saved_compiled=len(part),
            before=sum(r['before'] for r in part),after=sum(r['after'] for r in part),
            losses=sum(r['before'] and not r['after'] for r in part),
            changed_code=sum(r['before'] and r['after'] and not r['same_code'] for r in part),
            with_stack_metadata=sum(r['stack_metadata'] for r in part)))
    with args.summary.open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(summary[0]),lineterminator='\n');writer.writeheader();writer.writerows(summary)
    print(json.dumps(summary),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['source','frozen','codegen','raw','out','summary','scratch']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--all',action='store_true')
    parser.add_argument('--jobs',type=int,default=2)
    args=parser.parse_args()
    if not 1 <= args.jobs <= 4:parser.error('jobs must be between one and four')
    replay(args)
