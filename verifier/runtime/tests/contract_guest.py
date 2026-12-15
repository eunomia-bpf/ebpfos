"""Prepare and run the shared-state and execution-context module fixtures."""
import os
from pathlib import Path
import subprocess

import pytest
from tools.common import file_lock

ROOT = Path(__file__).resolve().parents[3]


def matching_tree(request, name):
    image = request.config.getoption('--kernel-image')
    tree = request.config.getoption('--runtime-tree')
    if (image is None or not image.is_file() or tree is None or not (tree / 'inputs/native.bzImage').is_file()
            or not image.samefile(tree / 'inputs/native.bzImage')):
        pytest.skip(f'provide matching --runtime-tree to build {name} inputs')
    return tree.resolve()


def prepare_contract(request, output, name, kind):
    tree = matching_tree(request, name)
    image = request.config.getoption('--kernel-image')
    inputs = ROOT / '.build/verifier' / name
    inputs.mkdir(parents=True, exist_ok=True)
    config = tree / 'build/.config'
    output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PAHOLE=str(ROOT / 'scripts/pahole-globals.sh'))
    env.update({f'{name.upper()}_{key}': str(value) for key, value in {
        'KERNEL_SOURCE': tree / 'kernel', 'KERNEL_BUILD': tree / 'build',
        'KERNEL_BTF': tree / 'build/vmlinux', 'KERNEL_IMAGE': image.resolve(),
        'INPUTS': inputs}.items()})
    script = Path(__file__).with_name(f'prepare_{kind}_contract.sh')
    with file_lock(inputs.parent / 'readers.lock'), (output / 'prepare.log').open('w') as log:
        subprocess.run(['sh', script], env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    return inputs, config


def unload_command(module, unload_disabled):
    if unload_disabled:
        return f'''/bin/busybox rmmod {module} > /output/rmmod.stdout 2> /output/rmmod.stderr
echo $? > /output/rmmod.rc
'''
    return f'''attempt=0
while :; do
 /bin/busybox rmmod {module} > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt + 1)); /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''


def check_unload(read, unload_disabled):
    if unload_disabled:
        assert int(read('rmmod.rc')) != 0
        assert read('rmmod.stderr').strip().endswith('Function not implemented')
    else:
        assert read('rmmod.rc').strip() == '0', read('rmmod.stderr')
