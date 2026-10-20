#!/usr/bin/env python3
"""Price larger SQLite batches while retaining shared writable-state checks."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    for name in ('work', 'out', 'base', 'application-source'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    data = args.application_source.read_bytes()
    data = gzip.decompress(data) if args.application_source.suffix == '.gz' else data
    (out / 'input-application.c.gz').write_bytes(gzip.compress(data))
    source = data.decode()
    replacements = [('group?100:8', 'group?400:32'),
                    ('blocks*5*8,blocks*5*100', 'blocks*5*32,blocks*5*400')]
    for old, new in replacements:
        assert source.count(old) == (2 if old == 'group?100:8' else 1)
        source = source.replace(old, new)
    fixture = work / 'application.c'
    fixture.write_text(source)
    (out / 'application.c.gz').write_bytes(gzip.compress(source.encode()))
    build = json.loads(gzip.decompress((args.base / 'application-pinned-build.json.gz').read_bytes()))['argv']
    build[build.index('-o') + 1] = str(work / 'application')
    build = [('-DRT_RETAINED_APPLICATION="' + str(fixture) + '"')
             if v.startswith('-DRT_RETAINED_APPLICATION=') else v for v in build]
    result = subprocess.run(build, capture_output=True)
    (out / 'application-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        argv=build, rc=result.returncode, stdout=result.stdout.decode(errors='replace'),
        stderr=result.stderr.decode(errors='replace'))).encode()))
    result.check_returncode()
    for label in ('receipt-observed', 'priced-1', 'priced-2'):
        plan = json.loads(gzip.decompress((args.base / label / 'plan.json.gz').read_bytes()))
        plan['files']['sqlite-app'] = str(work / 'application')
        for check in plan.get('table_checks', []):
            for key in ('units', 'queries'):
                if key in check.get('equals', {}):
                    check['equals'][key] = 32 if check['file'] == 'applications-0.csv' else 400
        commands = Path(plan['sessions'][0]['commands']).read_bytes()
        path = work / (label + '-commands.jsonl')
        path.write_bytes(commands)
        (out / (label + '-commands.jsonl.gz')).write_bytes(gzip.compress(commands))
        plan['sessions'][0]['commands'] = str(path)
        path = work / (label + '-plan.json')
        path.write_text(json.dumps(plan, indent=2))
        if not args.prepare_only:
            argv = ['python3', 'tools/rt.py', 'run', '--plan', str(path),
                    '--work', str(work / label), '--out', str(out / label), '--guest-jobs', '1']
            result = subprocess.run(argv, capture_output=True)
            (out / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
                argv=argv, rc=result.returncode, stdout=result.stdout.decode(errors='replace'),
                stderr=result.stderr.decode(errors='replace'))).encode()))
            print(label, result.returncode, result.stdout.decode(errors='replace'), flush=True)
            if result.returncode:
                print(result.stderr.decode(errors='replace'), flush=True)
            result.check_returncode()


if __name__ == '__main__':
    main()
