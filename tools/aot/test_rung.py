"""A rung uses one Kbuild directory; output tests do not require a timing clock."""
import gzip
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from tools import toolchain
from tools.aot import rung
from tools.eval.whole_image import image_workloads as boot
from tools.eval.measure import run_step


def function_inputs(arguments):
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    options = parser.parse_args(arguments)
    return json.loads(options.config.read_text()), options.out


@pytest.mark.function_check
@pytest.mark.guest
@pytest.mark.parametrize('level', range(1, 7))
def test_rung_source_compiles_and_loads(tmp_path, guest_arguments, level):
    config, output = function_inputs(guest_arguments)
    case = config['rungs'][str(level)]
    # The prepared transaction must consume this compilation's objects. A
    # saved compilation receipt or an unrelated smoke object cannot replace it.
    if not case.get('compile_and_load'):
        pytest.fail('IMAGE: no production compile-to-load workload recipe for '+case['name'])
    recipe = case['compile_and_load']
    raw = output / ('compile-'+case['name'])
    raw.mkdir(parents=True, exist_ok=True)
    raw = raw.resolve()
    if recipe.get('image_inputs'):
        image_inputs = Path(recipe['image_inputs'])
        image_inputs.mkdir(parents=True, exist_ok=True)
        native_inputs = Path(recipe['native_inputs'])
        for name in ('native.o', 'native.vmlinux'):
            shutil.copy2(native_inputs/name, image_inputs/name)
        flags = native_inputs/'native-kcflags.txt'
        if flags.is_file():
            shutil.copy2(flags, image_inputs/flags.name)
    work = tmp_path/'build'
    work.mkdir(exist_ok=True)
    for index, command in enumerate(recipe['commands']):
        command = [argument.replace('{work}', str(work)).replace('{raw}', str(raw))
                   for argument in command]
        run_step(raw, str(index), command, resume=True, minimum_memory=12)


@pytest.mark.function_check
@pytest.mark.guest
@pytest.mark.parametrize('level', range(1, 7))
def test_rung_aot_boot_matches_native(tmp_path, guest_arguments, level):
    config, output = function_inputs(guest_arguments)
    case = config['rungs'][str(level)]
    raw = output/('link-'+case['name'])
    raw.mkdir(parents=True, exist_ok=True)
    for index, command in enumerate(case.get('aot_build', [])):
        command = [argument.replace('{raw}', str(raw.resolve())) for argument in command]
        run_step(raw, str(index), command, minimum_memory=12)
    recipe = json.loads(Path(case['config']).read_text())
    if case.get('aot_image'):
        recipe['aot_image'] = case['aot_image']
    recipe.setdefault('aot_image', str(Path(recipe['inputs'])/'aot.bzImage'))
    # Let the guest runner report missing images and real boot/workload errors.
    boot.run({**recipe, 'mode': 'jit', 'cycles': 1},
             output/('boot-'+case['name']), tmp_path/'boots')


@pytest.mark.function_check
@pytest.mark.guest
def test_full_configuration_aot_boot(tmp_path, guest_arguments):
    config, output = function_inputs(guest_arguments)
    supplied = config['full_build']
    raw = output/'full-configuration'
    raw.mkdir(parents=True, exist_ok=True)
    # Keep the accepted producer read-only; relink its Native inputs with
    # current main through the normal Kbuild/objtool/BTF/compression path.
    inputs = tmp_path/'full-inputs'
    inputs.mkdir()
    for name in ('native.o', 'native.vmlinux', 'native-kcflags.txt'):
        (inputs/name).symlink_to((Path(supplied['inputs'])/name).resolve())
    with (raw/'build.log').open('w') as log:
        subprocess.run([sys.executable, '-m', 'tools.aot.build',
                        '--kernel-source', str(rung.ROOT/'kernel'),
                        '--work', supplied['work'], '--inputs', str(inputs),
                        '--config', supplied['config'], '--jobs', str(supplied.get('jobs', 2)),
                        '--manifest', config['full_link']['manifest'],
                        '--pahole', supplied['pahole'], '--link-only'],
                       cwd=rung.ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    recipe = config['full_configuration']
    if isinstance(recipe, str):
        recipe = json.loads(Path(recipe).read_text())
    boot.run({**recipe, 'aot_image': str(inputs/'aot.bzImage'), 'cycles': 1},
             raw, tmp_path/'boots')


@pytest.mark.function_check
@pytest.mark.guest
def test_native_aot_performance_baseline(tmp_path, guest_arguments):
    config, output = function_inputs(guest_arguments)
    recipe = dict(config['performance'])
    recipe.setdefault('cycles', 1)
    _, timings = boot.run(recipe, output/'performance', tmp_path/'boots')
    assert {row['arm'] for row in timings} == {'native', *recipe.get('aot_images', {'aot': None})}
    assert {row['cycle'] for row in timings} == set(range(recipe['cycles']))
    assert all(row['nanoseconds'] != '' for row in timings)


@pytest.mark.guest
def test_virtio_console_bytes_match_native_and_aot(tmp_path, guest_arguments):
    config, raw = function_inputs(guest_arguments)
    raw = raw.resolve()
    raw.mkdir(parents=True,exist_ok=True)
    (raw/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    boot.run({**config, 'cycles': 1}, raw, tmp_path/'boots')
    for arm in ['native','aot']:
        console=raw/f'00-{arm}-chardev-rungconsole.bytes'
        assert console.read_bytes()==config.get('expected_console_bytes','EBPFOS-VIRTIO-CONSOLE').encode(),arm


@pytest.mark.parametrize('level', [1, 2, 3, 4])
def test_rung_enables_requested_features_in_kernel_kconfig(tmp_path, level):
    # tinyconfig disables the enclosing menu. Requesting only VIRTIO_PCI
    # silently loses the transport while the leaf drivers remain enabled.
    fragments = [rung.ROOT/'configs/busybox-minimal.config',
                 rung.ROOT/'configs/aot-minimal.config']
    if level >= 2:
        fragments.append(rung.ROOT/'configs/aot-network.config')
    if level >= 3:
        fragments.append(rung.ROOT/'configs/aot-filesystems.config')
    if level >= 4:
        fragments.append(rung.ROOT/'configs/aot-isolation.config')
    config = rung.configure(rung.ROOT/'kernel', tmp_path/'build', fragments)
    resolved = set(config.read_text().splitlines())
    for name in ('64BIT', 'LTO_CLANG_FULL', 'KALLSYMS', 'KALLSYMS_ALL', 'BINFMT_ELF', 'BLK_DEV_INITRD',
                 'PRINTK', 'TTY', 'VIRTIO_PCI', 'VIRTIO_CONSOLE', 'VIRTIO_BLK',
                 'BPF_EVENTS', 'KPROBE_EVENTS', 'MODULES',
                 'EBPFOS_ENTRY_LINK', 'STACKTRACE', 'UNWINDER_ORC'):
        assert 'CONFIG_'+name+'=y' in resolved, name
    # Opening ACPI for virtual CPU discovery must not select its ordinary
    # optional hardware drivers or debug output.
    assert 'CONFIG_ACPI_BATTERY=y' not in resolved
    assert 'CONFIG_ACPI_DEBUG=y' not in resolved
    for name in ('NET', 'INET', 'UNIX', 'NETDEVICES', 'NET_CORE', 'VIRTIO_NET'):
        assert ('CONFIG_'+name+'=y' in resolved) == (level >= 2), name
    for name in ('EXT4_FS', 'OVERLAY_FS'):
        assert ('CONFIG_'+name+'=y' in resolved) == (level >= 3), name
    for name in ('CGROUPS', 'NAMESPACES', 'UTS_NS', 'SYSVIPC', 'IPC_NS',
                 'USER_NS', 'PID_NS', 'NET_NS'):
        assert ('CONFIG_'+name+'=y' in resolved) == (level >= 4), name
    assert {'CONFIG_PROC_FS=y', 'CONFIG_SYSFS=y', 'CONFIG_TMPFS=y'} <= resolved


def test_compile_to_load_recipe_consumes_current_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr('tools.eval.measure.memory_record', lambda *args: None)
    small = tmp_path/'small'
    small.mkdir()
    run_step(small, 'control', [sys.executable, '-c', 'pass'])
    work = tmp_path/'build'
    work.mkdir()
    blocker = tmp_path/'unavailable'
    blocker.touch()
    calls = tmp_path/'source-calls'
    config = tmp_path/'config.json'
    runtime = tmp_path/'runtime.json'
    image = tmp_path/'image'
    runtime.write_text(json.dumps({'inputs': str(tmp_path), 'aot_image': str(image)}))
    config.write_text(json.dumps({'rungs': {'1': {'name': 'fixture', 'config': str(runtime), 'compile_and_load': {
        'commands': [
            [sys.executable, '-c',
             'from pathlib import Path; import sys; Path(sys.argv[1]).write_text("fresh"); '
             'p=Path(sys.argv[2]); p.write_text(p.read_text()+"compile\\n" if p.exists() else "compile\\n")',
             '{work}/compiled', str(calls)],
            [sys.executable, '-c',
             'from pathlib import Path; import sys; print(Path(sys.argv[1]).read_text()); '
             'raise SystemExit(7 if Path(sys.argv[2]).exists() else 0)',
             '{work}/compiled', str(blocker)]]}, 'aot_build': [[sys.executable, '-c',
             'from pathlib import Path; import sys; Path(sys.argv[2]).write_bytes(Path(sys.argv[1]).read_bytes())',
             str(work/'compiled'), str(image)]]}}}))
    boots = []
    def consume(recipe, raw, scratch):
        boots.append(recipe)
        assert Path(recipe['aot_image']).read_text() == 'fresh'
        prepared = raw.parent/'compile-fixture'
        assert (prepared/'1.log').read_text().strip() == 'fresh'
        assert json.loads((prepared/'0-status.json').read_text())['returncode'] == 0
        assert json.loads((raw.parent/'link-fixture/0-status.json').read_text())['returncode'] == 0
    monkeypatch.setattr(boot, 'run', consume)
    with pytest.raises(RuntimeError, match='1 exited 7'):
        test_rung_source_compiles_and_loads(tmp_path, ['--config', str(config),
                                                   '--out', str(tmp_path/'raw')], 1)
    assert calls.read_text() == 'compile\n'
    blocker.unlink()
    test_rung_source_compiles_and_loads(tmp_path, ['--config', str(config),
                                               '--out', str(tmp_path/'raw')], 1)
    assert calls.read_text() == 'compile\n'
    previous = tmp_path/'raw/compile-fixture/1-previous-000/1-status.json'
    assert json.loads(previous.read_text())['returncode'] == 7
    assert not boots
    assert not image.exists()
    test_rung_aot_boot_matches_native(tmp_path, ['--config', str(config),
                                              '--out', str(tmp_path/'raw')], 1)
    assert len(boots) == 1


@pytest.mark.parametrize('timed', [False, True])
def test_clock_requirement_follows_actual_workload(tmp_path, monkeypatch, timed):
    clocks = []
    def guest(work, raw, image, files, launch, label, **options):
        clocks.append(options['require_tsc'])
        assert options['extra_qemu_args'] == ['-device', 'virtio-serial-pci']
        folder = raw/label
        folder.mkdir()
        for name, value in {'launch.rc':'0', 'busybox.rc':'0',
                            'busybox.stdout':'ok,42\n', 'busybox.stderr':''}.items():
            (folder/(name+'.gz')).write_bytes(gzip.compress(value.encode()))
    monkeypatch.setattr(boot, 'guest', guest)
    # The older shared boot tool also collected tiers; this test concerns
    # only the independent clock contract during that tool's transition.
    monkeypatch.setattr(boot, 'image_counts', lambda *args: {}, raising=False)
    case = dict(name='busybox', argv=['/bin/busybox', 'echo', 'ok,42'])
    if timed:
        case.update(elapsed_column=1, stable_csv_columns=[0])
    boot.run(dict(native_image='native', aot_image='aot', aot_vmlinux='image',
                  tiers_csv='tiers.csv', cycles=1, mode='jit',
                  extra_qemu_args=['-device', 'virtio-serial-pci'],
                  workloads=[case]), tmp_path/'raw', tmp_path/'work')
    assert clocks == [timed, timed]


def test_source_rebuild_keeps_one_cohort_and_valid_tool_cache(tmp_path, monkeypatch):
    # Exercise the persistent tree's Git sync with a real repository. A
    # repeated dirty sync writes nothing; commit/revert/delete/rename all
    # preserve the untouched build inputs and their times.
    from tools.aot.tree import sync
    kernel, tree = tmp_path/'source-kernel', tmp_path/'persistent'
    kernel.mkdir()
    def git(*args):
        return subprocess.check_output(['git', '-c', 'user.name=fixture', '-c',
                                        'user.email=fixture@example.invalid', *args], cwd=kernel)
    git('init', '-q')
    for name in ('keep.c', 'edit.c', 'gone.c', 'rename me.c'):
        (kernel/name).write_text(name+' original\n')
    git('add', '.')
    git('commit', '-qm', 'initial')
    sync(tree, kernel)
    target = tree/'kernel'
    keep = (target/'keep.c').stat().st_mtime_ns
    (kernel/'edit.c').write_text('dirty edit\n')
    (kernel/'new file.c').write_text('untracked\n')
    (kernel/'gone.c').unlink()
    sync(tree, kernel)
    assert (target/'edit.c').read_text() == 'dirty edit\n'
    assert (target/'new file.c').read_text() == 'untracked\n'
    assert not (target/'gone.c').exists()
    def snapshot():
        return {str(path.relative_to(tree)): (path.read_bytes() if path.is_file() else None,
                                             path.stat().st_mtime_ns)
                for path in [tree, *tree.rglob('*')]}
    before = snapshot()
    sync(tree, kernel)
    assert snapshot() == before
    # Committing an already synced edit also leaves its destination alone.
    edit_time = (target/'edit.c').stat().st_mtime_ns
    git('add', 'edit.c')
    git('commit', '-qm', 'committed edit')
    sync(tree, kernel)
    assert (target/'edit.c').stat().st_mtime_ns == edit_time
    git('restore', 'gone.c')
    (kernel/'new file.c').unlink()
    git('mv', 'rename me.c', 'renamed.c')
    (kernel/'keep.c').write_text('committed change\n')
    git('add', 'keep.c')
    git('commit', '-qm', 'rename and modify')
    sync(tree, kernel)
    assert (target/'gone.c').is_file() and not (target/'new file.c').exists()
    assert not (target/'rename me.c').exists() and (target/'renamed.c').is_file()
    assert (target/'keep.c').read_text() == 'committed change\n'
    assert (target/'keep.c').stat().st_mtime_ns != keep
    # Restoring a tracked dirty file must copy the committed bytes back.
    (kernel/'edit.c').write_text('temporary edit\n')
    sync(tree, kernel)
    git('restore', 'edit.c')
    sync(tree, kernel)
    assert (target/'edit.c').read_text() == 'dirty edit\n'
    before = snapshot()
    sync(tree, kernel)
    assert snapshot() == before
    # One parsed module feeds both workers; the driver keeps stable unit
    # files and emits no bitcode for units identical to the previous run.
    from tools.aot.extract_units import extract
    extractor = toolchain.path('units')
    ir = tmp_path/'extract.ll'
    from tools.componentizer.whole_kernel.test_lazy_units import SOURCE
    source = tmp_path/'extract.c'
    source.write_text(SOURCE+'\nint first(void) { return 1; }\nint second(void) { return 2; }\n')
    subprocess.run(['clang-18', '-O1', '-g', '-S', '-emit-llvm', source, '-o', ir], check=True)
    native = tmp_path/'extract.o'
    subprocess.run(['clang-18', '-c', ir, '-o', native], check=True)
    serial = tmp_path/'serial'; serial.mkdir()
    subprocess.run([extractor, '--input', ir, '--out', serial, '--native-pointer-results'],
                   capture_output=True, check=True)
    persistent = tmp_path/'extraction'; persistent.mkdir()
    extract(persistent, extractor, native, [ir], 2)
    table = json.loads((persistent/'src/index.json').read_text())
    retained = {row['function']: persistent/'src'/(row['name']+'.bc') for row in table}
    for row in table:
        assert retained[row['function']].read_bytes() == (serial/(row['id']+'.bc')).read_bytes()
    unchanged = {name: (path.read_bytes(), path.stat().st_mtime_ns) for name,path in retained.items()}
    extract(persistent, extractor, native, [ir], 2)
    assert unchanged == {name: (path.read_bytes(), path.stat().st_mtime_ns) for name,path in retained.items()}
    assert not list((persistent/'src.staging').glob('*/*.bc'))
    ir.write_text(ir.read_text().replace('ret i32 2', 'ret i32 3'))
    extract(persistent, extractor, native, [ir], 2)
    assert (retained['first'].read_bytes(), retained['first'].stat().st_mtime_ns) == unchanged['first']
    assert retained['second'].read_bytes() != unchanged['second'][0]
    from tools.aot import build
    from tools.eval import measure
    monkeypatch.syspath_prepend(str(rung.ROOT/'tools/eval/whole_image'))
    from tools.eval.whole_image import run as compiler
    inputs, raw = tmp_path/'inputs', tmp_path/'raw'
    calls = {}
    resuming = False
    executions = {}
    executing_stage = None
    pool_failure = True
    reader_builds = []
    actual_step = measure.run_step
    llvm_binary = toolchain.path('libLLVM.so')

    def output(argv, **options):
        if argv[0] == 'git':
            value = 'fixture\n' if argv[1] == 'rev-parse' else ''
            return value if options.get('text') else value.encode()
        raise AssertionError(argv)

    def configure(source, work, fragments):
        work.mkdir(parents=True)
        (work/'.config').write_text('CONFIG_64BIT=y\n')

    def build_tools(tools, logs, jobs):
        # The real command-cache implementation requires this LLVM identity.
        assert compiler.CACHE.context['llvm']
        assert tools == inputs/'compiler'

    def step(folder, stage, argv, **options):
        assert all(isinstance(argument, str) for argument in argv)
        calls[stage] = argv
        assert bool(options.get('resume')) == resuming
        if stage in ('compile', 'prepare', 'pools', 'A'):
            nonlocal executing_stage
            executing_stage = stage
            try:
                return actual_step(folder, stage, argv, resume=resuming, heavy=False)
            finally:
                executing_stage = None
        if stage == 'native':
            modules = [str(inputs/name) for name in ('linked-ir.bc', 'startup-a.bc', 'startup-b.bc')]
            (inputs/'source-modules.json').write_text(json.dumps(modules))
            for module in modules:
                Path(module).write_bytes(b'original configured Native module')
        if stage.startswith('inventory-'):
            assert Path(argv[0]).name == 'split'
            assert argv[-2:] == ['--selection-file', '/dev/null']
        if stage == 'native-symbols':
            (folder/'native-symbols.log').write_text('public\nprivate_abi\nnoinstr\n')
        if stage == 'native-entry-roles':
            assert argv == [str(inputs/'compiler/link-units'), str(inputs/'linked-ir.bc'),
                            str(inputs/'native.vmlinux'), '--source-module', str(inputs/'startup-a.bc'),
                            '--source-module', str(inputs/'startup-b.bc')]
            (folder/'native-entry-roles.log').write_text(json.dumps(dict(entries=[
                dict(symbol='public'), dict(symbol='private_abi', private_to_holders=True),
                dict(symbol='noinstr', entry_kind='noinstr') ])))

    def execute(argv, **options):
        unit = inputs/'compiled/7'
        prepared = inputs/'prepared/7'
        if executing_stage:
            executions[executing_stage] = executions.get(executing_stage, 0)+1
        if executing_stage == 'compile':
            unit.mkdir(parents=True)
            for name in ('source.bc', 'lowered.bc', 'program.o'):
                (unit/name).write_bytes(name.encode())
        elif executing_stage == 'prepare':
            assert (unit/'source.bc').exists() and (unit/'lowered.bc').exists()
            assert not (unit/'program.o').exists()
            prepared.mkdir(parents=True)
            (prepared/'source.bc').hardlink_to(unit/'lowered.bc')
            (prepared/'load.bc').write_bytes(b'packaged original bindings')
            (prepared/'program.o').write_bytes(b'unbound BPF')
        elif executing_stage == 'pools':
            assert (prepared/'load.bc').read_bytes() == b'packaged original bindings'
            if pool_failure:
                return subprocess.CompletedProcess(argv, 1)
            (prepared/'program.o').write_bytes(b'bound BPF')
        elif executing_stage == 'A':
            assert not (prepared/'load.bc').exists()
            assert not (unit/'source.bc').exists()
            assert (unit/'lowered.bc').read_bytes() == b'lowered.bc'
            assert (prepared/'program.o').read_bytes() == b'bound BPF'
            assert (inputs/'linked-ir.bc').read_bytes() == b'original configured Native module'
        elif argv[:4] == [sys.executable, rung.ROOT/'tools/compiler.py', 'component-link', 'build-link-units']:
            assert options['check']
            assert argv[4] == inputs/'compiler/link-units'
            reader_builds.append(argv)
            argv[4].touch()
        elif argv[0] == 'clang-18' and '-o' in argv:
            Path(argv[argv.index('-o')+1]).touch()
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(subprocess, 'check_output', output)
    monkeypatch.setattr(subprocess, 'run', execute)
    monkeypatch.setattr(rung, 'configure', configure)
    def install_tool(name, binary, **options):
        binary.touch()
        if name == 'link-units':
            reader_builds.append(binary)
    monkeypatch.setattr(toolchain, 'install', install_tool)
    monkeypatch.setattr(toolchain, 'path', lambda name: llvm_binary)
    monkeypatch.setattr(compiler, 'build_all', build_tools)
    monkeypatch.setattr(measure, 'run_step', step)
    with pytest.raises(RuntimeError, match='pools exited 1'):
        rung.rebuild('01-minimal', inputs, raw, source=tmp_path/'kernel')
    assert (inputs/'compiled/7/source.bc').exists()
    assert (inputs/'prepared/7/load.bc').exists()
    assert not (inputs/'compiled/7/program.o').exists()
    assert executions == dict(compile=1, prepare=1, pools=1)
    # Actual stage receipts retry only failed pools, retaining its IR until it
    # succeeds; a completed resume then needs no retired intermediate.
    pool_failure = False
    resuming = True
    recipe = rung.rebuild('01-minimal', inputs, raw, source=tmp_path/'kernel', resume=True)
    assert executions == dict(compile=1, prepare=1, pools=2, A=1)
    retired = json.loads((raw/'retired-compiler-originals.json').read_text())
    assert set(retired) == {str(inputs/'compiled/7/program.o'),
                            str(inputs/'compiled/7/source.bc'), str(inputs/'prepared/7/load.bc')}
    assert calls['features'][3:] == ['capture-features', str(inputs/'native.bzImage'),
                                    str(inputs/'native.vmlinux'), str(inputs)]
    compile_argv = calls['compile']
    assert compile_argv[:3] == [sys.executable, str(rung.ROOT/'tools/compiler.py'), 'whole-kernel']
    assert [compile_argv[i+1] for i, arg in enumerate(compile_argv) if arg == '--source'] == [
        str(inputs/name) for name in ('linked-ir.bc', 'startup-a.bc', 'startup-b.bc')]
    assert calls['native-symbols'] == [str(inputs/'compiler/native-functions'),
                                       str(inputs/'native.vmlinux')]
    assert calls['prepare'][calls['prepare'].index('--native-symbols')+1] == str(inputs/'native-callable-symbols.txt')
    # No second noinstr rule: the existing census owns its section handling.
    assert (inputs/'native-callable-symbols.txt').read_text() == 'noinstr\npublic\n'
    assert calls['A'][calls['A'].index('--output')+1] == str(inputs/'export')
    assert recipe['link']['manifest'] == str(inputs/'export/bound-manifest.json')
    assert recipe['link']['work'] == str(inputs/'build')
    assert recipe['boot']['native_image'] == str(inputs/'native.bzImage')
    assert recipe['boot']['aot_image'] == str(inputs/'aot.bzImage')
    assert all(Path(path).name == 'functions.tsv' for path in recipe['definitions'])
    assert (inputs/'virtio-block.raw').read_bytes() == (
        b'EBPFOS rung 1 virtio block\n').ljust(1048576, b'\0')

    # Resume consumes this cohort's retained config and successful stage
    # receipts instead of rebuilding the native image after a later failure.
    def refuse_reconfigure(*args):
        raise AssertionError('resume must retain the captured configuration')
    monkeypatch.setattr(rung, 'configure', refuse_reconfigure)
    monkeypatch.setattr(compiler, 'build_all', refuse_reconfigure)
    def retained_tool(name, binary, **options):
        assert name == 'link-units'
        install_tool(name, binary)
    monkeypatch.setattr(toolchain, 'install', retained_tool)
    resuming = True
    resumed = rung.rebuild('01-minimal', inputs, raw, source=tmp_path/'kernel', resume=True)
    assert resumed['link']['manifest'] == recipe['link']['manifest']
    assert executions == dict(compile=1, prepare=1, pools=2, A=1)
    assert json.loads((raw/'retired-compiler-originals.json').read_text()) == retired
    assert len(reader_builds) == 1
    (inputs/'compiler/link-units').unlink()
    rung.rebuild('01-minimal', inputs, raw, source=tmp_path/'kernel', resume=True)
    assert len(reader_builds) == 2
    assert executions == dict(compile=1, prepare=1, pools=2, A=1)

    # A later rung reuses the lane's existing Kbuild tree; the additional
    # mechanism fragment follows that rung's ordinary configuration.
    class Configured(Exception):
        pass
    def external_configure(source, work, fragments):
        assert work == tmp_path/'shared-kbuild'
        assert fragments[-2:] == [rung.ROOT/'configs/aot-network.config', tmp_path/'scope.config']
        raise Configured
    monkeypatch.setattr(rung, 'configure', external_configure)
    with pytest.raises(Configured):
        rung.rebuild('02-network', inputs, raw, source=tmp_path/'kernel',
                     work=tmp_path/'shared-kbuild', fragments=[tmp_path/'scope.config'])


    # The same retained cohort must link after regenerable archives are
    # cleaned. Exercise real recursive GNU make, not copied flag assertions.
    monkeypatch.undo()
    source, prepared, retained = (tmp_path/name for name in ('source', 'prepared', 'retained'))
    for folder in (source, prepared, retained):
        folder.mkdir()
    (source/'Makefile').write_text('outputmakefile:\n\t@:\nearly/lib.a:\n\t$(AR) crs $(O)/early/lib.a $(O)/early/member.o\n')
    (prepared/'Makefile').write_text('bzImage: vmlinux early/lib.a\n\t@mkdir -p arch/x86/boot; cp vmlinux arch/x86/boot/bzImage\nvmlinux: vmlinux_o\n\t@cp vmlinux.o vmlinux\n.PHONY: vmlinux_o\nvmlinux_o:\n\t@$(MAKE) -f retained.mk\n')
    (prepared/'retained.mk').write_text("__default: vmlinux.o\n.tmp_initcalls.lds: vmlinux.a FORCE\n\t@printf 'regenerated' > $@\nvmlinux.o: .tmp_initcalls.lds vmlinux.a FORCE\n\t@printf 'linked retained object' > $@\n.PHONY: FORCE\nFORCE:\n")
    boot = prepared/'arch/x86/boot/compressed'
    boot.mkdir(parents=True)
    (boot/'.vmlinux.cmd').write_text('savedcmd_vmlinux := ld -o vmlinux early/lib.a\n')
    early = prepared/'early'
    early.mkdir()
    (early/'member.s').write_text('.text\n.globl boot_support\nboot_support: ret\n')
    subprocess.run(['clang-18', '-c', early/'member.s', '-o', early/'member.o'], check=True)
    order = b'.initcall1.init : { KEEP(*(__initcall_second)) KEEP(*(__initcall_first)) }\n'
    (prepared/'.tmp_initcalls.lds').write_bytes(order)
    (prepared/'.vmlinux.o.cmd').write_text('savedcmd_vmlinux.o := ld -r -o vmlinux.o -T .tmp_initcalls.lds vmlinux.a\n')
    (prepared/'.config').write_text('CONFIG_LTO_CLANG_FULL=y\n')
    (retained/'native.o').write_bytes(b'retained source input')
    (retained/'native-kcflags.txt').write_text('-ffunction-sections\n')
    (retained/'counts.json').write_text('{}')
    build.build(source, prepared, retained, prepared/'.config', link_only=True)
    assert subprocess.check_output(['ar', 't', early/'lib.a']) == b'member.o\n'
    assert not (prepared/'vmlinux.a').exists()
    assert (prepared/'.tmp_initcalls.lds').read_bytes() == order
    assert (retained/'native.o').read_bytes() == b'retained source input'
    assert (retained/'aot.bzImage').read_bytes() == b'linked retained object'


    # Native copy evidence must come from the compiler that emitted the
    # object: retain both per-TU and LTO remarks with their actual inputs.
    import re
    import shlex
    from tools.aot import ld
    native_work, captured = tmp_path/'native-records-work', tmp_path/'native-records'
    native_work.mkdir();captured.mkdir()
    sources = {
        'callee': 'static inline int inner(int x) { return x+2; }\nint callee(int x) { return inner(x); }\n',
        'holder': 'extern int callee(int);\nint holder(int x) { return callee(x)+5; }\n',
        'early': 'int early(int x) { return x+9; }\n',
    }
    objects = []
    for name, text in sources.items():
        source = native_work/(name+'.c');source.write_text(text)
        obj = native_work/(name+'.o');objects.append(obj)
        argv = ['clang-18', '-O2', '-g', '-save-temps=obj',
                '-fsave-optimization-record', '-foptimization-record-passes=inline',
                *([] if name == 'early' else ['-flto=full']), '-c', str(source), '-o', str(obj)]
        # Kbuild records the source last; preserve that actual command shape.
        argv = [*argv[:-4], '-c', '-o', str(obj), str(source)]
        subprocess.run(argv, cwd=native_work, check=True)
        (native_work/('.'+name+'.o.cmd')).write_text('savedcmd_'+name+'.o := '+shlex.join(argv)+'\n')
    subprocess.run(['llvm-ar-18', 'rcsT', native_work/'vmlinux.a', *objects], check=True)
    namespace = captured/'namespace-private-bodies'
    toolchain.install('namespace-private-bodies', namespace)
    observed = []
    modules = build.capture_native_sources(native_work, captured/'native-units', namespace, optimizer_inputs=observed)
    assert modules == [captured/'native-units/early.bc']
    assert {item['object'] for item in observed} == {name+'.o' for name in sources}
    assert all(Path(item['command']).is_file() and Path(item['input']).is_file() and
               Path(item['remarks']).is_file() for item in observed)
    finalized = []
    assert build.capture_native_sources(native_work, captured/'native-units', None,
                                        optimizer_inputs=finalized) == modules
    assert finalized == observed
    for name in sources:
        stem = captured/'native-units'/name
        assert stem.with_suffix('.preopt.bc').read_bytes() == (native_work/(name+'.bc')).read_bytes()
        assert stem.with_suffix('.opt.yaml').read_bytes() == (native_work/(name+'.opt.yaml')).read_bytes()
        assert not (native_work/(name+'.i')).exists()
        assert not (native_work/(name+'.s')).exists()
    frontend = subprocess.check_output(['llvm-dis-18', captured/'native-units/callee.preopt.bc', '-o', '-'], text=True)
    assert re.search(r'call.*@inner\(', frontend)
    assert 'DISubprogram(name: "inner"' in frontend
    assert re.search(r'Callee:\s+inner\b', (captured/'native-units/callee.opt.yaml').read_text())
    # An actual empty optimizer record remains empty; it is not fabricated
    # for a missing old-capture file or interpreted as copy completeness.
    assert (captured/'native-units/early.opt.yaml').read_bytes() == b''
    config = captured/'link.json'
    config.write_text(json.dumps(dict(native_object=str(captured/'native.o'), capture_native=True,
                                     native_ir=str(captured/'linked-ir.bc'))))
    monkeypatch.chdir(native_work)
    monkeypatch.setenv('AOTLINK_CONFIG', str(config))
    monkeypatch.setattr(sys, 'argv', ['ld.py', '-r', '-o', 'vmlinux.o', *map(str, objects)])
    assert ld.main() == 0
    lto_input = subprocess.check_output(['llvm-dis-18', captured/'linked-ir.preopt.bc', '-o', '-'], text=True)
    assert re.search(r'call.*@callee\(', lto_input)
    assert re.search(r'Callee:\s+callee\b', (captured/'linked-ir.opt.yaml').read_text())
    assert (captured/'linked-ir.bc').is_file() and (captured/'native.o').is_file()
    assert not list(native_work.glob('vmlinux.o.*.bc'))

    # Native/config reuse is independent of the queue request and repository
    # documentation commit; actual config/tool changes still rebuild it.
    monkeypatch.undo()
    monkeypatch.setattr(rung, 'STORE', tmp_path/'store')
    native_calls, config_calls = [], []
    fragment = tmp_path/'native-fragment.config'
    fragment.write_text('CONFIG_FIXTURE=y\n')
    binary = tmp_path/'native-tool'
    binary.write_bytes(b'actual tool bytes')
    monkeypatch.setattr(toolchain, 'path', lambda name: binary)
    def cached_config(source, work, fragments):
        config_calls.append(work)
        work.mkdir(parents=True, exist_ok=True)
        (work/'.config').write_text(''.join(path.read_text() for path in fragments))
        return work/'.config'
    def cached_native(raw, stage, argv, **options):
        native_calls.append(argv)
        products = Path(argv[argv.index('--inputs')+1])
        products.mkdir(parents=True)
        config = Path(argv[argv.index('--config')+1])
        for name in ('native.bzImage', 'native.o', 'linked-ir.bc'):
            (products/name).write_bytes(config.read_bytes())
        (products/'kernel.config').write_bytes(config.read_bytes())
        (products/'native-kcflags.txt').write_text('retained flags\n')
        (products/'source-modules.json').write_text(json.dumps([str(products/'linked-ir.bc')]))
        (products/'link.json').write_text('{}')
        (raw/'native-status.json').write_text('{"returncode":0}')
    monkeypatch.setattr(rung, 'configure', cached_config)
    monkeypatch.setattr(measure, 'run_step', cached_native)
    state = dict(kernel=dict(tree='same-kernel-tree'), repository=dict(commit='docs-before'))
    views = []
    for name, jobs in [('first-request',2), ('second-request',16)]:
        target, raw = tmp_path/name, tmp_path/(name+'-raw')
        target.mkdir(); raw.mkdir()
        views.append(rung.shared_native(tmp_path/'kernel', target, raw, [fragment], state, binary, jobs))
        state['repository']['commit'] = 'docs-after'
    assert len(native_calls) == len(config_calls) == 1
    assert views[0][1] == views[1][1]
    assert (tmp_path/'first-request/native.bzImage').samefile(tmp_path/'second-request/native.bzImage')
    fragment.write_text('CONFIG_FIXTURE_CHANGED=y\n')
    target, raw = tmp_path/'third-request', tmp_path/'third-raw'
    target.mkdir(); raw.mkdir()
    third = rung.shared_native(tmp_path/'kernel', target, raw, [fragment], state, binary, 2)
    assert len(native_calls) == len(config_calls) == 2
    assert third[1] != views[0][1]
