"""Check deferred whole-task syscall-view changes through the shared RT manager."""
import argparse
import csv
import gzip
import json
import shutil
import statistics
import subprocess
import sys
from pathlib import Path
from runtime.pipeline import ROOT, guest


def main(arguments=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['sdk', 'kernel-source', 'kernel-build', 'image', 'native-image',
                 'libbpf', 'pahole']:
        p.add_argument('--'+name, type=Path)
    for name in ['work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--replay', type=Path,
                   help='Replay retained compressed images, controller, manager and versions without build scratch')
    p.add_argument('--csv', type=Path)
    a = p.parse_args(arguments)
    w, out = a.work.resolve(), a.out.resolve()
    w.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    if a.replay:
        directory = w/'replay'; directory.mkdir(exist_ok=True)
        names = ['transition', 'manager.o', 'rt_revoke_hold.ko', 'fault.o',
                 *['v'+str(value)+'.o' for value in range(2, 6)]]
        for name in [*names, 'bzImage', 'native-bzImage']:
            with gzip.open(a.replay/(name+'.gz'), 'rb') as source, (directory/name).open('wb') as target:
                shutil.copyfileobj(source, target)
        execute(w, out, directory/'bzImage', directory/'native-bzImage',
                {name: directory/name for name in names})
        if a.csv:
            report(out, a.csv)
        return
    missing = [name for name in ['sdk', 'kernel_source', 'kernel_build', 'image',
               'native_image', 'libbpf', 'pahole'] if getattr(a, name) is None]
    if missing:
        p.error('build requires '+', '.join('--'+name.replace('_', '-') for name in missing))

    def run(label, args):
        args = list(map(str, args)); q = subprocess.run(args, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=args, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        print(label, q.returncode, flush=True)
        if q.returncode:
            raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])
        return q.stdout

    sys.path.insert(0, str(ROOT/'experiments/rt-live'))
    from entry_build import sdk_includes
    includes = sdk_includes(a.sdk.resolve(), w, run)
    libbpf = a.libbpf.resolve()
    run('type-reader', ['clang-18', '-O2', *includes,
        ROOT/'tools/ownership/btf_header.c', libbpf, '-lelf', '-lz', '-o', w/'btf-header'])
    (w/'native.h').write_bytes(run('native-types', [w/'btf-header',
        a.kernel_build.resolve()/'vmlinux', '__x64_sys_sched_get_priority_min']))
    for value in range(2, 6):
        defines = ['-DUNIT_VALUE='+str(value)]+(['-DUNIT_HOLD'] if value == 2 else [])
        run('version-'+str(value), ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2',
            *defines, *includes, '-I/usr/include/x86_64-linux-gnu', '-I'+str(w), '-c',
            ROOT/'tests/task-transition/version.bpf.c', '-o', w/('v'+str(value)+'.o')])
    run('fault-version', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2',
        '-DUNIT_HOLD', '-DUNIT_FAULT', *includes, '-I/usr/include/x86_64-linux-gnu',
        '-I'+str(w), '-c', ROOT/'tests/task-transition/version.bpf.c', '-o', w/'fault.o'])
    run('manager', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2', *includes,
        '-I/usr/include/x86_64-linux-gnu', '-c', ROOT/'experiments/rt-live/task_views.bpf.c',
        '-o', w/'manager.o'])
    run('controller', ['cc', '-static', '-O2', '-Wall', *includes,
        ROOT/'runtime/host/task_transition.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', w/'transition'])
    modules = w/'modules'; modules.mkdir(exist_ok=True)
    (modules/'hold.c').write_bytes((ROOT/'tests/task-revocation/hold.c').read_bytes())
    (modules/'Makefile').write_text('obj-m += rt_revoke_hold.o\nrt_revoke_hold-y := hold.o\n')
    run('hold-module', ['make', '-s', '-C', a.kernel_source.resolve(),
        'O='+str(a.kernel_build.resolve()), 'LLVM=-18', 'PAHOLE='+str(a.pahole.resolve()),
        'M='+str(modules), 'modules'])
    files = {'transition': w/'transition', 'manager.o': w/'manager.o',
             'rt_revoke_hold.ko': modules/'rt_revoke_hold.ko'}
    files.update({'v'+str(value)+'.o': w/('v'+str(value)+'.o') for value in range(2, 6)})
    files['fault.o'] = w/'fault.o'
    execute(w, out, a.image.resolve(), a.native_image.resolve(), files)
    if a.csv:
        report(out, a.csv)


def execute(w, out, image, native_image, files):
    launch = ('/bin/busybox insmod /rt_revoke_hold.ko || exit 1\n'
        '/bin/busybox taskset -c 0 /transition /manager.o /v2.o /v3.o /v4.o /v5.o /fault.o'
        ' > /output/transition.csv 2> /output/transition.err\n'
        'echo $? > /output/controller.rc\n')
    guest(w/'compiled', out, image, files, launch,
          'compiled', memory_mib=2048, timeout_seconds=180)
    guest(w/'native', out, native_image, {'transition': files['transition']},
          '/bin/busybox taskset -c 0 /transition native > /output/native.csv\n'
          'echo $? > /output/controller.rc\n', 'native', memory_mib=2048, timeout_seconds=180)


def report(directory, destination):
    directory, destination = Path(directory), Path(destination)
    def read(path):
        return gzip.decompress((directory/(path+'.gz')).read_bytes()).decode()
    for arm in ['native', 'compiled']:
        assert read(arm+'/controller.rc').strip() == '0'
    rows = list(csv.reader(read('compiled/transition.csv').splitlines()))
    checks = [row for row in rows if row[0] == 'check']
    assert checks and all(row[2] == row[3] for row in checks)
    held, = [row for row in rows if row[0] == 'held']
    assert list(map(int, held[1:4])) == [2, 3, 13]
    begin, request, end = map(int, held[4:])
    assert begin < request < end and end-begin >= 1500000000
    assert request-begin < 1000000000
    transitions = [row for row in rows if row[0] == 'transition']
    assert len(transitions) == 4
    assert sum(row[1] == 'program-retired' for row in checks) == 5
    records = []
    def add(metric, value, unit, scope):
        records.append([metric, value, unit, scope])
    add('canonical_image_functions', 20965, 'functions', 'fixed denominator')
    add('whole_image_relinkable', '', 'functions', 'not established by this focused syscall-unit check')
    add('source_unit_originals_previously_exercised', 2, 'functions', 'separate Linux lcm source-unit report')
    add('task_unit_syscall_entries', 2, 'entries', 'sched_get_priority_min and max; diagnostic directly verified bodies')
    add('task_unit_generations', 4, 'generations', 'four immutable two-entry views; one nested sleeping old function')
    add('task_boundary_publications', 5, 'operations', 'held-frame change; two later generations; predecessor rollback; native restore')
    add('held_call_elapsed', end-begin, 'ns', 'native helper sleeps 1500ms inside old nested verified function')
    add('request_after_old_call_begin', request-begin, 'ns', 'request issued while old nested function is still on stack')
    add('fault_overrides_pending_change', 1, 'operations', 'unprivileged old body revokes; pending new view cannot reinstate changed code')
    add('pending_task_exit', 1, 'operations', 'SIGKILL while blocked drops the only pending lease; incoming version never runs')
    add('retired_program_ids', 5, 'programs', 'four generations plus fault graph disappear after descriptors close and RCU/stack retirement')
    add('old_helper_unloads', 1, 'modules', 'ordinary delete_module succeeds after old-frame retention')
    add('control_assertions', len(checks), 'checks', 'actual stock loads; stale/invalid/duplicate/cancel; results; exited target; leases')
    for row in transitions:
        add('queue_release_observe_'+row[1], int(row[3])-int(row[2]), 'ns',
            'end-to-end control including pipe wake and result delivery; not kernel publication alone')
    native_rows = list(csv.reader(read('native/native.csv').splitlines()))
    for label in ['native_before', 'selected', 'native_after', 'native_final', 'separate_native']:
        data = native_rows if label == 'separate_native' else rows
        batches = [row for row in data if row[0] == 'batch' and row[1] == label]
        assert len(batches) == 20
        values = [(int(row[5])-int(row[4]))/int(row[3]) for row in batches]
        add('call_median_'+label, statistics.median(values), 'ns/call',
            'syscall plus loop; before/selected/after in one guest; separate_native in original image; diagnostic bodies differ')
        add('calls_'+label, sum(int(row[3]) for row in batches), 'calls', 'actual measured syscall batches')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['metric', 'value', 'unit', 'scope']); writer.writerows(records)
    print(json.dumps(dict(checks=len(checks), publications=5, retired_programs=5)))


if __name__ == '__main__':
    main()
