#!/usr/bin/env python3
"""Measure source-effect containment for configured real version pairs.

Use the shared U analyzer and C++ contract comparator. This host preflight
does not establish memory safety, termination, process binding or rollback.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def packed(path, value):
    path.write_bytes(gzip.compress(json.dumps(value).encode()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'work', 'out', 'report']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    for name in ['work', 'out', 'report']:
        getattr(args, name).mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text())
    packed(args.out / 'config.json.gz', config)

    def run(label, command, cwd=ROOT):
        command = list(map(str, command))
        result = subprocess.run(command, cwd=cwd, capture_output=True)
        packed(args.out / (label + '-command.json.gz'), dict(argv=command, returncode=result.returncode))
        (args.out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()

    start = time.monotonic_ns()
    analyzer = args.work.resolve() / 'source-effects'
    run('analyzer-build', ['python3', str(ROOT / 'tools/compiler.py'), 'effects', 'build', analyzer])
    from tools.componentizer.effects.contract import compare
    rows = []
    for index, pair in enumerate(config['pairs']):
        effects = {}
        for version in ['old', 'new']:
            member = pair[version]
            ir = member.get('ir')
            if 'source' in member:
                from runtime.native.native_build import compiler_command
                source = Path(member['source'])
                body = source.read_bytes()
                if source.suffix == '.gz':body = gzip.decompress(body)
                unit = args.work.resolve() / f'{index}-{version}.c'
                unit.write_bytes(body)
                ir = args.work.resolve() / f'{index}-{version}.bc'
                run(f'{index}-{version}-compile', [*compiler_command(Path(member['recipe'])),
                    '-emit-llvm', '-c', unit, '-o', ir], cwd=member['build'])
                (args.out / f'{index}-{version}-source.c.gz').write_bytes(gzip.compress(body))
                (args.out / f'{index}-{version}-input.bc.gz').write_bytes(gzip.compress(ir.read_bytes()))
            destination = args.work.resolve() / f'{index}-{version}.json'
            run(f'{index}-{version}', [analyzer, '--input', ir, '--function', member['function'],
                '--shared-state', '--linux-primitives', '--output', destination])
            effects[version] = json.loads(destination.read_text())
            packed(args.out / f'{index}-{version}-effects.json.gz', effects[version])
        verdict = compare(effects['old'], effects['new'], pair.get('extensions'))
        packed(args.out / f'{index}-comparison.json.gz', verdict)
        for version in ['old', 'new']:
            unknown = effects[version].get('unresolved', [])
            rows.append(dict(function=pair['function'], stable_commit=pair['commit'], phase='source_effects',
                version=version, complete=effects[version].get('complete', False), allowed='',
                reason=json.dumps(unknown, separators=(',', ':')), raw=str(args.out / f'{index}-{version}-effects.json.gz')))
        rows.append(dict(function=pair['function'], stable_commit=pair['commit'], phase='effect_containment',
            version='new versus old', complete='', allowed=verdict['allowed'], reason=verdict.get('reason', ''),
            raw=str(args.out / f'{index}-comparison.json.gz')))
    with (args.report / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    accepted = sum(row['allowed'] is True for row in rows)
    (args.report / 'analysis.md').write_text(
        f"The shared source-effects analyzer and C++ containment checker evaluated {len(config['pairs'])} "
        f"real Linux version pairs; {accepted} passed effect containment. The inputs are explicitly supplied "
        "IR or retained C versions recompiled with their configured native Kbuild recipe; Linux lock, RCU and reference models "
        "are enabled. Unknown effects remain refusals. This host preflight establishes no stock-verifier "
        "admission, selected-process execution, fault rollback or new application benefit. "
        f"Raw: `{args.out}/`; [CSV](results.csv).\n")
    packed(args.out / 'completed.json.gz', dict(pairs=len(config['pairs']), effects_allowed=accepted,
        elapsed_ns=time.monotonic_ns() - start, kvm_runs=0, changed_function_admitted=False))
    print(json.dumps(dict(pairs=len(config['pairs']), effects_allowed=accepted, kvm_runs=0)))


if __name__ == '__main__':
    main()
