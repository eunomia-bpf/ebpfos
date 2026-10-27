"""Replay the final compiler stage on retained frozen-name inputs, host only.

Both invocations use the same saved compiler and lowered IR. Compare the
complete objects and diagnostics, and separately compare the recorded object.
Saved earlier-stage failures are reported without claiming to recompile them.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'names', 'work', 'out'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    names = json.loads(args.names.read_text())
    wanted = set(name for cohort in names.values() for name in cohort)
    rows = {}
    with gzip.open(args.source/'compilation-only.jsonl.gz', 'rt') as stream:
        for line in stream:
            row = json.loads(line)
            if row['function'] in wanted:
                rows[row['function']] = row
    if wanted != rows.keys():
        raise ValueError('frozen names missing from retained compilation table')
    compiler = args.work/'bpf-codegen'
    compiler.write_bytes(gzip.decompress((args.source/'compiler/bpf-codegen.gz').read_bytes()))
    compiler.chmod(0o755)

    def check(item):
        name, row = item
        result = dict(function=name, saved_compiled=int(row['compiled']), compared=0,
                      identical=0, recorded_available=0, recorded_identical=0, sha256='')
        if not row['compiled']:
            return result
        work = args.work/str(row['id'])
        work.mkdir(exist_ok=True)
        source, output = work/'input.bc', work/'output.o'
        source.write_bytes(gzip.decompress((args.source/'units'/f"{row['id']}.bc.gz").read_bytes()))
        flags = ['-mtriple=bpf', '-mcpu=v4', '-filetype=obj', str(source), '-o', str(output)]
        old = subprocess.run([str(compiler), *flags], capture_output=True)
        before = output.read_bytes() if output.exists() else b''
        output.unlink(missing_ok=True)
        new = subprocess.run([sys.executable, str(ROOT/'tools/compiler.py'), 'whole-kernel',
                              'bpf-codegen', '--executable', str(compiler), '--', *flags], capture_output=True)
        after = output.read_bytes() if output.exists() else b''
        recorded_path = args.source/'objects'/f"{row['id']}.o.gz"
        recorded = gzip.decompress(recorded_path.read_bytes()) if recorded_path.is_file() else None
        result.update(compared=1, identical=int((old.returncode, old.stdout, old.stderr, before) ==
                                              (new.returncode, new.stdout, new.stderr, after) and old.returncode == 0),
                      recorded_available=int(recorded is not None), recorded_identical=int(after == recorded), sha256=hashlib.sha256(after).hexdigest())
        (work/'diagnostics.json').write_text(json.dumps(dict(before_rc=old.returncode, after_rc=new.returncode,
            before_stdout=old.stdout.decode(errors='replace'), before_stderr=old.stderr.decode(errors='replace'),
            after_stdout=new.stdout.decode(errors='replace'), after_stderr=new.stderr.decode(errors='replace'))))
        source.unlink()
        output.unlink(missing_ok=True)
        if not result['identical']:
            raise ValueError(f'changed compiler output: {name}')
        return result

    compared = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for index, result in enumerate(pool.map(check, sorted(rows.items()))):
            compared[result['function']] = result
            if index % 200 == 0:
                print(f'compared {index}/{len(rows)} names', flush=True)
    summary = []
    for label, cohort in names.items():
        selected = [compared[name] for name in cohort]
        target = args.out/(label+'.csv')
        with target.open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=selected[0], lineterminator='\n')
            writer.writeheader(); writer.writerows(selected)
        if target.stat().st_size > 1_000_000:
            raise ValueError(f'CSV too large: {target}')
        summary.append(dict(cohort=label, names=len(cohort), saved_compiled=sum(r['saved_compiled'] for r in selected),
            compared=sum(r['compared'] for r in selected), identical=sum(r['identical'] for r in selected),
            recorded_available=sum(r['recorded_available'] for r in selected), recorded_identical=sum(r['recorded_identical'] for r in selected),
            saved_earlier_failures=sum(not r['saved_compiled'] for r in selected), changed_outputs=0))
    with (args.out/'frozen.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=summary[0], lineterminator='\n')
        writer.writeheader(); writer.writerows(summary)
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
