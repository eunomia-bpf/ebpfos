#!/usr/bin/env python3
"""Run stock admission in the C++ collection planner's order; no publication."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('manifest', 'components', 'image-btf', 'image', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--provider-components', type=Path,
                        help='same available component IDs used for compilation')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    plan = args.out.resolve() / 'load-plan.json'
    command = [args.linker.resolve(), '--manifest', args.manifest.resolve(),
               '--linked-components', args.components.resolve(),
               '--image-btf', args.image_btf.resolve(), '--plan-out', plan]
    if args.provider_components:
        command += ['--provider-components', args.provider_components.resolve()]
    with (args.out / 'plan.log').open('w') as log:
        subprocess.run(list(map(str, command)), stdout=log, stderr=log, check=True, cwd=ROOT)
    collection = json.loads(plan.read_text())['linked_collection']
    components = {record['id']: record for record in collection['components']}
    command = ['sh', ROOT / 'experiments/lk-component-linker/run-components-kvm.sh',
               args.image.resolve(), args.out.resolve() / 'kvm']
    for group in collection['dependency_order']:
        for ident in group['components']:
            component = components[ident]
            command.extend((component['object'], component['inventory']))
    # Python passes through the compiler's order. It selects no members,
    # resolves no contract, and computes no dependency or replacement policy.
    subprocess.run(list(map(str, command)), check=True, cwd=ROOT)
    print('LK_PLANNED_ADMISSION_DONE source_execution=not_run publication=not_run '
          'stub_binding=not_run per_call_cost=unmeasured composed_count=0')


if __name__ == '__main__':
    main()
