"""Small steps of the persistent rung tree (tools/aot/tree.mk) that need the module list."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from tools.aot.outputs import write_if_changed

ROOT = Path(__file__).resolve().parents[2]
LEVELS = ['01-minimal', '02-network', '03-filesystems', '04-isolation']


def sync(tree, kernel):
    """Use the project's one kernel source through a stable build-tree alias."""
    from tools.aot.outputs import point
    kernel = kernel.resolve()
    tree.mkdir(parents=True, exist_ok=True)
    point(tree/'kernel', kernel)


def modules(tree):
    return json.loads((tree/'inputs/source-modules.json').read_text())


def roles(tree):
    """Native entry roles from the original Native/Source planner."""
    listed = modules(tree)
    sys.stdout.flush()
    subprocess.run([str(tree/'compiler/link-units'), listed[0], str(tree/'inputs/native.vmlinux'),
                    *[arg for module in listed[1:] for arg in ('--source-module', module)]], check=True)


def components(tree):
    """Discover image-derived component closures using the Native producer inputs."""
    from runtime.link.components import Components
    import csv
    config = json.loads((ROOT/"experiments/usecases/component-composition/config.json").read_text())
    listed = modules(tree)
    def product(path):
        path = Path(path)
        stat = path.stat()
        return dict(path=str(path), bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)
    image = dict(reader_revision=subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
        kernel_revision=subprocess.check_output(['git', '-C', str(ROOT/'kernel'), 'rev-parse', 'HEAD'], text=True).strip(),
        native=product(tree/'inputs/native.vmlinux'), sources=[product(path) for path in listed],
        configuration=product(tree/'kernel.config'))
    Components.discover(listed[0], tree/'inputs/native.vmlinux',
        work=tree/'inputs', reader=tree/'compiler/link-units', source_modules=listed[1:],
        remarks=['--inline-inputs', tree/'inputs/link.json'], after_initmem=True,
        report_source='/fs/'+config['filesystem']+'/', both_scopes=True)
    for name, scope in [('components', 'global'), ('components-view', 'per-view')]:
        out = tree/'inputs'/name
        with (out/'coverage.csv').open() as stream:
            coverage = [dict(kind=row['kind'], **{key: int(value) for key, value in row.items() if key != 'kind'})
                        for row in csv.DictReader(stream)]
        subprocess.run([sys.executable, str(ROOT/'experiments/usecases/component-composition/report.py'),
            '--facts', str(out), '--image', json.dumps(image), '--out', str(out/'diagnostics')], check=True)
        print(json.dumps(dict(selection=str(out/'selection/catalog.json.gz'),
                              binding_scope=scope, image=image, coverage=coverage)), flush=True)
    generated = [tree/'inputs/discovery-resource.txt']
    for name in ('components', 'components-view'):
        out = tree/'inputs'/name
        generated.extend(out/filename for filename in ('components.csv', 'coverage.csv', 'function-sources.csv', 'selection/catalog.json.gz'))
        generated.extend((out/'diagnostics').glob('*'))
    print(json.dumps(dict(resource_receipt=str(tree/'inputs/discovery-resource.txt'),
                          output_bytes=sum(path.stat().st_size for path in generated))), flush=True)


def callable_symbols(tree):
    """Native functions a unit may call: every native symbol except bodies private to their holders."""
    raw = tree/'raw'
    entries = json.loads((raw/'native-entry-roles.log').read_text())['entries']
    private = {entry['symbol'] for entry in entries if entry.get('private_to_holders')}
    names = set((raw/'native-symbols.log').read_text().splitlines()) - private
    write_if_changed(tree/'inputs/native-callable-symbols.txt', ''.join(name+'\n' for name in sorted(names)))


def percpu_layout(tree):
    """Each per-CPU variable's offset and size in the Native image."""
    rows = [line.split() for line in subprocess.run(
        ['llvm-nm-18', '--numeric-sort', '--print-size', str(tree/'inputs/native.vmlinux')],
        check=True, capture_output=True, text=True).stdout.splitlines()]
    named = [row for row in rows if len(row) >= 3]
    start = next(int(row[0], 16) for row in named if row[-1] == '__per_cpu_start')
    end = next(int(row[0], 16) for row in named if row[-1] == '__per_cpu_end')
    lines = sorted('%s\t%d\t%s\n' % (row[-1], int(row[0], 16)-start, row[1] if len(row) == 4 else '-')
                   for row in named if start <= int(row[0], 16) < end)
    write_if_changed(tree/'inputs/percpu-layout.tsv', ''.join(lines))


def inventory(tree):
    """The function inventory of each Native module, for measurement."""
    for index, module in enumerate(modules(tree)):
        subprocess.run([str(tree/'compiler/split'), '--input', module, '--out',
                        str(tree/'inputs/inventory'/str(index)), '--selection-file', '/dev/null'],
                       check=True, stdout=subprocess.DEVNULL)


def filesystem_image(inputs):
    """The read-only ext4 volume the filesystem workload mounts; made once."""
    image = inputs/'filesystems.raw'
    if image.is_file():
        return
    fixture = inputs/'filesystem-fixture'
    fixture.mkdir(exist_ok=True)
    (fixture/'oracle.txt').write_text('EBPFOS-EXT4\n')
    partial = image.with_suffix('.new')
    subprocess.run(['/usr/sbin/mke2fs', '-q', '-t', 'ext4', '-F', '-d', str(fixture), str(partial), '32M'], check=True)
    os.replace(partial, image)

def workload_files(tree, declared):
    """Guest files the rung's workload declares, from the tree's workload products.

    runtime/measure/Makefile builds one product per declared name, so the
    recipe names the built path, and make decides whether it runs.
    """
    return {name: str(tree/'inputs/workloads'/name) for name in declared}


def configuration_rung(tree):
    """The configuration selected for this persistent tree, not a caller default."""
    path = Path(tree)/'inputs/measurement.json'
    return json.loads(path.read_text()).get('measurement_rung') if path.is_file() else None


def recipe(tree, rung, jobs, workload_path=None):
    """The B recipe consumed by tools.eval.measure after make links the image.

    A caller that states its rung wins over the tree's record, matching
    WORKLOAD's default in tools/aot/tree.mk. The tree's record is the fallback
    for a bare `make boot`. Taking the record first made a job submitted as
    `RUNG=02-network` publish rung2's numbers under rung4's label, because the
    label is what names the output directory.
    """
    rung = rung or configuration_rung(tree)
    inputs, kernel, exported = tree/'inputs', tree/'kernel', tree/'inputs/export'
    level = LEVELS.index(rung)+1
    workload_path = workload_path or ROOT/'experiments/aot/a3d'/('rung'+str(level))/'config.json'
    block = inputs/'virtio-block.raw'
    if not block.is_file():
        with block.open('wb') as stream:
            stream.write(b'EBPFOS rung 1 virtio block\n')
            stream.truncate(1048576)
    workload = json.loads(Path(workload_path).read_text())
    workload['extra_qemu_args'] = [arg.replace('/workspaces/store/trees/edit-loop-native/inputs/', str(inputs)+'/')
                                   for arg in workload['extra_qemu_args']]
    files = workload_files(tree, workload.get('files', {}))
    if workload.get('filesystem_image_setup'):
        filesystem_image(inputs)
    boot = {key: workload[key] for key in ('workloads', 'extra_qemu_args')}
    if files:
        boot['files'] = files
    boot.update(mode='aot', cycles=1, memory_mib=2048, timeout_seconds=180,
                native_image=str(inputs/'native.bzImage'), aot_image=str(inputs/'aot.bzImage'),
                aot_vmlinux=str(inputs/'aot.vmlinux'))
    state = {name: dict(commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=path, text=True).strip(),
                        status=subprocess.check_output(['git', 'status', '--porcelain'], cwd=path, text=True))
             for name, path in (('repository', ROOT), ('kernel', ROOT/'kernel'))}
    write_if_changed(tree/'raw/source-state.json', json.dumps(state, indent=2)+'\n')
    active = json.loads((exported/'batches.json').read_text()) if (exported/'batches.json').is_file() else \
        sorted(path.parent.parent.name for path in exported.glob('batch-*/objects/functions.csv'))
    records = [str(exported/label/'objects/functions.csv') for label in active
               if (exported/label/'objects/functions.csv').is_file()]
    result = dict(staged=True, measurement_rung=rung,
                  definitions=[str(inputs/'inventory'/str(i)/'functions.tsv') for i in range(len(modules(tree)))],
                  census=str(tree/'units'), native_vmlinux=str(inputs/'native.vmlinux'),
                  native_source_root=str(kernel), inventory_source_root='/'.join(kernel.parts[-2:]),
                  verification_records=records, export_records=records,
                  # The verifier's verdicts are a label the measurement joins to
                  # the image's placement by name (tools/eval/measure.py), never
                  # a byte of the image: this manifest is where they come from.
                  verdicts=str(exported/'manifest.json'),
                  boot=boot, source_state=str(tree/'raw/source-state.json'), tree=str(tree),
                  input_scope='Persistent build tree '+str(tree)+', updated in place by tools/aot/tree.mk.')
    receipt = exported/'receipt.json'
    if receipt.is_file() and json.loads(receipt.read_text()).get('status') != 'passed':
        result['export_failures'] = str(receipt)
    write_if_changed(inputs/'measurement.json', json.dumps(result, indent=2)+'\n')


def live_workers(memory_mib=6144, reserve_mib=12*1024):
    """Concurrent live guests this host can hold: available memory less the
    reserve, one guest each; never fewer than one. The size is the live guest's
    own (experiments/measure/live_transaction.py:GUEST_MIB), which the census
    measured for this image."""
    available = next(int(line.split()[1])//1024 for line in Path('/proc/meminfo').read_text().splitlines()
                     if line.startswith('MemAvailable:'))
    return max(1, (available-reserve_mib)//memory_mib)


def live_config(tree, census=None):
    """measurement.json plus the live transaction (experiments/measure/live_transaction.py).

    `census` is the census whose verdicts the plan names. Without it the plan
    says `auto` for every definition, which makes each live guest re-run the
    verifier (see experiments/measure/live_transaction.py:census_tiers).
    """
    from experiments.measure import live_transaction
    result = json.loads((tree/'inputs/measurement.json').read_text())
    outputs = [dict(file='during.txt')]
    # One piece must fit a guest's measured load ceiling, or its own OOM killer
    # takes image-link before it publishes: 11-15 lost whole pieces at --split 2
    # (2,009-entry batches cut in half, 1,004 per piece, against a ceiling of
    # about 150 loads). The split covers the largest batch, so no batch's piece
    # exceeds the ceiling.
    largest = max(len((tree/'inputs/export'/label/'image.tsv').read_text().splitlines())
                  for label in json.loads((tree/'inputs/export/batches.json').read_text()))
    split = -(-largest // live_transaction.GUEST_LOAD_CEILING)
    result['live'] = dict(
        command=[sys.executable, str(ROOT/'experiments/measure/live_transaction.py'),
                 '--tree', str(tree), '--raw', '{raw}', '--split', str(split),
                 '--progress', '--timeout', '1800',
                 '--workers', str(live_workers(memory_mib=live_transaction.GUEST_MIB))]
                + (['--census', str(census)] if census else []),
        native_arm='native', arms=dict(runtime='runtime', aot='aot'),
        outputs=outputs, runtime_outputs=outputs)
    write_if_changed(tree/'inputs/measurement-live.json', json.dumps(result, indent=2)+'\n')


def config(tree, kernel, rung, extra=()):
    """The rung's configuration as this tree's kernel.config.

    A switch changes kernel.config's bytes, and every lowering stage edge
    depends on that file, so the tree lowers its units under the new one.
    """
    from tools.aot.outputs import write_if_changed
    from tools.aot.rung import configure, level_fragments
    made = configure(kernel, tree/'raw'/('config-'+rung), level_fragments(rung, extra))
    write_if_changed(tree/'kernel.config', made.read_text())
    record = tree/'inputs/measurement.json'
    record.parent.mkdir(parents=True, exist_ok=True)
    saved = json.loads(record.read_text()) if record.is_file() else {}
    write_if_changed(record, json.dumps(dict(saved, measurement_rung=rung), indent=2)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['sync', 'roles', 'callable', 'inventory', 'percpu-layout', 'recipe', 'live-config', 'config', 'components', 'rung'])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--rung')
    parser.add_argument('--workload', type=Path, help="the rung's workload; default experiments/aot/a3d/rungN/config.json")
    parser.add_argument('--jobs', type=int, default=16)
    parser.add_argument('--census', type=Path,
                        help='the census whose verdicts a live plan names (live-config)')
    parser.add_argument('--extra-fragment', action='append', default=[],
                        help='a Kconfig fragment merged after the rung\'s own; '
                             'one extra file varies a symbol without '
                             'redefining the rung')
    args = parser.parse_args()
    tree = args.tree.resolve()
    if args.step == 'sync':
        sync(tree, args.kernel)
    elif args.step == 'config':
        selected = args.rung or configuration_rung(tree)
        if not selected:
            parser.error('set --rung when configuring a new tree')
        config(tree, args.kernel, selected, args.extra_fragment)
    elif args.step == 'recipe':
        recipe(tree, args.rung, args.jobs, args.workload)
    elif args.step == 'live-config':
        live_config(tree, args.census)
    elif args.step == 'rung':
        print(configuration_rung(tree) or '')
    else:
        {'roles': roles, 'callable': callable_symbols, 'inventory': inventory,
         'percpu-layout': percpu_layout, 'components': components}[args.step](tree)


if __name__ == '__main__':
    main()
