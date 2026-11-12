"""Small steps of the persistent rung tree (tools/aot/tree.mk) that need the module list."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from tools.aot.outputs import write_if_changed

ROOT = Path(__file__).resolve().parents[2]
LEVELS = ['01-minimal', '02-network', '03-filesystems', '04-isolation', '05-bpf', '06-full']


def sync(tree, kernel):
    """Use Git's delta, including restored dirty paths, rather than scan the tree."""
    kernel = kernel.resolve()
    destination = tree/'kernel'
    state_path = tree/'sync.json'
    previous = json.loads(state_path.read_text()) if state_path.is_file() else {}

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=kernel)

    def paths(*args):
        return {os.fsdecode(path) for path in git(*args).split(b'\0') if path}

    head = git('rev-parse', 'HEAD').decode().strip()
    dirty = paths('diff', '--name-only', '--no-renames', '-z', 'HEAD')
    dirty |= paths('ls-files', '--others', '--exclude-standard', '-z')
    signatures = {}
    for name in sorted(dirty):
        try:
            stat = (kernel/name).lstat()
            signatures[name] = [stat.st_mode, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]
        except FileNotFoundError:
            signatures[name] = None
    state = dict(kernel=str(kernel), head=head, dirty=signatures)
    destination.mkdir(parents=True, exist_ok=True)
    command = ['rsync', '-rlcp']
    if previous.get('kernel') != str(kernel):
        # Adopt the existing rsync tree once. Subsequent syncs only inspect
        # Git's changed paths; no generated build output is removed.
        subprocess.run([*command, '--delete', '--exclude=.git', str(kernel)+'/',
                        str(destination)+'/'], check=True)
    else:
        old_dirty = previous['dirty']
        changed = paths('diff', '--name-only', '--no-renames', '-z', previous['head'], head)
        changed |= dirty | set(old_dirty)
        changed = {name for name in changed if name not in old_dirty or
                   name not in signatures or old_dirty[name] != signatures[name]}
        present = []
        for name in sorted(changed):
            source, target = kernel/name, destination/name
            if source.exists() or source.is_symlink():
                present.append(name)
            elif target.exists() or target.is_symlink():
                aside = tree/'raw/kernel-removed'/head/name
                aside.parent.mkdir(parents=True, exist_ok=True)
                os.replace(target, aside)
        if present:
            subprocess.run([*command, '--from0', '--files-from=-', str(kernel)+'/',
                            str(destination)+'/'], input=b''.join(os.fsencode(name)+b'\0'
                                                                 for name in present), check=True)
    if state != previous:
        write_if_changed(state_path, json.dumps(state, indent=2)+'\n')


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


def recipe(tree, rung, jobs, workload_path=None):
    """The B recipe consumed by tools.eval.measure after make links the image."""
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
                  boot=boot, source_state=str(tree/'raw/source-state.json'), tree=str(tree),
                  input_scope='Persistent build tree '+str(tree)+', updated in place by tools/aot/tree.mk.')
    receipt = exported/'receipt.json'
    if receipt.is_file() and json.loads(receipt.read_text()).get('status') != 'passed':
        result['export_failures'] = str(receipt)
    write_if_changed(inputs/'measurement.json', json.dumps(result, indent=2)+'\n')


def live_workers(memory_mib=4096, reserve_mib=12*1024):
    """Concurrent live guests this host can hold: available memory less the
    reserve, one guest each; never fewer than one."""
    available = next(int(line.split()[1])//1024 for line in Path('/proc/meminfo').read_text().splitlines()
                     if line.startswith('MemAvailable:'))
    return max(1, (available-reserve_mib)//memory_mib)


def live_config(tree):
    """measurement.json plus the live transaction (experiments/measure/live_transaction.py)."""
    result = json.loads((tree/'inputs/measurement.json').read_text())
    outputs = [dict(file='during.txt')]
    result['live'] = dict(
        command=[sys.executable, str(ROOT/'experiments/measure/live_transaction.py'),
                 '--tree', str(tree), '--raw', '{raw}', '--split', '2',
                 '--workers', str(live_workers())],
        native_arm='native', arms=dict(runtime='runtime', aot='aot'),
        outputs=outputs, runtime_outputs=outputs)
    write_if_changed(tree/'inputs/measurement-live.json', json.dumps(result, indent=2)+'\n')


def config(tree, kernel, rung):
    """The rung's configuration as this tree's kernel.config.

    A switch changes kernel.config's bytes, and every lowering stage edge
    depends on that file, so the tree lowers its units under the new one.
    """
    from tools.aot.outputs import write_if_changed
    from tools.aot.rung import configure, level_fragments
    made = configure(kernel, tree/'raw'/('config-'+rung), level_fragments(rung))
    write_if_changed(tree/'kernel.config', made.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['sync', 'roles', 'callable', 'inventory', 'percpu-layout', 'recipe', 'live-config', 'config', 'components'])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--rung', default='01-minimal')
    parser.add_argument('--workload', type=Path, help="the rung's workload; default experiments/aot/a3d/rungN/config.json")
    parser.add_argument('--jobs', type=int, default=16)
    args = parser.parse_args()
    tree = args.tree.resolve()
    if args.step == 'sync':
        sync(tree, args.kernel)
    elif args.step == 'config':
        config(tree, args.kernel, args.rung)
    elif args.step == 'recipe':
        recipe(tree, args.rung, args.jobs, args.workload)
    elif args.step == 'live-config':
        live_config(tree)
    else:
        {'roles': roles, 'callable': callable_symbols, 'inventory': inventory,
         'percpu-layout': percpu_layout, 'components': components}[args.step](tree)


if __name__ == '__main__':
    main()
