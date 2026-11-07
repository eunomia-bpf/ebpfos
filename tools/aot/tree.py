"""Small steps of the persistent rung tree (tools/aot/tree.mk) that need the module list."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from tools.aot.lower_unit import write_if_changed

ROOT = Path(__file__).resolve().parents[2]
LEVELS = ['01-minimal', '02-network', '03-filesystems', '04-isolation', '05-bpf', '06-full']


def modules(tree):
    return json.loads((tree/'inputs/source-modules.json').read_text())


def roles(tree):
    """Native entry roles from the original Native/Source planner."""
    listed = modules(tree)
    sys.stdout.flush()
    subprocess.run([str(tree/'compiler/link-units'), listed[0], str(tree/'inputs/native.vmlinux'),
                    *[arg for module in listed[1:] for arg in ('--source-module', module)]], check=True)


def callable_symbols(tree):
    """Native functions a unit may call: every native symbol except bodies private to their holders."""
    raw = tree/'raw'
    entries = json.loads((raw/'native-entry-roles.log').read_text())['entries']
    private = {entry['symbol'] for entry in entries if entry.get('private_to_holders')}
    names = set((raw/'native-symbols.log').read_text().splitlines()) - private
    write_if_changed(tree/'inputs/native-callable-symbols.txt', ''.join(name+'\n' for name in sorted(names)))


def inventory(tree):
    """The function inventory of each Native module, for measurement."""
    for index, module in enumerate(modules(tree)):
        subprocess.run([str(tree/'compiler/split'), '--input', module, '--out',
                        str(tree/'inputs/inventory'/str(index)), '--selection-file', '/dev/null'],
                       check=True, stdout=subprocess.DEVNULL)


def recipe(tree, rung, jobs):
    """The B recipe that tools.eval.measure links and boots, as tools/aot/rung.py writes it."""
    inputs, kernel, exported = tree/'inputs', tree/'kernel', tree/'inputs/export'
    level = LEVELS.index(rung)+1
    block = inputs/'virtio-block.raw'
    if not block.is_file():
        with block.open('wb') as stream:
            stream.write(b'EBPFOS rung 1 virtio block\n')
            stream.truncate(1048576)
    workload = json.loads((ROOT/'experiments/aot/a3d'/('rung'+str(level))/'config.json').read_text())
    workload['extra_qemu_args'] = [arg.replace('/workspaces/rung1-inputs/virtio-block.raw', str(block))
                                   for arg in workload['extra_qemu_args']]
    if workload.get('filesystem_image_setup') or 'native-subsystems' in workload.get('files', {}):
        raise SystemExit(rung+': its workload inputs are not in the tree rules yet')
    boot = {key: workload[key] for key in ('workloads', 'extra_qemu_args')}
    boot.update(mode='aot', cycles=1, memory_mib=2048, timeout_seconds=180,
                native_image=str(inputs/'native.bzImage'), aot_image=str(inputs/'aot.bzImage'),
                aot_vmlinux=str(inputs/'aot.vmlinux'))
    state = {name: dict(commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=path, text=True).strip(),
                        status=subprocess.check_output(['git', 'status', '--porcelain'], cwd=path, text=True))
             for name, path in (('repository', ROOT), ('kernel', ROOT/'kernel'))}
    write_if_changed(tree/'raw/source-state.json', json.dumps(state, indent=2)+'\n')
    records = [str(p) for p in sorted(exported.glob('batch-*/objects/functions.csv'))]
    result = dict(staged=True, measurement_rung=rung,
                  definitions=[str(inputs/'inventory'/str(i)/'functions.tsv') for i in range(len(modules(tree)))],
                  census=str(tree/'units'), native_vmlinux=str(inputs/'native.vmlinux'),
                  native_source_root=str(kernel), inventory_source_root='/'.join(kernel.parts[-2:]),
                  verification_records=records, export_records=records,
                  link=dict(kernel_source=str(kernel), work=str(tree/'build'), inputs=str(inputs),
                            config=str(tree/'kernel.config'), manifest=str(exported/'bound-manifest.json'),
                            pahole=str(ROOT/'scripts/pahole-globals.sh'), link_only=True, jobs=jobs),
                  boot=boot, source_state=str(tree/'raw/source-state.json'),
                  input_scope='Persistent build tree '+str(tree)+', updated in place by tools/aot/tree.mk.')
    receipt = exported/'receipt.json'
    if receipt.is_file() and json.loads(receipt.read_text()).get('status') != 'passed':
        result['export_failures'] = str(receipt)
    write_if_changed(inputs/'measurement.json', json.dumps(result, indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['roles', 'callable', 'inventory', 'recipe'])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--rung', default='01-minimal')
    parser.add_argument('--jobs', type=int, default=16)
    args = parser.parse_args()
    tree = args.tree.resolve()
    if args.step == 'recipe':
        recipe(tree, args.rung, args.jobs)
    else:
        {'roles': roles, 'callable': callable_symbols, 'inventory': inventory}[args.step](tree)


if __name__ == '__main__':
    main()
