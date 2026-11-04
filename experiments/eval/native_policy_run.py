#!/usr/bin/env python3
"""Run fixed native-policy images and the earlier verified replacement cohort."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'archive/experiments/rt-live'))
from component_run import guest, packed

CASES = ['compiled-plain', 'compiled-counted', 'native-base-plain', 'native-original-plain', 'native-revised-plain', 'native-original-counted', 'native-revised-counted']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['inputs', 'base-image', 'native-original', 'native-revised', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--case', choices=CASES, action='append', required=True)
    parser.add_argument('--repeat', type=int, default=1)
    parser.add_argument('--first-repetition', type=int, default=0)
    parser.add_argument('--group', required=True)
    args = parser.parse_args()
    work, out, inputs = args.work.resolve(), args.out.resolve(), args.inputs.resolve()
    out.mkdir(parents=True, exist_ok=True)
    files = {p.name: p for p in inputs.iterdir() if p.is_file() and p.name != 'memory-only.json'}
    packed(out/'native_policy_run.py.gz', Path(__file__).read_bytes())
    for name, path in [('component_run.py', ROOT/'experiments/rt-live/component_run.py'), ('kvm_guest.py', ROOT/'tools/kvm_guest/__init__.py')]:
        packed(out/(name+'.gz'), path.read_bytes())
    for repetition in range(args.first_repetition, args.first_repetition+args.repeat):
        cases = args.case if repetition % 2 == 0 else list(reversed(args.case))
        for case in cases:
            native = case.startswith('native-'); counted = case.endswith('-counted')
            retained = not native or case.startswith('native-base-')
            policy = 'original' if case.startswith(('native-original-', 'native-base-')) else 'revised' if native else 'alternating'
            image = args.base_image if retained else args.native_original if policy == 'original' else args.native_revised
            selected = dict(files)
            if native and counted: selected['functions.json'] = inputs/'memory-only.json'
            mode = 'native' if native else 'compiled'; observation = 'counted' if counted else 'plain'
            group = Path(args.group)/('repeat-%02d'%repetition); output = out/group
            metadata = dict(case=case, native_policy=policy, mode=mode, image_build='retained' if retained else 'relinked', observation=observation, repetition=repetition, image=str(image.resolve()), command_argv=sys.argv)
            packed(output/(case+'-method.json.gz'), json.dumps(metadata, indent=2).encode())
            launch = '/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_PROGRESS=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(output/(case+'-launch.sh.gz'), launch.encode())
            guest(work/group/case, output, image.resolve(), selected, launch, case)
            rc = int(gzip.decompress((output/case/'controller.rc.gz').read_bytes()))
            summary = json.loads(gzip.decompress((output/case/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(**metadata, controller_rc=rc, **summary)), flush=True)
            if rc or summary['errors']: raise RuntimeError(case+' failed; retain the raw guest output')


if __name__ == '__main__': main()
