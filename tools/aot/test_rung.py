"""Rung function checks use the persistent make tree; host tests cover its inputs."""
import gzip
import argparse
import os
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from tools import toolchain
from tools.aot import rung
from tools.eval.whole_image import image_workloads as boot


def function_inputs(arguments):
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    options = parser.parse_args(arguments)
    return json.loads(options.config.read_text()), options.out


def run_tree(name, output, target):
    from tools.eval.function_table import event_journal
    journal = event_journal()
    subprocess.run(['sh', str(rung.ROOT/'experiments/edit-loop/pipeline_run.sh'),
                    '/workspaces/store/trees/edit-loop-native', str(output.resolve()),
                    *(['--function-events', str(journal)] if journal else []),
                    'config', target], cwd=rung.ROOT,
                   env=dict(os.environ, RUNG=name), check=True)


@pytest.mark.function_check
@pytest.mark.guest
@pytest.mark.parametrize('level', range(1, 5))
def test_rung_source_compiles_and_loads(tmp_path, guest_arguments, level):
    config, output = function_inputs(guest_arguments)
    # A failed object stays native; its record stays in the export receipt.
    run_tree(config['rungs'][str(level)]['name'], output/('compile-rung'+str(level)), 'export')


@pytest.mark.function_check
@pytest.mark.guest
@pytest.mark.parametrize('level', range(1, 5))
def test_rung_aot_boot_matches_native(tmp_path, guest_arguments, level):
    config, output = function_inputs(guest_arguments)
    run_tree(config['rungs'][str(level)]['name'], output/('boot-rung'+str(level)), 'boot')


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
    # The file systems configuration turns on the cgroup menu for MEMCG
    # (configs/aot-filesystems.config), so CGROUPS belongs to level 3.
    assert ('CONFIG_CGROUPS=y' in resolved) == (level >= 3)
    for name in ('NAMESPACES', 'UTS_NS', 'SYSVIPC', 'IPC_NS',
                 'USER_NS', 'PID_NS', 'NET_NS'):
        assert ('CONFIG_'+name+'=y' in resolved) == (level >= 4), name
    assert {'CONFIG_PROC_FS=y', 'CONFIG_SYSFS=y', 'CONFIG_TMPFS=y'} <= resolved




def test_clock_requirement_follows_actual_workload(tmp_path, monkeypatch):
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
    for timed in (False, True):
        case = dict(name='busybox', argv=['/bin/busybox', 'echo', 'ok,42'])
        if timed:
            case.update(elapsed_column=1, stable_csv_columns=[0])
        boot.run(dict(native_image='native', aot_image='aot', aot_vmlinux='image',
                      tiers_csv='tiers.csv', cycles=1, mode='jit',
                      extra_qemu_args=['-device', 'virtio-serial-pci'],
                      workloads=[case]), tmp_path/str(timed)/'raw', tmp_path/str(timed)/'work')
    assert clocks == [False, False, True, True]


def test_file_scope_snapshots_surround_publication(tmp_path):
    import runpy
    import shlex
    module = runpy.run_path(str(Path(__file__).resolve().parents[2]/
        'experiments/usecases/uc1-specialized/codegen/e2-whole-chain/measure3.py'))
    # Execute the generated controller with a loader that records each
    # completed restoration. Workload snapshots observe that state, so an
    # "after" read accidentally scheduled before publication sees zero.
    controls = '''restored=0
busybox() {
  if [ "$1" = time ]; then shift 2; "$@"; fi
}
workload() { printf '%s\\n' "$restored"; }
publish() {
  while [ "$1" != -- ]; do shift; done
  shift; "$@"
  restored=$((restored+1))
}
'''
    for arm in module['ARMS']:
        folder = tmp_path/arm
        folder.mkdir()
        script = (module['launch'](arm).replace('/bin/busybox', 'busybox')
                  .replace('/low-level', 'workload').replace('/image-link', 'publish')
                  .replace('/output/', shlex.quote(str(folder))+'/'))
        subprocess.run(['bash'], input=controls+script, text=True, check=True)
        assert (folder/'before.csv').read_text().strip() == '0'
        expected = module['REPS'] if arm in ('generic', 'specialized') else 0
        assert (folder/'after.csv').read_text().strip() == str(expected)
        assert (folder/'after.rc').read_text().strip() == '0'


def test_make_tree_sync_extraction_and_retained_native_inputs(tmp_path, monkeypatch):
    # The persistent tree aliases the sole source. Repeated sync writes
    # nothing; commit/restore/delete/rename all stay visible without copies.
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
    assert target.is_symlink() and target.resolve() == kernel.resolve()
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
    # Restoring a tracked dirty file is immediately visible through the alias.
    (kernel/'edit.c').write_text('temporary edit\n')
    sync(tree, kernel)
    git('restore', 'edit.c')
    sync(tree, kernel)
    assert (target/'edit.c').read_text() == 'dirty edit\n'
    before = snapshot()
    sync(tree, kernel)
    assert snapshot() == before
    # The old copy-edit invocation must never mutate the canonical checkout.
    edit = (kernel/'edit.c').read_bytes()
    rejected = subprocess.run(['sh', str(rung.ROOT/'experiments/edit-loop/edit_loop.sh'),
                               str(tree), 'edit.c', 's/dirty/changed/', str(tmp_path/'raw')],
                              capture_output=True, text=True)
    assert rejected.returncode == 2 and (kernel/'edit.c').read_bytes() == edit
    assert not (tmp_path/'raw').exists()
    # Queue restarts reuse OUT. Both failed attempts and their times remain
    # raw evidence instead of the second make truncating the first log.
    timer = rung.ROOT/'experiments/edit-loop/tree_steps.sh'
    raw = tmp_path/'restarted-step'
    command = ['sh', str(timer), str(tree), str(raw), 'missing-retained-target']
    assert subprocess.run(command, capture_output=True).returncode == 2
    first = (raw/'missing-retained-target.log').read_bytes()
    assert subprocess.run(command, capture_output=True).returncode == 2
    second = (raw/'missing-retained-target.log').read_bytes()
    assert second.startswith(first) and second.count(b'target=missing-retained-target start=') == 2
    assert len((raw/'times.txt').read_text().splitlines()) == 2
    # The shared script can change while a queued stage runs. Feed its real
    # code followed by an incomplete edited tail, without copying or editing
    # the production script; completed stages retain their actual exit code.
    step_bin=tmp_path/'step-bin';step_bin.mkdir()
    step_make=step_bin/'make'
    step_make.write_text('#!/bin/sh\ncase "$*" in *failed-step*) exit 7;; esac\nexit 0\n')
    step_make.chmod(0o755)
    stream=timer.read_bytes()+b"\n'partially edited tail\n"
    for goal,expected in [('successful-step',0),('failed-step',7)]:
        step_raw=tmp_path/goal
        result=subprocess.run(['sh','-s','--',str(tree),str(step_raw),goal],input=stream,
            env=dict(os.environ,PATH=str(step_bin)+os.pathsep+os.defpath),capture_output=True)
        assert result.returncode==expected,result.stderr.decode()
        assert 'rc='+str(expected) in (step_raw/'times.txt').read_text()
    # One orchestration make visits the requested dependency graph once.
    # Only fixture goals run: no kernel or compiler product is built.
    import shlex
    original_make = shutil.which('make')
    calls = tmp_path/'entry-calls'
    step_make.write_text('#!/bin/sh\nprintf "call\\n" >> '+shlex.quote(str(calls))+
                         '\nexec '+shlex.quote(original_make)+' "$@"\n')
    fixture = tmp_path/'entry.mk'
    fixture.write_text('.PHONY: first second failed\nfirst:\n\t@echo first\n\t@echo "$(RUNG):$(JOBS)"\n'
                       'second:\n\t@echo second\nfailed:\n\t@echo retained-failure >&2; exit 7\n')
    environment = dict(os.environ, PATH=str(step_bin)+os.pathsep+os.defpath,
                       MAKEFILES=str(fixture), PYTHON=sys.executable)
    for goals, code in [(('first','second'),0), (('failed','second'),2)]:
        records = tmp_path/('entry-'+goals[0])
        result = subprocess.run(['sh', str(timer), str(tree), str(records),
                                 '--rung','01-minimal','--jobs','8',*goals],
                                env=environment, capture_output=True)
        assert result.returncode == code, result.stderr.decode()
        times = __import__('tools.aot.tree', fromlist=['step_times']).step_times(records/'times.txt')
        assert [row['target'] for row in times] == list(goals if not code else goals[:1])
        assert times[-1]['rc'] == code
        if code:
            assert b'retained-failure' in (records/'failed.log').read_bytes()
        else:
            assert b'first\n' in (records/'first.log').read_bytes()
            assert b'01-minimal:8\n' in (records/'first.log').read_bytes()
            assert b'second\n' in (records/'second.log').read_bytes()
    assert calls.read_text().splitlines() == ['call','call']
    from tools.aot.step_profile import record_memory
    memory = tmp_path/'memory-profile'
    child = 'import time; data=bytearray(64*1024*1024); time.sleep(0.15); raise SystemExit(7)'
    launcher = ('import concurrent.futures,subprocess,sys; '
                'pool=concurrent.futures.ThreadPoolExecutor(1); '
                'raise SystemExit(pool.submit(subprocess.call,[sys.executable,"-c",sys.argv[1]]).result())')
    assert record_memory(memory, [sys.executable, '-c', launcher, child], interval=0.01) == 7
    summary = json.loads((memory/'memory.jsonl').read_text())
    assert summary['peak_tree_rss_kib'] >= 64*1024 and summary['peak_processes'] >= 2
    assert summary['returncode'] == 7 and summary['samples'] > 1
    retained = (memory/'memory.csv').read_bytes()
    assert record_memory(memory, [sys.executable, '-c', 'pass'], interval=0.01) == 0
    assert (memory/'memory.csv').read_bytes().startswith(retained)
    assert len((memory/'memory.jsonl').read_text().splitlines()) == 2
    # Retained source can change while Native BTF stays byte-identical. The
    # verify-only make graph reaches preparation without the Source producer.
    fast = tmp_path/'retained-validation'
    (fast/'inputs/prepared').mkdir(parents=True)
    (fast/'inputs/native.btf').write_bytes(b'unchanged BTF')
    # `native-sections.tsv` is a prerequisite of packaging (VERIFIED
    # 713d1ded17). The real writer keeps equal bytes' file and time, so a
    # relink that adds no section re-packages nothing; the fixture supplies
    # the fact, as it supplies native.btf, and make then finds it current.
    sections_fact = fast/'inputs/native-sections.tsv'
    sections_fact.write_text('f\t.text\n'); os.utime(sections_fact, (3,3))
    preparation = fast/'inputs/prepared/preparation.csv'; preparation.write_text('old preparation\n')
    os.utime(fast/'inputs/native.btf', (1,1));os.utime(preparation, (2,2))
    changed = fast/'units/0/lowered.bc';changed.parent.mkdir(parents=True);changed.write_bytes(b'new lowering')
    (fast/'units/compilation.json').write_text('[]\n')
    calls = fast/'make-calls.jsonl'
    recorder = fast/'record-make'
    recorder.write_text('#!'+sys.executable+'\nimport json,sys\nwith open('+repr(str(calls))+',"a") as f: f.write(json.dumps(sys.argv[1:])+"\\n")\n')
    recorder.chmod(0o755)
    retained = ['inputs/native.btf','inputs/native-sections.tsv','inputs/native.o','inputs/percpu-layout.tsv',
                'inputs/native-callable-symbols.txt','raw/bindings.log',
                *('compiler/'+name for name in ('census-unit','bpf-codegen','types.so',
                                                'constant-names','koperation-ids'))]
    command = ['make','--no-print-directory','-f',rung.ROOT/'tools/aot/tree.mk',
               '-o','native', *[value for name in retained for value in ('-o',str(fast/name))],
               'RUNG=01-minimal','T='+str(fast),'PYTHON='+str(recorder),'MAKE='+str(recorder)]
    subprocess.run([*command,'verified-inputs'],check=True,stdout=subprocess.DEVNULL)
    steps = [json.loads(line) for line in calls.read_text().splitlines()]
    # The supplied `native-sections.tsv` fact is current, so the reader that
    # VERIFIED 713d1ded17 put in this graph settles and adds no step.
    assert [row[:2] for row in steps] == [['-m','tools.aot.build_export'],
        ['-m','tools.aot.census'], ['-m','tools.aot.prepare_image_inputs']]
    assert '--reuse-providers' in steps[1], 'the census reuses retained providers, not Source'
    assert (fast/'inputs/prepared/pools.json').exists()
    assert preparation.stat().st_mtime > 2
    subprocess.run([*command,'verified-package'],check=True,stdout=subprocess.DEVNULL)
    assert [json.loads(line) for line in calls.read_text().splitlines()] == steps
    # A metadata/helper goal beside retained readers must not select Source.
    subprocess.run([*command,'sync','verified-package'],check=True,stdout=subprocess.DEVNULL)
    mixed = [json.loads(line) for line in calls.read_text().splitlines()]
    assert mixed == steps + [['-m','tools.aot.tree','sync','--tree',str(fast),'--kernel','kernel']]
    # Force the fixture graph to need work: all real producer inputs above
    # are marked old, and the recorder intercepts every producer invocation.
    subprocess.run([*command,'-B','-o','tools','-o',str(fast/'features.stamp'),
                    '-o',str(fast/'inputs/native-readers.bc'),'units','verified-package'],
                   check=True,stdout=subprocess.DEVNULL)
    source_calls = [row for line in calls.read_text().splitlines()[len(mixed):]
                    if (row := json.loads(line))[:2] == ['-f','tools/aot/units.mk']]
    assert len(source_calls) == 1
    source_packages = [row for line in calls.read_text().splitlines()[len(mixed):]
                       if (row := json.loads(line))[:2] == ['-m','tools.aot.census']]
    assert source_packages and all('--reuse-providers' not in row for row in source_packages)
    assert source_calls[0][-1] == 'all'
    # Resource observations do not add a job admission or termination gate.
    from tools.jobs import limited_call, memory_budget
    assert memory_budget(dict(group='heavy'), available_gib=27) == 40*1024**3
    assert memory_budget(dict(group='heavy'), available_gib=56) == 40*1024**3
    limit_raw = tmp_path/'limited-job'; limit_raw.mkdir()
    unavailable = tmp_path/'unavailable-cgroup'
    budget = 128*1024*1024
    allocation = 'import sys; sys.exit(73)'
    neighbor = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(20)'])
    try:
        with (limit_raw/'worker.log').open('ab') as log:
            common = dict(cwd=tmp_path, log=log, environment=dict(os.environ),
                          budget=budget, trial=limit_raw, interval=.01, cgroup_root=unavailable)
            assert limited_call([sys.executable, '-c', allocation], **common) == 73
            parallel = ('import subprocess,sys; '
                        'children=[subprocess.Popen([sys.executable,"-c",sys.argv[1]]) for _ in range(2)]; '
                        '[p.wait() for p in children]')
            allocation = 'import time; data=bytearray(80*1024*1024); time.sleep(.5)'
            assert limited_call([sys.executable, '-c', parallel, allocation], **common) == 0
            assert limited_call([sys.executable, '-c', 'pass'], **common) == 0
            # The extractor parses once and forks workers over COW pages.
            # Physical memory fits even though raw RSS charges it three times.
            shared = ('import os,time; data=bytearray(64*1024*1024); children=[]\n'
                      'for _ in range(2):\n'
                      ' pid=os.fork()\n'
                      ' if not pid: time.sleep(.5); os._exit(0)\n'
                      ' children.append(pid)\n'
                      'for pid in children: os.waitpid(pid,0)\n')
            assert limited_call([sys.executable, '-c', shared], **common) == 0
        evidence = [json.loads(line) for line in (limit_raw/'memory-limit.jsonl').read_text().splitlines()]
        assert len(evidence) == 8 and evidence[3]['aggregate_budget_exceeded']
        assert evidence[3]['sampled_tree_rss_peak_bytes'] > budget
        assert evidence[3]['sampled_tree_pss_peak_bytes'] > budget
        assert evidence[7]['sampled_tree_rss_peak_bytes'] > budget
        assert evidence[7]['sampled_tree_pss_peak_bytes'] <= budget
        assert not evidence[7]['aggregate_budget_exceeded']
        assert neighbor.poll() is None
    finally:
        neighbor.terminate(); neighbor.wait()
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
    monkeypatch.setattr('tools.aot.extract_units.memory_workers',
                        lambda requested, **options: min(requested, 2))
    extract(persistent, extractor, native, [ir], 16)
    table = json.loads((persistent/'src/index.json').read_text())
    retained = {row['function']: persistent/'src'/(row['name']+'.bc') for row in table}
    for row in table:
        assert retained[row['function']].read_bytes() == (serial/(row['id']+'.bc')).read_bytes()
    unchanged = {name: (path.read_bytes(), path.stat().st_mtime_ns) for name,path in retained.items()}
    # Shrinking from two workers to one leaves a stale functions-1.tsv.
    # Only the newly written partition may enter the current index.
    extract(persistent, extractor, native, [ir], 1)
    current = json.loads((persistent/'src/index.json').read_text())
    assert len(current) == len({row['function'] for row in current}) == len(table)
    assert unchanged == {name: (path.read_bytes(), path.stat().st_mtime_ns) for name,path in retained.items()}
    assert not list((persistent/'src.staging').glob('*/*.bc'))
    # Older generators can still emit identical scratch files. Keep those
    # outputs while preserving canonical bytes/mtime, rather than unlinking.
    real_run = subprocess.run
    def duplicate_outputs(command, *args, **options):
        if str(command[0]) == str(extractor):
            command = list(command)
            for flag in ('--existing-units', '--source-module-index'):
                index = command.index(flag)
                del command[index:index+2]
        return real_run(command, *args, **options)
    with monkeypatch.context() as legacy:
        legacy.setattr('tools.aot.extract_units.subprocess.run', duplicate_outputs)
        extract(persistent, extractor, native, [ir], 1)
    assert list((persistent/'src.staging').glob('*/*.bc'))
    assert unchanged == {name: (path.read_bytes(), path.stat().st_mtime_ns) for name,path in retained.items()}
    ir.write_text(ir.read_text().replace('ret i32 2', 'ret i32 3'))
    # Independent consumers may request the same changed Source concurrently.
    # Both must finish with one consistent stable-ID/index publication.
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: extract(persistent, extractor, native, [ir], 16), range(2)))
    assert (retained['first'].read_bytes(), retained['first'].stat().st_mtime_ns) == unchanged['first']
    assert retained['second'].read_bytes() != unchanged['second'][0]
    # A real extraction can add a unit while make is reading its prerequisite
    # graph. The same invocation must compile it before collecting the table.
    # Stage products are a tiny fixture here; extraction and collection use
    # their real production modules, without building another compiler.
    inputs=persistent/'inputs';inputs.mkdir()
    (inputs/'source-modules.json').write_text(json.dumps([str(ir)]))
    (inputs/'linked-ir.bc').symlink_to(ir)
    # `units.mk`'s BASE_FACTS (VERIFIED 713d1ded17): the lowering stages
    # depend on the Native facts, so the fixture supplies them, as a real
    # tree's own rules do.
    for fact in ('native.btf','native-sections.tsv','percpu-layout.tsv'):
        (inputs/fact).write_text('fact\n')
    stage_rules=('$(patsubst $(T)/src/%.bc,$(T)/units/%/result.json,$(SOURCES)):'
                 ' $(T)/units/%/result.json: $(T)/src/%.bc\n'
                 '\t@mkdir -p $(@D)\n'
                 '\t@printf \'{"stage":"compiled"}\\n\' > $@\n')
    wrapper=persistent/'stage-python'
    wrapper.write_text('#!'+sys.executable+'\nimport os,sys\nfrom pathlib import Path\n'
        'sys.path.insert(0,'+repr(str(rung.ROOT))+')\n'
        'from tools.aot import lower_unit\n'
        'if sys.argv[1:3]==["-m","tools.aot.lower_unit"] and "--make-rules" in sys.argv:\n'
        ' tree=Path(sys.argv[sys.argv.index("--make-rules")+1]);(tree/"units").mkdir(exist_ok=True)\n'
        ' publish=lower_unit.write_if_changed\n'
        ' def fixture_rules(path,text):\n'
        '  if path.name=="stages.mk": text+='+repr('\n'+stage_rules)+'\n'
        '  return publish(path,text)\n'
        ' lower_unit.write_if_changed=fixture_rules\n'
        ' lower_unit.make_rules(tree,Path(sys.argv[sys.argv.index("--compiler")+1]),'
        'Path(sys.argv[sys.argv.index("--native")+1]),planned=[])\n'
        'elif sys.argv[1:3]==["-m","tools.aot.lower_unit"] and "--tools" in sys.argv:\n'
        ' Path(sys.argv[sys.argv.index("--compiler")+1],"tools-installed").touch()\n'
        'else: os.execv(sys.executable,[sys.executable,*sys.argv[1:]])\n')
    wrapper.chmod(0o755)
    command=['make','--no-print-directory','-f',rung.ROOT/'tools/aot/units.mk',
             '-j2','JOBS=2','T='+str(persistent),'C='+str(extractor.parent),
             'NATIVE='+str(native),'PYTHON='+str(wrapper),'all']
    subprocess.run(command,check=True,stdout=subprocess.DEVNULL)
    source.write_text(SOURCE+'\nint first(void) { return 1; }\nint second(void) { return 3; }\nint added(void) { return 4; }\n')
    subprocess.run(['clang-18','-O1','-g','-S','-emit-llvm',source,'-o',ir],check=True)
    # Installing tools after a Source edit must not trigger extraction. The
    # following all-goal invocation must still discover the added definition.
    index=persistent/'src/index.json'
    before_tools=(index.read_bytes(),index.stat().st_mtime_ns)
    # Keep the fixture's tool-install receipt under its generated data tree.
    tools_command=[arg if not str(arg).startswith('C=') else 'C='+str(persistent)
                   for arg in command[:-1]]+['tools']
    subprocess.run(tools_command,check=True,stdout=subprocess.DEVNULL)
    assert (persistent/'tools-installed').exists()
    assert before_tools==(index.read_bytes(),index.stat().st_mtime_ns)
    subprocess.run(command,check=True,stdout=subprocess.DEVNULL)
    rows=json.loads((persistent/'units/compilation.json').read_text())
    assert any(row['function']=='added' and row['stage']=='compiled' for row in rows),rows
    stamps={p:p.stat().st_mtime_ns for p in (persistent/'units').glob('*/result.json')}
    stage_time=(persistent/'units/stages.mk').stat().st_mtime_ns
    subprocess.run(command,check=True,stdout=subprocess.DEVNULL)
    assert stamps=={p:p.stat().st_mtime_ns for p in (persistent/'units').glob('*/result.json')}
    assert (persistent/'units/stages.mk').stat().st_mtime_ns==stage_time
    source.write_text(SOURCE+'\nint first(void) { return 1; }\nint second(void) { return 3; }\n')
    subprocess.run(['clang-18','-O1','-g','-S','-emit-llvm',source,'-o',ir],check=True)
    subprocess.run(command,check=True,stdout=subprocess.DEVNULL)
    rows=json.loads((persistent/'units/compilation.json').read_text())
    assert not any(row['function']=='added' for row in rows),rows
    assert stamps=={p:p.stat().st_mtime_ns for p in stamps}
    from tools.aot import build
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
    # Save only products the actual compiler emitted: full-LTO objects need
    # not have assembly output. Capture retains every existing .i/.s file.
    compiler_products = {path:path.read_bytes() for suffix in ('.i', '.s')
                         for path in native_work.glob('*'+suffix)}
    assert compiler_products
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
    assert all(path.read_bytes() == data for path,data in compiler_products.items())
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
    # The LTO stages are build outputs: they stay where the linker wrote them,
    # and the captured copies are this link's own stage files.
    stages = list(native_work.glob('vmlinux.o.*.bc'))
    opt, = [path for path in stages
            if path.name.endswith('.opt.bc') and not path.name.endswith('.preopt.bc')]
    preopt, = [path for path in stages if path.name.endswith('.preopt.bc')]
    assert opt.read_bytes() == (captured/'linked-ir.bc').read_bytes()
    assert preopt.read_bytes() == (captured/'linked-ir.preopt.bc').read_bytes()
    assert any(path.name.endswith('.precodegen.bc') for path in stages)


def test_live_split_sizes_every_piece_under_the_guest_load_ceiling(tmp_path):
    # 11-15 lost whole live pieces at --split 2: a 2,009-entry batch cut in
    # half is 1,004 loads against a 6,144 MiB guest's measured ceiling of about
    # 150, so the guest's own OOM killer took image-link before it published
    # (2,404 of 8,808 guests, only 1,212 complete). The split now covers the
    # largest batch, so no piece is over the ceiling.
    import json
    from tools.eval import live_transaction
    from tools.aot.tree import live_config
    tree = tmp_path/'tree'
    (tree/'inputs/export').mkdir(parents=True)
    sizes = {'batch-000': 2009, 'batch-001': 326, 'batch-002': 77}
    (tree/'inputs/export/batches.json').write_text(json.dumps(sorted(sizes)))
    for label, size in sizes.items():
        (tree/'inputs/export'/label).mkdir()
        (tree/'inputs/export'/label/'image.tsv').write_text(
            ''.join('object-0_%d.o\t-\tfunction_%d\t-\t-\n' % (i, i) for i in range(size)))
    (tree/'inputs/measurement.json').write_text(json.dumps(dict(definitions='d')))
    live_config(tree)
    live = json.loads((tree/'inputs/measurement-live.json').read_text())['live']
    assert live['function_events_position'] == 3
    split = int(live['command'][live['command'].index('--split')+1])
    assert split == -(-max(sizes.values()) // live_transaction.GUEST_LOAD_CEILING)
    for size in sizes.values():
        assert -(-size // split) <= live_transaction.GUEST_LOAD_CEILING


def test_a_live_plan_names_the_census_verdict_instead_of_asking_again(tmp_path):
    """A refused definition must not re-run the verifier inside a live guest.

    Only the automatic tier pays for the verifier: on 2026-11-19 a
    six-object live piece died on its first object with
    slab_unreclaimable 5.68 GiB of a 6,144 MiB guest, while the same
    batch through the census loader answered all 1,948 targets.
    """
    import json
    from tools.eval import live_transaction
    tree = tmp_path/'tree'
    (tree/'inputs/export/batch-000').mkdir(parents=True)
    (tree/'inputs/prepared/export').mkdir(parents=True)
    (tree/'inputs/export/batches.json').write_text(json.dumps(['batch-000']))
    (tree/'inputs/export/receipt.json').write_text(json.dumps(dict(failures=[])))
    (tree/'inputs/prepared/entries.json').write_text('[]')
    plan = [('object-0_1.o', 'verified_one', 'verified', 'auto'),
            ('object-0_2.o', 'refused_one', 'rejected', 'auto'),
            ('object-0_3.o', 'unreached_one', 'incomplete', 'auto'),
            ('object-0_4.o', 'absent_one', None, 'auto')]
    (tree/'inputs/export/batch-000/image.tsv').write_text(
        ''.join('%s\t%s\t%s\t%s\t-\n' % (o, p, p, tier or 'auto') for o, p, status, tier in plan
                if o != 'object-0_4.o'))
    names = {o: str(tree/'inputs/export/batch-000'/o) for o, *_ in plan}
    (tree/'inputs/prepared/export/files.json').write_text(json.dumps(names))
    census = tmp_path/'census'
    census.mkdir()
    (census/'entries.csv').write_text(
        'object,program,status\n'
        'object-0_1.o,verified_one,verified\n'
        'object-0_2.o,refused_one,rejected\n'
        'object-0_3.o,unreached_one,incomplete\n')
    tiers = dict((line.split('\t')[0], line.split('\t')[3])
                 for _, lines, _ in live_transaction.batches(tree, census) for line in lines)
    # The census's answer, not `auto`: a verified definition keeps its
    # verification and everything the census refused or never reached loads
    # trusted. A definition the census never saw cannot claim `verified`.
    assert tiers == {'object-0_1.o': 'verified', 'object-0_2.o': 'trusted',
                     'object-0_3.o': 'trusted'}
    # Without a census the plan keeps the export's own `auto`, so an
    # existing invocation's meaning does not change under it.
    assert {line.split('\t')[3] for _, lines, _ in live_transaction.batches(tree) for line in lines} == {'auto'}
    # A rung linked from trusted bodies has no census: its own export
    # manifest is the record of what was admitted at which tier, so the plan
    # names that. Keyed by program, since the manifest's `object` is a path.
    manifest = tmp_path/'manifest.json'
    manifest.write_text(json.dumps([dict(function='verified_one', tier='verified'),
                                    dict(function='refused_one', tier='trusted')]))
    from_manifest = {line.split('\t')[0]: line.split('\t')[3]
                     for _, lines, _ in live_transaction.batches(tree, manifest) for line in lines}
    assert from_manifest == {'object-0_1.o': 'verified', 'object-0_2.o': 'trusted',
                             'object-0_3.o': 'trusted'}


def test_an_image_without_cgroups_carries_no_aot_live_arm(tmp_path):
    """A configuration with CONFIG_CGROUPS unset must not run the aot arm.

    The per-view kernel rule publishes through a cgroup: image-link resolves
    `--cgroup` with realpath before it reads the plan, so on an image with no
    cgroup2 every aot guest dies at zero loads. On 2026-11-19 that was 5,138
    guests of 01-minimal, each naming `cgroup: No such file or directory`.
    The arm is skipped, and it says why, so the number is unknown and not 0.
    """
    from tools.eval import live_transaction
    tree = tmp_path/'tree'
    (tree/'inputs').mkdir(parents=True)
    (tree/'inputs/kernel.config').write_text('# CONFIG_CGROUPS is not set\nCONFIG_SMP=y\n')
    arms, reason = live_transaction.arms_for(tree)
    assert arms == ['runtime'], 'the runtime arm publishes through the entry link and needs no cgroup'
    assert 'CONFIG_CGROUPS' in reason and 'unknown' in reason
    # The isolation image sets it, and there the per-view arm is run.
    (tree/'inputs/kernel.config').write_text('CONFIG_CGROUPS=y\n')
    assert live_transaction.arms_for(tree) == (['runtime', 'aot'], '')


def test_a_rung_live_target_passes_the_census_it_was_given(tmp_path):
    """The `live` make target must not quietly build an `auto` plan.

    `make ... CENSUS=<census> live` is how a rung's live transaction is run;
    without the flag reaching live_config every guest re-runs the verifier
    (2026-11-19, above). Unset, the command keeps its old shape exactly.
    """
    import json
    from tools.aot import tree as aot_tree
    tree = tmp_path/'tree'
    (tree/'inputs/export/batch-000').mkdir(parents=True)
    (tree/'inputs/export/batches.json').write_text(json.dumps(['batch-000']))
    (tree/'inputs/export/batch-000/image.tsv').write_text('object-0_0.o\tn\tf\tauto\t-\n')
    (tree/'inputs/measurement.json').write_text(json.dumps(dict(definitions='d')))
    aot_tree.live_config(tree, tmp_path/'census')
    command = json.loads((tree/'inputs/measurement-live.json').read_text())['live']['command']
    assert command[command.index('--census')+1] == str(tmp_path/'census')
    # A census states its verdicts in entries.csv, and that file is number 4's
    # build-time half (measure.py:verification_rows). The rung's census is
    # measured after its boot, so measurement.json cannot name it; a publish
    # without this key leaves `verified` blank (02-network, 11-19). An export
    # directory has no entries.csv and stays the caller's `verdicts` alone.
    assert 'verification_census' not in json.loads((tree/'inputs/measurement-live.json').read_text())
    (tmp_path/'census').mkdir()
    (tmp_path/'census'/'entries.csv').write_text('object,program,status\n'
                                                  'object-0_0.o,f,verified\n')
    aot_tree.live_config(tree, tmp_path/'census')
    assert json.loads((tree/'inputs/measurement-live.json').read_text())['verification_census'] == str(tmp_path/'census')
    aot_tree.live_config(tree)
    saved = json.loads((tree/'inputs/measurement-live.json').read_text())
    assert '--census' not in saved['live']['command']
    assert 'verification_census' not in saved


def test_a_rung_switch_waits_for_its_marker_and_records_every_step(tmp_path):
    """`rung-build` must not take an image another measurement is reading.

    The tree holds one image at a time, so a switch waits on a marker written
    by the measuring lane. The wait is recorded before the first poll (a
    waiting build must be distinguishable from a stuck one), an absent marker
    exits 3 without touching the tree, and the steps' own rc lines are read
    back from tree_steps.sh's record rather than assumed from one exit code.
    """
    from tools.aot import tree as aot_tree
    from unittest.mock import patch
    record = tmp_path/'records'
    marker = tmp_path/'marker'
    with patch.object(aot_tree.subprocess, 'call', return_value=0) as call:
        assert aot_tree.wait_and_build(tmp_path/'tree', '02-network', marker, record, timeout=1,
                                      kernel_revision='7538567c23') == 3
        assert not call.called, 'an absent marker must not reach make'
    waiting = json.loads((record/'wait.json').read_text())['wait']
    assert waiting['found'] is False and waiting['polls'] >= 1
    # A present marker builds the rung through the one image entry point, and
    # each step's rc comes from the record tree_steps.sh writes.
    marker.write_text('')
    with patch.object(aot_tree.subprocess, 'call', return_value=0) as call:
        assert aot_tree.wait_and_build(tmp_path/'tree', '01-minimal', marker, record,
                                      wait_only=True, kernel_revision='7538567c23') == 0
        call.assert_called_once_with(['git', '-C', str(aot_tree.ROOT/'kernel'), 'checkout',
                                      '--detach', '7538567c23'], cwd=aot_tree.ROOT)
    with patch.object(aot_tree.subprocess, 'call', return_value=0) as call:
        assert aot_tree.wait_and_build(tmp_path/'tree', '03-filesystems', marker,
                                      tmp_path/'wait-only', timeout=1, wait_only=True) == 0
        assert not call.called
    order = []
    def retained_call(command, **kwargs):
        order.append(command)
        if '-n' in command:
            kwargs['stdout'].write('python3 -m tools.aot.census_export --verify-only\n')
        return 0
    with patch.object(aot_tree.subprocess, 'call', side_effect=retained_call):
        assert aot_tree.wait_and_build(tmp_path/'tree', '01-minimal', marker,
            tmp_path/'retained', kernel_revision='7538567c23', retained_census=True) == 0
    assert order[0][:4] == ['git', '-C', str(aot_tree.ROOT/'kernel'), 'checkout']
    assert '-n' in order[1] and '-n' not in order[2]
    assert order[1][2:] == order[2][1:]
    assert order[2][order[2].index('-o')+1] == 'native'
    assert '-o' in order[2] and 'verified-inputs' in order[2]
    assert json.loads((tmp_path/'retained/wait.json').read_text())['make_preview']['build_lines'] == dict(CC=0, LD=0, AR=0)
    (record/'times.txt').write_text('target=config rc=0 seconds=12.0 start=1\n'
                                     'target=boot rc=0 seconds=3700.0 start=13\n')
    with patch.object(aot_tree.subprocess, 'call', return_value=0) as call:
        assert aot_tree.wait_and_build(tmp_path/'tree', '03-filesystems', marker, record, timeout=1) == 0
    command = call.call_args.args[0]
    assert command[:4] == ['sh', str(aot_tree.ROOT/'experiments/edit-loop/pipeline_run.sh'), str(tmp_path/'tree'), str(record)]
    assert command[4:] == ['--rung','03-filesystems','--jobs','16','config','boot']
    state = json.loads((record/'wait.json').read_text())
    assert [step['target'] for step in state['steps']] == ['config', 'boot']
    assert state['steps'][1]['seconds'] == 3700.0


def test_a_live_in_window_runs_in_the_boot_folder_it_was_published_to(tmp_path):
    """A rung's live transaction belongs to the boot that built its image.

    `make ... live` rebuilds and re-boots a tree the caller already booted.
    The step finds the boot's raw folder from the rung's own latest report --
    `boot` stamps a fresh timestamp every run, so a caller path would point at
    an older image's attempt -- and finishes that report instead of filing a
    second one. A folder with no boot has no oracle, so the step refuses it.
    """
    from tools.aot import tree as aot_tree
    from unittest.mock import patch
    out = tmp_path/'measure'
    raw = tmp_path/'raw/measure-20260101T000000Z'
    (raw).mkdir(parents=True)
    report = out/'rungs'/'02-network'/'2026-01-01'
    report.mkdir(parents=True)
    (report/'result.json').write_text(json.dumps(dict(raw=str(raw), timestamp='2026-01-01T00:00:00+00:00')))
    tree = tmp_path/'tree'
    (tree/'inputs/export/batch-000').mkdir(parents=True)
    (tree/'inputs/export/batches.json').write_text('[]')
    (tree/'inputs/export/batch-000/image.tsv').write_text('object-0_0.o\tn\tf\tauto\t-\n')
    (tree/'inputs/measurement.json').write_text('{}')
    # No boot in the folder: the transaction has no oracle to compare with.
    with patch.object(aot_tree.subprocess, 'call', return_value=0):
        assert aot_tree.live_in_window(tree, '02-network', out=out) == 2
    (raw/'boot.json').write_text('{}')
    with patch.object(aot_tree.subprocess, 'call', return_value=0) as call:
        assert aot_tree.live_in_window(tree, '02-network', out=out) == 0
    calls = [call.args[0] for call in call.call_args_list]
    assert calls[0][:4] == [sys.executable, '-m', 'tools.aot.tree', 'live-config']
    measure = calls[1]
    assert measure[1:4] == [str(rung.ROOT/'tools/eval/__main__.py'), 'measure', '--config']
    # The report it finishes is the boot's own: a fresh run would re-boot the
    # same image and file the boot a second time.
    assert '--resume' in measure and measure[measure.index('--rung')+1] == '02-network'
    assert json.loads((raw/'live-in-window.json').read_text())[-1]['step'] == 'live'
    journal = tmp_path/'owner events.jsonl'
    with patch.object(aot_tree.subprocess, 'call', return_value=0) as call:
        assert aot_tree.live_in_window(tree, '02-network', out=out, function_events=journal) == 0
    measure = call.call_args.args[0]
    assert measure[2:5] == ['--function-events', str(journal), 'measure']
    assert '--resume' in measure
    census = tmp_path/'saved-census'
    with patch.object(aot_tree.subprocess,'call',return_value=0) as call:
        assert aot_tree.live_in_window(tree,'02-network',out=out,census=census)==0
    measure=call.call_args.args[0]
    assert measure[measure.index('--verdicts')+1]==str(census)
    assert measure[measure.index('--verdict-fallback')+1]==str(tree/'inputs/export/manifest.json')
    workload=tmp_path/'workload.json';workload.write_text(json.dumps(dict(workloads={},extra_qemu_args=[])))
    (tree/'raw').mkdir(exist_ok=True)
    with patch.object(aot_tree,'modules',return_value=[]), patch.object(aot_tree.subprocess,'check_output',return_value='host-fixture\n'):
        aot_tree.recipe(tree,'02-network',4,workload,census)
    configuration=json.loads((tree/'inputs/measurement.json').read_text())
    assert configuration['verdicts']==str(census)
    assert configuration['verdict_fallback']==str(tree/'inputs/export/manifest.json')
    # `verified-measurement` publishes straight from this recipe, so the same
    # census has to arrive as number 4's build-time half, not only as the
    # live plan's tier label.
    assert configuration['verification_census']==str(census)

