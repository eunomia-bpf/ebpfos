#!/usr/bin/env python3
"""Run one unified cut with stock-admitted callees bound as compiled code.

The C++ splitter selects current-source callee bodies by name. Old verdicts
are compilation hints, never admission of the rebuilt caller or callee.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def run(arguments, log):
    with log.open('w') as stream:
        subprocess.run([sys.executable, *map(str, arguments)], cwd=ROOT,
                       stdout=stream, stderr=subprocess.STDOUT, check=True)


def option(command, name):
    return command[command.index(name) + 1]


def matching_baseline(current, previous, previous_hash):
    """Label comparable controls; this does not authorize generated code."""
    if any(current.get(key) != previous.get(key)
           for key in ('input', 'btf', 'runtime_btf', 'program_type')):
        return False
    image = Path(option(current['load_command'], '--image'))
    return hashlib.sha256(image.read_bytes()).hexdigest() == previous_hash.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--coverage-stock', type=Path, required=True)
    parser.add_argument('--coverage-config', type=Path,
                        help='optional control recipe for comparison labels')
    parser.add_argument('--coverage-image-sha256', type=Path,
                        help='optional control image hash for comparison labels')
    parser.add_argument('--baseline-build', type=Path)
    parser.add_argument('--native-build', type=Path,
                        help='reuse an instrumented image/BTF read-only; otherwise build normally')
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(args.config.read_text())
    paired = bool(args.coverage_config and args.coverage_image_sha256 and
                  matching_baseline(cfg, json.loads(args.coverage_config.read_text()),
                                    args.coverage_image_sha256.read_text()))
    cfg['provider_coverage'] = str(args.coverage_stock.resolve())
    load = cfg['load_command']
    load[load.index('--work') + 1] = str(work / 'load-guest')
    config = work / 'provider-config.json'
    config.write_text(json.dumps(cfg, indent=2) + '\n')

    # Use the same native-round orchestration and full stage report as every
    # other round. It resolves IDs from the current image, compiles current
    # source once, stock-loads all outputs and composes every admission.
    run([ROOT / 'runtime/run_native_round.py', '--config', config,
         '--work', work, '--out', out,
         '--provider-coverage', args.coverage_stock,
         *(['--native-build', args.native_build] if args.native_build else [])],
        out / 'native-round-driver.log')
    composed = out / 'composed'

    names = {row['function'] for row in rows(Path(cfg['cohort']))}
    before_build = rows(args.baseline_build) if args.baseline_build else None
    before_stock = rows(args.coverage_stock)
    load_summary = json.loads((out / 'load-summary.json').read_text())
    composed_summary = json.loads((composed / 'load-summary.json').read_text())
    summary = {
        'cohort': len(names),
        'paired_baseline': paired,
        'seed_admitted_names': sum(row['function'] in names and row['accepted'] == '1'
                                   for row in before_stock),
        'baseline_compiled': sum(row['function'] in names and row['stage'] == 'built'
                                 for row in before_build) if paired and before_build else None,
        'compiled': load_summary['built'],
        'baseline_admitted': sum(row['function'] in names and row['accepted'] == '1'
                                 for row in before_stock) if paired else None,
        'admitted': load_summary['accepted'],
        'running': composed_summary['running'],
        'compiled_calls': composed_summary['compiled_calls'],
        'fallbacks': composed_summary['fallbacks'],
        'native_control_equal': composed_summary['native_control_equal'],
    }
    (out / 'provider-round.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
