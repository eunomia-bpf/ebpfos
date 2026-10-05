#!/usr/bin/env python3
"""Orchestrate the C++ component census planner; no compilation or execution.

C++ owns membership, contracts, graph discovery and dependency/SCC order.
For compiled objects use build-component.py and run-planned-components-kvm.py.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    census = parser.add_mutually_exclusive_group(required=True)
    census.add_argument('--coverage', type=Path, help='measured per-function census')
    census.add_argument('--cohort', type=Path, help='function-set table; no admission measurements')
    parser.add_argument('--linker', type=Path, default=Path(os.environ.get(
        'LK_LINKER', ROOT / '.build/lk-component-linker/link')))
    parser.add_argument('--image-btf', type=Path)
    parser.add_argument('--units', type=Path)
    parser.add_argument('--provider-components', type=Path,
                        help='available component IDs; C++ resolves their imports')
    parser.add_argument('--derive-cut-components', action='store_true')
    parser.add_argument('--cut-selection', choices=('admitted', 'compiled'))
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out.resolve() / 'plan.json'
    # Recompute from the supplied inputs. An old plan is not a current result
    # when C++ rejects the new inputs or their actual image contracts.
    target.unlink(missing_ok=True)
    summary_path = args.out / 'summary.json'
    summary_path.unlink(missing_ok=True)
    command = [args.linker.resolve(), '--manifest', args.manifest.resolve(),
               '--plan-out', target]
    for option in ('coverage', 'cohort', 'image_btf', 'units', 'provider_components'):
        path = getattr(args, option)
        if path:
            command += ['--' + option.replace('_', '-'), path.resolve()]
    if args.derive_cut_components:
        (args.out / 'cut-manifest.json').unlink(missing_ok=True)
        command += ['--derive-cut-components', '--cut-manifest-out',
                    args.out.resolve() / 'cut-manifest.json']
    if args.cut_selection:
        command += ['--cut-selection', args.cut_selection]
    (args.out / 'command.json').write_text(json.dumps(list(map(str, command)), indent=2) + '\n')
    with (args.out / 'plan.log').open('w') as log:
        subprocess.run(list(map(str, command)), check=True, cwd=ROOT,
                       stdout=log, stderr=log)
    planned = json.loads(target.read_text())
    summary = {'planner_summary': planned['summary'],
               'coverage_status': planned.get('coverage_status', 'measured'),
               'programs_loaded': 0, 'admitted_functions': 0,
               'per_call_cost_ns': None, 'composed_count': 0,
               'execution': 'not_run',
               'scope': 'C++ plan only; baseline census counts are not linked admissions'}
    summary_path.write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
