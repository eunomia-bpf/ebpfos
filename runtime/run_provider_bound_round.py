#!/usr/bin/env python3
"""Run one unified cut with stock-admitted callees bound as compiled code.

The C++ splitter and import resolver decide the bindings. This driver only
feeds them the previous matching-image guest verdict and runs the final form.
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


def require_matching_image(current, previous, previous_hash):
    # An admitted provider is callable only for the source and kernel image
    # on which the stock verifier admitted it.
    for key in ('input', 'btf', 'runtime_btf', 'program_type'):
        if current.get(key) != previous.get(key):
            raise ValueError('provider verdict belongs to another ' + key)
    image = Path(option(current['load_command'], '--image'))
    if hashlib.sha256(image.read_bytes()).hexdigest() != previous_hash.strip():
        raise ValueError('provider verdict belongs to another kernel image')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--coverage-stock', type=Path, required=True)
    parser.add_argument('--coverage-config', type=Path, required=True)
    parser.add_argument('--coverage-image-sha256', type=Path, required=True)
    parser.add_argument('--baseline-build', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(args.config.read_text())
    require_matching_image(cfg, json.loads(args.coverage_config.read_text()),
                           args.coverage_image_sha256.read_text())
    cfg['provider_coverage'] = str(args.coverage_stock.resolve())
    load = cfg['load_command']
    load[load.index('--work') + 1] = str(work / 'load-guest')
    config = work / 'provider-config.json'
    config.write_text(json.dumps(cfg, indent=2) + '\n')

    for phase in ('extract', 'build', 'admit'):
        run([ROOT / 'runtime/unified_cohort.py', '--config', config,
             '--work', work / 'unified', '--out', out, '--phase', phase],
            out / (phase + '-driver.log'))
    composed = out / 'composed'
    run([ROOT / 'runtime/run_unified_load.py', '--image', option(load, '--image'),
         '--libbpf', option(load, '--libbpf'), '--component',
         '--work', work / 'composition', '--build', out / 'build.tsv',
         '--out', composed, '--admitted', out / 'stock-loads.tsv',
         '--entry-reports', out], out / 'composition-driver.log')

    names = {row['function'] for row in rows(Path(cfg['cohort']))}
    before_build = rows(args.baseline_build)
    before_stock = rows(args.coverage_stock)
    load_summary = json.loads((out / 'load-summary.json').read_text())
    composed_summary = json.loads((composed / 'load-summary.json').read_text())
    summary = {
        'cohort': len(names),
        'baseline_compiled': sum(row['function'] in names and row['stage'] == 'built'
                                 for row in before_build),
        'compiled': load_summary['built'],
        'baseline_admitted': sum(row['function'] in names and row['accepted'] == '1'
                                 for row in before_stock),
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
