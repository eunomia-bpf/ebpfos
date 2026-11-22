"""Small steps of the persistent rung tree (tools/aot/tree.mk) that need the module list."""
import argparse
import json
import os
import subprocess
import sys
import time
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


def sections_table(tree):
    """Each function's section in the Native object, as a fact make can compare.

    Packaging reads only this out of `native.o`: the walk that names a
    definition's entry section and the sections a source function came from.
    The object's mtime therefore stood for the whole corpus's freshness, and a
    verifier edit - which relinks the object and changes nothing here -
    re-packaged all 71,948 units (operator, 2026-11-18: "verifier 要确保不允许
    重新编译"). This table is the fact itself: equal bytes keep their file and
    time, so a relink that adds no section wakes nothing, and a real section
    change still does.
    """
    from tools.aot.elf import ELF
    image = ELF(tree/'inputs/native.o')
    rows = {}
    for _, name, section, _, _ in image.functions():
        rows.setdefault(name, []).append(image.sections[section].name)
    write_if_changed(tree/'inputs/native-sections.tsv',
                     ''.join('%s\t%s\n' % (name, ';'.join(sorted(set(sections))))
                             for name, sections in sorted(rows.items())))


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


def recipe(tree, rung, jobs, workload_path=None, census=None):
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
                  # a byte of the image. A named census supplies verifier
                  # verdicts; the export manifest supplies remaining labels.
                  verdicts=str(census if census is not None else exported/'manifest.json'),
                  verdict_fallback=str(exported/'manifest.json'),
                  # `verification_census` is the same census read as the
                  # build-time half of number 4: measure.py's verification_rows
                  # reads its entries.csv, where `verdicts` alone only labels
                  # the image's placement. Without it the build-time stage
                  # publishes a blank `verified` (2026-11-20, 02-network). The
                  # key must be absent, not empty, when no census is named: a
                  # resume then lets a supplied --verification-census through.
                  **({'verification_census': str(census)} if census is not None else {}),
                  boot=boot, source_state=str(tree/'raw/source-state.json'), tree=str(tree),
                  input_scope='Persistent build tree '+str(tree)+', updated in place by tools/aot/tree.mk.')
    receipt = exported/'receipt.json'
    if receipt.is_file() and json.loads(receipt.read_text()).get('status') != 'passed':
        result['export_failures'] = str(receipt)
    write_if_changed(inputs/'measurement.json', json.dumps(result, indent=2)+'\n')


def live_workers(memory_mib=6144, reserve_mib=12*1024):
    """Concurrent live guests this host can hold: available memory less the
    reserve, one guest each; never fewer than one. The size is the live guest's
    own (tools/eval/live_transaction.py:GUEST_MIB), which the census
    measured for this image."""
    available = next(int(line.split()[1])//1024 for line in Path('/proc/meminfo').read_text().splitlines()
                     if line.startswith('MemAvailable:'))
    return max(1, (available-reserve_mib)//memory_mib)


def live_config(tree, census=None):
    """measurement.json plus the live transaction (tools/eval/live_transaction.py).

    `census` is the census whose verdicts the plan names. Without it the plan
    says `auto` for every definition, which makes each live guest re-run the
    verifier (see tools/eval/live_transaction.py:census_tiers).
    """
    from tools.eval import live_transaction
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
        function_events_position=3,
        command=[sys.executable, '-m', 'tools.eval', 'live',
                 '--tree', str(tree), '--raw', '{raw}', '--split', str(split),
                 '--progress', '--timeout', '1800',
                 '--workers', str(live_workers(memory_mib=live_transaction.GUEST_MIB))]
                + (['--census', str(census)] if census else []),
        native_arm='native', arms=dict(runtime='runtime', aot='aot'),
        outputs=outputs, runtime_outputs=outputs)
    if census and (Path(census)/'entries.csv').is_file():
        # Number 4's build-time half is read from the census's own
        # entries.csv (measure.py:verification_rows); `verdicts` only labels
        # placement in the live plan. This rung's census is measured after its
        # boot, so measurement.json -- written by recipe, before that census
        # existed -- cannot name it, and a live publish without this key
        # publishes a blank `verified` (02-network, 11-19). A fallback export
        # directory has no entries.csv and stays as the caller named it.
        result['verification_census'] = str(census)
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


def step_times(path):
    """Read tree_steps.sh's own record: "target=NAME rc=N seconds=N start=N"."""
    steps = []
    path = Path(path)
    if not path.is_file():
        return steps
    for line in path.read_text().splitlines():
        fields = dict(field.split('=', 1) for field in line.split() if '=' in field)
        if 'target' not in fields and line.split() and '=' not in line.split()[0]:
            fields['target'] = line.split()[0]
        if 'target' not in fields or 'rc' not in fields:
            continue
        steps.append(dict(target=fields['target'], rc=int(fields['rc']), seconds=float(fields['seconds'])))
    return steps


def wait_for_marker(marker, timeout, interval=30):
    """Wait until `marker` exists; (found, polls, seconds) for the record."""
    started, polls = time.monotonic(), 0
    while not marker.exists():
        elapsed = time.monotonic()-started
        remaining = timeout-elapsed if timeout else None
        if remaining is not None and remaining <= 0:
            return False, polls, round(elapsed, 1)
        polls += 1
        time.sleep(interval if remaining is None else min(interval, remaining))
    return True, polls, round(time.monotonic()-started, 1)


def wait_and_build(tree, rung, marker, out, timeout=0, jobs=16, targets=('config', 'boot'), wait_only=False,
                   kernel_revision=None, retained_census=False, census=None):
    """Build one rung once the measurements reading the current image are done.

    The tree holds one image and one base at a time (operator, 2026-11-11), so
    a rung switch must wait until the measurements that read the current image
    have finished. `marker` is a file, not a queue dependency: a queued
    `--after` follows a job id, and the measurements are several jobs whose
    last one is not known when this is queued. The wait and every step's
    outcome go to `out/wait.json`, written before the first poll so a waiting
    build is distinguishable from a stuck one.

    The marker records an instant, not a state: once written it stays, so a
    second round needs its own marker path or it will not wait at all.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    state = dict(rung=rung, marker=str(marker), tree=str(tree), targets=list(targets),
                 commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                 kernel=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT/'kernel', text=True).strip(),
                 started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    state['wait'] = dict(found=False, polls=0, waited_seconds=0.0, state='waiting')
    write_if_changed(out/'wait.json', json.dumps(state, indent=2)+'\n')
    found, polls, seconds = wait_for_marker(Path(marker), timeout)
    state['wait'] = dict(found=found, polls=polls, waited_seconds=seconds)
    write_if_changed(out/'wait.json', json.dumps(state, indent=2)+'\n')
    print('waited %s seconds, marker found %s' % (seconds, found), flush=True)
    if not found:
        print('marker did not appear: a rung switch now would take the image the measuring '
              'lane is still reading', flush=True)
        return 3
    if kernel_revision:
        code = subprocess.call(['git', '-C', str(ROOT/'kernel'), 'checkout', '--detach', kernel_revision], cwd=ROOT)
        if code:
            return code
        state['kernel'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT/'kernel', text=True).strip()
        write_if_changed(out/'wait.json', json.dumps(state, indent=2)+'\n')
    if wait_only:
        return 0
    if retained_census:
        command = ['make', '-f', 'tools/aot/tree.mk', '-o', 'native', '-o', 'verified-inputs',
                   '-o', 'aot', '-o', 'boot', 'T='+str(tree), 'RUNG='+rung, 'JOBS='+str(jobs),
                   'CENSUS_DIR='+str(census or out/'census'), 'verified-census']
        # This preview happens after the retained kernel checkout. Omitting the
        # aggregate input target leaves its entire build graph untouched.
        with (out/'make-n.log').open('w') as stream:
            preview = subprocess.call([command[0], '-n', *command[1:]], cwd=ROOT,
                                      stdout=stream, stderr=subprocess.STDOUT)
        words = [line.split() for line in (out/'make-n.log').read_text().splitlines()]
        state['make_preview'] = dict(command=[command[0], '-n', *command[1:]], returncode=preview,
            build_lines={word: sum(bool(row) and row[0] == word for row in words)
                         for word in ('CC', 'LD', 'AR')})
        write_if_changed(out/'wait.json', json.dumps(state, indent=2)+'\n')
        print('retained make preview '+json.dumps(state['make_preview']), flush=True)
        if preview:
            return preview
        return subprocess.call(command, cwd=ROOT)
    # The rung switch and the build through the tree's one image entry point,
    # so no lane carries a second copy of the target loop. The steps' rc and
    # wall time are read back from the record tree_steps.sh writes.
    started = time.time()
    code = subprocess.call(['sh', str(ROOT/'experiments/edit-loop/pipeline_run.sh'),
                            str(tree), str(out), '--rung', rung, '--jobs', str(jobs), *targets], cwd=str(ROOT))
    state['steps'] = step_times(out/'times.txt') or [
        dict(target=target, rc=code, seconds=None) for target in targets]
    write_if_changed(out/'wait.json', json.dumps(state, indent=2)+'\n')
    for step in state['steps']:
        print('target=%s rc=%s' % (step['target'], step['rc']), flush=True)
    print('steps finished in %.1f s, rc %d' % (time.time()-started, code), flush=True)
    return code


def live_in_window(tree, rung, raw=None, census=None, verdicts=None, verdict_fallback=None,
                   out=None, jobs=16, resume_live=False, function_events=None):
    """Run a rung's live transaction inside the image the rung just built.

    A rung is one image at a time, so its live transaction must run before the
    next rung's `config` replaces the image. `make ... live` does that, but
    its `live: boot` prerequisite rebuilds and re-boots a tree the caller
    already booted, doubling every rung's wall time. This runs the same two
    commands `live` runs -- live-config, then tools.eval.measure -- in the
    boot's own raw folder, so the six numbers come out of one attempt and one
    image. The folder is the one the rung's own `boot` target published, read
    from the rung's latest report rather than a caller path, since `boot`
    stamps its raw with a fresh timestamp on every run.
    """
    out = Path(out) if out else ROOT/'experiments/measure'
    if raw is None:
        reports = sorted((out/'rungs'/rung).glob('????-??-??*/result.json'),
                         key=lambda path: json.loads(path.read_text())['timestamp'])
        if not reports:
            print('%s has no measured attempt to run a live transaction in' % rung, flush=True)
            return 2
        raw = Path(json.loads(reports[-1].read_text())['raw'])
    raw = Path(raw).resolve()
    print('live transaction in the boot raw %s' % raw, flush=True)
    steps = []

    def step(name, command, **kwargs):
        started = time.time()
        print('%s: %s' % (name, ' '.join(map(str, command))), flush=True)
        code = subprocess.call([str(argument) for argument in command], cwd=str(ROOT), **kwargs)
        steps.append(dict(step=name, rc=code, seconds=round(time.time()-started, 1)))
        write_if_changed(raw/'live-in-window.json', json.dumps(steps, indent=2)+'\n')
        return code

    # The plan's tier column decides whether a guest runs the verifier at all,
    # so it is never left to the export's `auto`. A rung's own export
    # directory is the record of the tier each body was admitted at; the
    # manifest beside the batches is not, because the image-link path writes
    # it and labels every admitted body `trusted` (it cost the isolation row
    # its verified column). Offline, a census or manifest may be named.
    if census is not None:
        verdicts = verdicts or census
        verdict_fallback = verdict_fallback or tree/'inputs/export/manifest.json'
    census = Path(census) if census else tree/'inputs/export'
    if step('live-config', [sys.executable, '-m', 'tools.aot.tree', 'live-config',
                            '--tree', str(tree), '--census', str(census)]):
        return 1
    if resume_live:
        path = tree/'inputs/measurement-live.json'
        content = json.loads(path.read_text())
        if '--resume' not in content['live']['command']:
            content['live']['command'].append('--resume')
        write_if_changed(path, json.dumps(content, indent=2)+'\n')
    if not (raw/'boot.json').is_file():
        print('no boot in %s: the live transaction has no oracle to compare with' % raw, flush=True)
        return 2
    # --resume finishes the boot's own attempt: every stage whose command is
    # unchanged is reused from that raw, and the live stage -- which that
    # attempt did not have -- runs and is published into the same report. A
    # fresh run would re-boot the same image and file the boot a second time.
    from tools.eval.cli import command
    from tools.eval.function_table import event_journal
    measure = [*command(ROOT/'tools/eval/measure.py',
                        function_events=function_events or event_journal()),
               '--config', str(tree/'inputs/measurement-live.json'),
               '--out', str(out), '--rung', rung, '--resume']
    if verdicts:
        measure += ['--verdicts', str(verdicts)]
    if verdict_fallback:
        measure += ['--verdict-fallback', str(verdict_fallback)]
    return step('live', measure, env=dict(os.environ, JOBS=str(jobs)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['sync', 'roles', 'callable', 'inventory', 'sections', 'percpu-layout', 'recipe',
                                         'live-config', 'config', 'components', 'rung',
                                         'wait-and-build', 'live-in-window'])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--rung')
    parser.add_argument('--workload', type=Path, help="the rung's workload; default experiments/aot/a3d/rungN/config.json")
    parser.add_argument('--jobs', type=int, default=16)
    parser.add_argument('--census', type=Path,
                        help='the census whose verdicts the recipe or live plan names')
    parser.add_argument('--wait-for', type=Path, help='marker a rung switch waits for (wait-and-build)')
    parser.add_argument('--timeout', type=int, default=0,
                        help='seconds to wait for the marker; 0 waits without limit')
    parser.add_argument('--wait-only', action='store_true', help='wait without creating a second make entry')
    parser.add_argument('--kernel-revision', help='select the retained image kernel after its restore marker appears')
    parser.add_argument('--retained-census', action='store_true',
                        help='after restore/checkout, preview then run census with native/input/image build targets omitted')
    parser.add_argument('--out', type=Path, help='record folder (wait-and-build) or measure root (live-in-window)')
    parser.add_argument('--measure-targets', default='config,boot',
                        help='wait-and-build steps, comma separated')
    parser.add_argument('--raw', type=Path, help="the boot's raw folder (live-in-window)")
    parser.add_argument('--verdicts', type=Path,
                        help='verdict record the measurement labels bodies with (live-in-window)')
    parser.add_argument('--verdict-fallback', type=Path,
                        help='second verdict record for definitions the first never answered')
    parser.add_argument('--resume-live', action='store_true',
                        help='continue completed pieces of this same installed-image live run')
    parser.add_argument('--function-events', type=Path, help='receipt event journal for measurement')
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
        config(tree, args.kernel, selected, args.extra_fragment)
    elif args.step == 'recipe':
        recipe(tree, args.rung, args.jobs, args.workload, args.census)
    elif args.step == 'live-config':
        live_config(tree, args.census)
    elif args.step == 'rung':
        print(configuration_rung(tree) or '')
    elif args.step == 'wait-and-build':
        return wait_and_build(tree, args.rung, args.wait_for, args.out, timeout=args.timeout,
                              jobs=args.jobs, targets=tuple(args.measure_targets.replace(',', ' ').split()),
                              wait_only=args.wait_only, kernel_revision=args.kernel_revision,
                              retained_census=args.retained_census, census=args.census)
    elif args.step == 'live-in-window':
        return live_in_window(tree, args.rung, raw=args.raw, census=args.census, verdicts=args.verdicts,
                              verdict_fallback=args.verdict_fallback, out=args.out, jobs=args.jobs,
                              resume_live=args.resume_live, function_events=args.function_events)
    else:
        {'roles': roles, 'callable': callable_symbols, 'inventory': inventory,
         'sections': sections_table, 'percpu-layout': percpu_layout,
         'components': components}[args.step](tree)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
