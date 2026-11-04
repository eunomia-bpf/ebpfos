"""Focused host/KVM execution of REVIEW-091's shared name reader and callers.

Run this committed driver; its output directory contains generated data only.
This is metadata execution, not a BPF load or a whole-image qualification.
"""
import argparse
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.toolchain import build
from tools.kvm_guest import available_memory_gib, guest, wait_for_guest_memory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kernel-image', type=Path, required=True)
    parser.add_argument('--inventory', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    built = {}
    # task_routes.cpp has no current build/test/command caller and still
    # includes source_effects_core.h, moved into verifier by NORULE e86f963212.
    # Do not restore that checker to make a retired source build again.
    for source in ('component_link/export_abi.cpp', 'component_link/private_arguments.cpp',
                   'component_link/link_units.cpp',
                   'whole_kernel/batch_units.cpp'):
        print('BUILD ' + source, flush=True)
        built[source] = str(build(source))
        (output/'builds.json').write_text(json.dumps(built, indent=2)+'\n')
    reader = build(str(Path(__file__).with_suffix('.cpp')))
    cases = [b'zeta\nalpha\nzeta\n', b' \talpha\r\n\tbeta \r\n\r\n',
             b'\n\t \r\n', b'name with spaces\nllvm.name.1\nname with spaces\n',
             args.inventory.read_bytes()]
    expected = {}
    files = {'reader': reader}
    launch = ['set -e']
    for index, data in enumerate(cases):
        name = 'case-'+str(index)
        path = output/(name+'.txt')
        path.write_bytes(data)
        # Independent text oracle for the existing one-symbol-per-line format.
        expected[name] = b''.join(value+b'\n' for value in
            sorted({line.strip(b' \t\n\v\f\r') for line in data.split(b'\n')} - {b''}))
        result = subprocess.check_output([reader, path])
        (output/(name+'.host')).write_bytes(result)
        assert result == expected[name], name
        files[name+'.txt'] = path
        launch.append('/reader /'+name+'.txt > /output/'+name+'.out')
    dependencies = subprocess.check_output(['ldd', reader], text=True)
    for match in re.finditer(r'(?:=>\s+|^\s*)(/[^\s]+)', dependencies, re.M):
        path = Path(match[1])
        files[str(path).lstrip('/')] = path
    subprocess.run(['free', '-g'], check=True)
    wait_for_guest_memory('TREE REVIEW-091', minimum=12)
    available = available_memory_gib()
    guest(output/'work', output, args.kernel_image, files, launch,
          'reader', retire_staging=True)
    for name, wanted in expected.items():
        assert gzip.decompress((output/'reader'/(name+'.out.gz')).read_bytes()) == wanted, name
    summary = dict(passed=True, callers_built=list(built), host_cases=len(cases),
                   retired_caller='component_link/task_routes.cpp',
                   retired_build_failure='NORULE-disconnected source_effects_core.h',
                   guest_cases=len(cases), retained_inventory=str(args.inventory),
                   inventory_names=len(expected['case-4'].splitlines()),
                   available_gib=available, seconds=time.monotonic()-started)
    (output/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
